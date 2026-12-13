"""
MemoryDesk API — a customer support agent that gets better because it remembers.

Run with:
    uvicorn main:app --reload --port 8000

See ../README.md for full setup (Hindsight server + Groq key).
"""
import logging
import os
import json
from pathlib import Path
import time
from datetime import datetime
import re
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
import asyncio
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

load_dotenv(override=True)


# Write a small frontend version file and update index.html asset query params
def _write_frontend_version():
    try:
        root = Path(__file__).resolve().parent.parent
        frontend = root / "frontend"
        index_path = frontend / "index.html"
        version_path = frontend / "version.json"
        if not index_path.exists():
            return
        v = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        # replace existing cache-buster query params for frontend assets
        text = index_path.read_text(encoding="utf-8")
        text = re.sub(
            r"(style\.css|speech\.css|account-management\.css|app\.js)(\?v=[^\"']*)?",
            rf"\1?v={v}",
            text,
        )
        index_path.write_text(text, encoding="utf-8")
        version_path.write_text(f'{"version": "{v}", "timestamp": "{int(time.time())}"}', encoding="utf-8")
    except Exception:
        pass


# Update frontend assets on startup so browsers fetch the latest files
_write_frontend_version()

import hindsight_memory as memory
import llm
import seed_data
from models import ChatRequest, ChatResponse, Customer, CustomerCreateRequest, MemoryListResponse, MemorySnippet

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("memorydesk.api")

