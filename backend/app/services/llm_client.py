from __future__ import annotations

import json
import logging
from typing import Any

from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)


def llm_available() -> bool:
    return bool(settings.openai_api_key)


def call_llm(prompt: str) -> str:
    if not llm_available():
        raise RuntimeError("OPENAI_API_KEY not configured")

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.openai_model,
        temperature=0.2,
        timeout=15,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": "You are a strict financial health analysis assistant. Return valid JSON only.",
            },
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content or "{}"


def call_llm_text(system_prompt: str, user_prompt: str) -> str:
    if not llm_available():
        raise RuntimeError("OPENAI_API_KEY not configured")

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.openai_model,
        temperature=0.35,
        timeout=20,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return (response.choices[0].message.content or "").strip()


def call_llm_text_with_retry(system_prompt: str, user_prompt: str, retries: int = 1) -> str:
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            return call_llm_text(system_prompt, user_prompt)
        except Exception as exc:
            last_error = exc
            logger.warning("LLM chat request failed on attempt %s: %s", attempt + 1, exc)
    raise last_error if last_error else RuntimeError("Unknown LLM failure")


def safe_json_loads(raw: str) -> dict[str, Any]:
    return json.loads(raw)
