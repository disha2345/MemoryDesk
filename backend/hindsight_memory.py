"""
Thin wrapper around the Hindsight client, scoped for MemoryDesk.

Design:
- Every customer gets their own memory bank (bank_id = f"customer-{customer_id}").
  This keeps each customer's history fully isolated, mirrors how a real support
  tool would segment data per-account, and makes the "before/after memory" demo
  trivial: point at a bank with history vs. a fresh/unused one.
- `recall_context()` is used BEFORE generating a reply, to ground the agent in
  the customer's real history.
- `retain_exchange()` is used AFTER generating a reply, to persist the new
  interaction so the agent keeps learning turn over turn.
"""
import logging
import os
from functools import lru_cache
from typing import List, Optional

from hindsight_client import Hindsight

logger = logging.getLogger("memorydesk.hindsight")

SUPPORT_AGENT_MISSION = (
    "You are the memory system for a customer support desk. You track each "
    "customer's issues, environment, past resolutions, and sentiment so a "
    "support agent never has to ask a returning customer to repeat themselves."
)


def _bank_id(customer_id: str) -> str:
    return f"customer-{customer_id}"


@lru_cache(maxsize=1)
def get_client() -> Hindsight:
    base_url = os.environ.get("HINDSIGHT_BASE_URL", "http://localhost:8888")
    api_key = os.environ.get("HINDSIGHT_API_KEY") or None
    return Hindsight(base_url=base_url, api_key=api_key, timeout=30.0)


def ensure_bank(customer_id: str, customer_name: str) -> str:
    """Create the customer's memory bank if it doesn't exist yet. Idempotent."""
    client = get_client()
    bank_id = _bank_id(customer_id)
    client.create_bank(
        bank_id=bank_id,
        name=f"Support memory for {customer_name}",
        mission=SUPPORT_AGENT_MISSION,
        disposition={"skepticism": 2, "literalism": 3, "empathy": 4},
    )
    return bank_id


def recall_context(customer_id: str, query: str, max_tokens: int = 2000) -> List[dict]:
    """Pull the most relevant memories for this customer given the current query."""
    client = get_client()
    bank_id = _bank_id(customer_id)
    try:
        results = client.recall(bank_id=bank_id, query=query, max_tokens=max_tokens)
        return [{"text": r.text, "type": getattr(r, "type", None)} for r in results.results]
    except Exception:
        logger.exception("Recall failed for bank %s", bank_id)
        return []


def retain_exchange(customer_id: str, user_message: str, agent_reply: str) -> None:
    """Persist a support exchange so future turns (and future tickets) can recall it."""
    client = get_client()
    bank_id = _bank_id(customer_id)
    try:
        client.retain_batch(
            bank_id=bank_id,
            items=[
                {"content": f"Customer said: {user_message}", "context": "support chat"},
                {"content": f"Support agent replied: {agent_reply}", "context": "support chat"},
            ],
            retain_async=True,
        )
    except Exception:
        logger.exception("Retain failed for bank %s", bank_id)


def retain_ticket(customer_id: str, content: str, context: str = "past support ticket") -> None:
    """Used by seed_data.py to backfill historical tickets before a demo."""
    client = get_client()
    bank_id = _bank_id(customer_id)
    client.retain(bank_id=bank_id, content=content, context=context, retain_async=False)


def list_memories(customer_id: str, limit: int = 50) -> List[dict]:
    client = get_client()
    bank_id = _bank_id(customer_id)
    try:
        resp = client.list_memories(bank_id=bank_id, limit=limit)
        items = getattr(resp, "items", None)
        if items is None:
            items = getattr(resp, "memories", None)
        if items is None:
            items = resp
        out = []
        for m in items:
            if isinstance(m, dict):
                text = m.get("content") or m.get("text") or str(m)
                mtype = m.get("type") or m.get("fact_type")
            else:
                text = getattr(m, "content", None) or getattr(m, "text", None) or str(m)
                mtype = getattr(m, "type", None) or getattr(m, "fact_type", None)
            out.append({"text": text, "type": mtype})
        return out
    except Exception:
        logger.exception("list_memories failed for bank %s", bank_id)
        return []


def memory_count(customer_id: str) -> int:
    return len(list_memories(customer_id, limit=200))


async def clear_customer_memory(customer_id: str) -> None:
    """Permanently delete all saved Hindsight memory for one customer."""
    client = Hindsight(
        base_url=os.environ.get("HINDSIGHT_BASE_URL", "http://localhost:8888"),
        api_key=os.environ.get("HINDSIGHT_API_KEY") or None,
        timeout=30.0,
    )
    bank_id = _bank_id(customer_id)
    try:
        await client.adelete_bank(bank_id)
        logger.info("Deleted memory bank %s", bank_id)
    finally:
        await client.aclose()
