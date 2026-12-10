"""Unified Async OpenAI-compatible LLM client with JSON parsing and Demo fallback."""

from __future__ import annotations

import json
import re
from typing import Any

from openai import AsyncOpenAI

from app.config import settings
from app.schemas import LLMRuntimeConfig


def resolve_llm_runtime(cfg: LLMRuntimeConfig | None) -> tuple[bool, str, str, str]:
    """Return (use_demo, api_key, base_url, model)."""
    api_key = (cfg.api_key if cfg and cfg.api_key else settings.llm_api_key).strip()
    base_url = (cfg.base_url if cfg and cfg.base_url else settings.llm_base_url).strip()
    model = (cfg.model if cfg and cfg.model else settings.llm_model).strip()
    force_demo = bool(cfg.use_demo) if cfg else False

    if force_demo or not api_key:
        return True, "", base_url, model
    return False, api_key, base_url, model


def _extract_json_block(text: str) -> dict[str, Any]:
    """Robustly extract a JSON object from LLM output, stripping markdown code fences."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


async def call_llm_json(
    system_prompt: str,
    user_prompt: str,
    api_key: str,
    base_url: str,
    model: str,
    temperature: float = 0.3,
) -> dict[str, Any]:
    """Call OpenAI-compatible chat completions API and parse strict JSON response."""
    client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=90.0)
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            response_format={"type": "json_object"},
        )
    except Exception:
        # Some OpenAI-compatible providers don't support response_format=json_object
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )

    content = response.choices[0].message.content or "{}"
    return _extract_json_block(content)


async def call_llm_text(
    system_prompt: str,
    user_prompt: str,
    api_key: str,
    base_url: str,
    model: str,
    temperature: float = 0.4,
) -> str:
    """Call OpenAI-compatible chat completions API for plain text output (e.g. Baseline)."""
    client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=60.0)
    response = await client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )
    return (response.choices[0].message.content or "").strip()
