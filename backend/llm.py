"""
LLM wrapper. Uses Groq via the OpenAI-compatible client (fast + generous free tier).
Swap GROQ_MODEL / GROQ_API_KEY for any other OpenAI-compatible provider if you like.
"""
import logging
import os
from functools import lru_cache
from typing import List, Optional

from openai import OpenAI

logger = logging.getLogger("memorydesk.llm")

DEFAULT_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "groq").lower()
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL")

SYSTEM_PROMPT_TEMPLATE = """You are a senior customer support agent for a B2B SaaS company.
Be warm, concise, and specific. Never make up product details you don't know.

{memory_block}

Reply directly to the customer's latest message. If you were given memory about
this customer above, use it naturally (e.g. reference their past issue or plan)
instead of asking them to repeat information they've already given you."""


def _get_base_url(provider: str) -> str:
    if OPENAI_BASE_URL:
        return OPENAI_BASE_URL
    if provider == "groq":
        return "https://api.groq.com/openai/v1"
    if provider == "openai":
        return "https://api.openai.com/v1"
    raise RuntimeError(
        "Unsupported LLM_PROVIDER. Use 'groq' or 'openai', or set OPENAI_BASE_URL."
    )


@lru_cache(maxsize=1)
def get_client() -> OpenAI:
    if LLM_PROVIDER == "openai":
        api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("GROQ_API_KEY")
    else:
        api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(
            "No LLM API key is set. Set GROQ_API_KEY for Groq or "
            "OPENAI_API_KEY for OpenAI/OpenRouter."
        )
    return OpenAI(base_url=_get_base_url(LLM_PROVIDER), api_key=api_key)


def _build_system_prompt(memories: List[dict]) -> str:
    if memories:
        lines = "\n".join(f"- {m['text']}" for m in memories)
        memory_block = (
            "Here is what you remember about this customer from past interactions:\n"
            f"{lines}"
        )
    else:
        memory_block = (
            "You have no prior memory of this customer yet. Treat this as their "
            "first interaction."
        )
    return SYSTEM_PROMPT_TEMPLATE.format(memory_block=memory_block)


def generate_reply(
    user_message: str,
    memories: Optional[List[dict]] = None,
    chat_history: Optional[List[dict]] = None,
) -> str:
    """
    memories: list of {"text": ..., "type": ...} recalled from Hindsight.
    chat_history: list of {"role": "user"|"assistant", "content": ...} for this session.
    """
    try:
        client = get_client()
        messages = [{"role": "system", "content": _build_system_prompt(memories or [])}]
        messages.extend(chat_history or [])
        messages.append({"role": "user", "content": user_message})

        completion = client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=messages,
            temperature=0.4,
            max_tokens=500,
        )
        return completion.choices[0].message.content.strip()
    except Exception as exc:  # noqa: BLE001
        # The hackathon guide flags function-calling errors on some Groq models.
        # We don't use tool calling here, but we still fail soft so a demo never
        # crashes mid-Q&A - this is what "handle edge cases" means in practice.
        logger.exception("LLM call failed")
        return (
            "Sorry, I'm having trouble reaching the language model right now "
            f"({exc.__class__.__name__}). Please check GROQ_API_KEY / GROQ_MODEL "
            "and try again."
        )
