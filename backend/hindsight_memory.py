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
from datetime import datetime, timezone
from functools import lru_cache
from typing import List, Literal, Optional

from hindsight_client import Hindsight
from hindsight_client_api.models.update_memory_request import UpdateMemoryRequest

logger = logging.getLogger("memorydesk.hindsight")

SUPPORT_AGENT_MISSION = (
    "You are the memory system for a customer support desk. You track each "
    "customer's issues, environment, past resolutions, and sentiment so a "
    "support agent never has to ask a returning customer to repeat themselves."
)


def _bank_id(customer_id: str) -> str:
    return f"customer-{customer_id}"


def _value(item: object, key: str) -> object:
    if isinstance(item, dict):
        return item.get(key)
    return getattr(item, key, None)


def _string_value(value: object) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).isoformat()
    return str(value)


def _memory_payload(item: object) -> dict:
    metadata = _value(item, "metadata")
    if not isinstance(metadata, dict):
        metadata = {}
    memory_type = _value(item, "type") or _value(item, "fact_type")
    context = _value(item, "context")
    return {
        "id": _string_value(_value(item, "id")),
        "text": _string_value(_value(item, "text") or _value(item, "content")) or str(item),
        "type": _string_value(memory_type),
        "source": _string_value(metadata.get("source") or context),
        "date": _string_value(
            metadata.get("date")
            or _value(item, "occurred_start")
            or _value(item, "mentioned_at")
            or _value(item, "var_date")
        ),
        "editable": memory_type in {"world", "experience"},
    }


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
        return [_memory_payload(result) for result in results.results]
    except Exception:
        logger.exception("Recall failed for bank %s", bank_id)
        raise


def retain_exchange(customer_id: str, user_message: str, agent_reply: str) -> None:
    """Persist a support exchange so future turns (and future tickets) can recall it."""
    client = get_client()
    bank_id = _bank_id(customer_id)
    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        client.retain_batch(
            bank_id=bank_id,
            items=[
                {
                    "content": f"Customer said: {user_message}",
                    "context": "Support conversation",
                    "timestamp": timestamp,
                    "metadata": {"source": "Support conversation", "date": timestamp},
                },
                {
                    "content": f"Support agent replied: {agent_reply}",
                    "context": "Support conversation",
                    "timestamp": timestamp,
                    "metadata": {"source": "Support conversation", "date": timestamp},
                },
            ],
            retain_async=True,
        )
    except Exception:
        logger.exception("Retain failed for bank %s", bank_id)


def retain_ticket(
    customer_id: str,
    content: str,
    context: str = "Past support ticket",
    metadata: Optional[dict[str, str]] = None,
) -> None:
    """Used by seed_data.py to backfill historical tickets before a demo."""
    client = get_client()
    bank_id = _bank_id(customer_id)
    client.retain(
        bank_id=bank_id,
        content=content,
        context=context,
        metadata=metadata,
        retain_async=False,
    )


def list_memories(customer_id: str, limit: int = 50) -> List[dict]:
    client = get_client()
    bank_id = _bank_id(customer_id)
    try:
        response = client.list_memories(bank_id=bank_id, limit=limit, state="valid")
        items = _value(response, "items")
        if items is None:
            items = _value(response, "memories")
        if items is None:
            items = response
        return [_memory_payload(item) for item in items]
    except Exception:
        logger.exception("list_memories failed for bank %s", bank_id)
        raise


def curate_memory(
    customer_id: str,
    memory_id: str,
    *,
    text: Optional[str] = None,
    state: Optional[Literal["valid", "invalidated"]] = None,
    reason: Optional[str] = None,
) -> dict:
    """Correct or invalidate one editable memory in its customer's bank."""
    client = get_client()
    bank_id = _bank_id(customer_id)
    try:
        memory = client.memory.update_memory(
            bank_id=bank_id,
            memory_id=memory_id,
            update_memory_request=UpdateMemoryRequest(text=text, state=state, reason=reason),
        )
        return _memory_payload(memory)
    except Exception:
        logger.exception("Could not curate memory %s in bank %s", memory_id, bank_id)
        raise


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