app = FastAPI(title="MemoryDesk API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory per-session chat history, keyed by customer_id, purely for showing
# the current conversation in the UI. Long-term memory of record lives in
# Hindsight, not here — this dict resets if the server restarts.
_session_history: dict[str, list[dict]] = {}
_backend_dir = Path(__file__).resolve().parent
_state_path = _backend_dir / "demo_state.json"
_customers_path = _backend_dir / "customers.json"
if _customers_path.exists():
    try:
        _customer_records = json.loads(_customers_path.read_text(encoding="utf-8"))
        if not isinstance(_customer_records, list):
            raise ValueError("Customer data must be a JSON list.")
        _customers = [Customer.model_validate(record) for record in _customer_records]
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        raise RuntimeError(f"Could not load customer accounts from {_customers_path}.") from exc
else:
    _customers = list(seed_data.CUSTOMERS)


def _save_customers() -> None:
    _customers_path.write_text(
        json.dumps([customer.model_dump() for customer in _customers], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


try:
    _demo_memories: dict[str, list[dict]] = json.loads(_state_path.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError):
    _demo_memories = {}
for _customer in _customers:
    _demo_memories.setdefault(_customer.id, [])


def _save_demo_memories() -> None:
    if not _hindsight_configured():
        _state_path.write_text(json.dumps(_demo_memories, ensure_ascii=False, indent=2), encoding="utf-8")


def _hindsight_configured() -> bool:
    return bool(os.environ.get("HINDSIGHT_BASE_URL"))


def _demo_reply(customer_id: str, message: str, memories: list[dict]) -> str:
    customer = next((c for c in _customers if c.id == customer_id), None)
    name = customer.name.split()[0] if customer else "there"
    lower = message.lower()
    recalled = " ".join(m.get("text", "") for m in memories).lower()
    if any(word in lower for word in ("hello", "hi", "hey")) and len(message.split()) < 5:
        return f"Hi {name} — I’m here to help. What can I take a look at for you today?"
    if customer_id == "maria-chen" and any(word in lower for word in ("export", "slow", "timeout", "csv")):
        if memories:
            return "I remember the large warehouse exports timing out before and that async export was enabled. Since the biggest export is still taking a few minutes, I’ll keep the open engineering follow-up and your board review deadline in view. Could you share the approximate row count and when the latest run started?"
        return "I can help investigate the export. Could you share roughly how many rows are in the dataset and whether you see a timeout or just a longer processing time?"
    if customer_id == "devon-wright" and any(word in lower for word in ("sso", "login", "certificate", "saml")):
        if memories or "certificate" in recalled:
            return "I remember the earlier SAML certificate outage was resolved by rotating the certificate. This recurrence may have a different cause, so I’d treat it as a fresh investigation. Are affected users seeing a specific error, and does it happen across all locations or only certain warehouses? I’ll flag the peak shipping urgency."
        return "I’m sorry users are having trouble signing in. Which error are they seeing, and does it affect everyone or only specific users or locations?"
    if customer_id == "priya-iyer" and any(word in lower for word in ("price", "upgrade", "project", "export", "budget", "csv")):
        if memories or "budget" in recalled:
            return "I remember you’re working within a tight budget and wanted to export your project data before deciding. The Free plan supports one connected project, and CSV export is available for your data. I can walk through the options and costs so you can decide without pressure. What would be most useful?"
        return "I can help you compare the project limit, export options, and plans. What are you hoping to do, and what budget range should I keep in mind?"
    if memories:
        return f"Thanks for the details, {name}. I’ve kept your earlier support history in view so you don’t need to repeat it. Could you share any error message or timing that might help me narrow it down?"
    return f"Thanks for reaching out, {name}. I can help with that. Could you share a little more detail about what you’re seeing so I can suggest the right next step?"


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "live" if os.environ.get("GROQ_API_KEY") else "demo"}


@app.get("/api/customers")
def list_customers():
    return [c.model_dump() for c in _customers]


@app.post("/api/customers", response_model=Customer, status_code=201)
def create_customer(req: CustomerCreateRequest):
    name = req.name.strip()
    company = req.company.strip()
    if not name or not company:
        raise HTTPException(status_code=422, detail="Customer name and company are required.")

    base_id = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "customer"
    existing_ids = {customer.id for customer in _customers}
    customer_id = f"{base_id}-{uuid4().hex[:8]}"
    while customer_id in existing_ids:
        customer_id = f"{base_id}-{uuid4().hex[:8]}"

    customer = Customer(id=customer_id, name=name, company=company, plan=req.plan)
    _customers.append(customer)
    _demo_memories[customer.id] = []
    _save_customers()
    _save_demo_memories()
    return customer


@app.delete("/api/customers/{customer_id}")
async def delete_customer(customer_id: str):
    customer = next((item for item in _customers if item.id == customer_id), None)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found.")

    if _hindsight_configured():
        loop = asyncio.get_running_loop()
        try:
            await loop.run_in_executor(None, memory.ensure_bank, customer.id, customer.name)
            await memory.clear_customer_memory(customer.id)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Could not clear memory for customer %s", customer.id)
            raise HTTPException(
                status_code=502,
                detail="Could not delete this customer's saved memory, so the account was not removed.",
            ) from exc

    _customers.remove(customer)
    _demo_memories.pop(customer.id, None)
    _session_history.pop(customer.id, None)
    _save_customers()
    _save_demo_memories()
    return {"deleted": customer.id}


@app.post("/api/seed")
def seed():
    """Backfill synthetic ticket history for the demo customers. Safe to re-run."""
    try:
        if _hindsight_configured():
            result = seed_data.run()
        else:
            result = {}
            for customer in _customers:
                existing = _demo_memories.setdefault(customer.id, [])
                known = {item["text"] for item in existing}
                tickets = [text for text in seed_data.PAST_TICKETS.get(customer.id, []) if text not in known]
                existing.extend({"text": text, "type": "experience"} for text in tickets)
                result[customer.id] = len(existing)
            _save_demo_memories()
        return {"seeded": result}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Seeding failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/memories/{customer_id}", response_model=MemoryListResponse)
async def get_memories(customer_id: str):
    if customer_id not in {c.id for c in _customers}:
        raise HTTPException(status_code=404, detail="Customer not found")
    if not _hindsight_configured():
        return MemoryListResponse(customer_id=customer_id, memories=[MemorySnippet(**m) for m in _demo_memories.setdefault(customer_id, [])])
    loop = asyncio.get_running_loop()
    mems = await loop.run_in_executor(None, memory.list_memories, customer_id)
    return MemoryListResponse(
        customer_id=customer_id,
        memories=[MemorySnippet(**m) for m in mems],
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message must not be empty")
    if req.customer_id not in {c.id for c in _customers}:
        raise HTTPException(status_code=404, detail="Customer not found")

    history = _session_history.setdefault(req.customer_id, [])
    recalled: list[dict] = []

    loop = asyncio.get_running_loop()
    if req.memory_enabled and _hindsight_configured():
        # run blocking hindsight calls in thread pool to avoid running event loop issues
        await loop.run_in_executor(None, memory.ensure_bank, req.customer_id, req.customer_id)
        recalled = await loop.run_in_executor(None, memory.recall_context, req.customer_id, req.message)

    elif req.memory_enabled:
        recalled = _demo_memories.setdefault(req.customer_id, [])[:5]

    if os.environ.get("GROQ_API_KEY"):
        reply = llm.generate_reply(
            user_message=req.message,
            memories=recalled if req.memory_enabled else [],
            chat_history=history[-8:],
        )
    else:
        reply = _demo_reply(req.customer_id, req.message, recalled if req.memory_enabled else [])

    history.append({"role": "user", "content": req.message})
    history.append({"role": "assistant", "content": reply})

    if req.memory_enabled and _hindsight_configured():
        await loop.run_in_executor(None, memory.retain_exchange, req.customer_id, req.message, reply)
    elif req.memory_enabled:
        _demo_memories.setdefault(req.customer_id, []).append(
            {"text": f"Customer asked: {req.message}. Support reply: {reply}", "type": "experience"}
        )
        _save_demo_memories()

    memory_count = 0
    if req.memory_enabled and _hindsight_configured():
        memory_count = await loop.run_in_executor(None, memory.memory_count, req.customer_id)
    elif req.memory_enabled:
        memory_count = len(_demo_memories.setdefault(req.customer_id, []))

    return ChatResponse(
        reply=reply,
        memory_enabled=req.memory_enabled,
        recalled_memories=[MemorySnippet(**m) for m in recalled],
        memory_count_for_customer=memory_count,
    )


@app.post("/api/reset-session/{customer_id}")
def reset_session(customer_id: str):
    """Clears the in-UI chat transcript only. Does not touch Hindsight memory."""
    _session_history.pop(customer_id, None)
    return {"reset": True}


@app.post("/api/reset-all")
async def reset_all_memories():
    """Delete persisted Hindsight banks and in-session chat for all demo customers."""
    cleared = []
    failed = []
    if not _hindsight_configured():
        for customer in _customers:
            _demo_memories[customer.id] = []
            _session_history.pop(customer.id, None)
        _save_demo_memories()
        return {"cleared": [c.id for c in _customers]}
    for customer in _customers:
        try:
            await memory.clear_customer_memory(customer.id)
        except Exception:
            logger.exception("Could not clear memory for customer %s", customer.id)
            failed.append(customer.id)
        else:
            _session_history.pop(customer.id, None)
            cleared.append(customer.id)

    if failed:
        raise HTTPException(
            status_code=502,
            detail={
                "message": "Some customer memories could not be cleared.",
                "cleared": cleared,
                "failed": failed,
            },
        )
    return {"cleared": cleared}


# Serve the static frontend (index.html, app.js, style.css) at "/"
frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
