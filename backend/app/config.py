"""Application configuration management via environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass
class Settings:
    llm_api_key: str = os.getenv("LLM_API_KEY", "").strip()
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.deepseek.com/v1").strip()
    llm_model: str = os.getenv("LLM_MODEL", "deepseek-chat").strip()
    default_demo_mode: bool = os.getenv("DEFAULT_DEMO_MODE", "true").lower() == "true"
    host: str = os.getenv("HOST", "127.0.0.1").strip()
    port: int = int(os.getenv("PORT", "8000"))

    @property
    def has_api_key(self) -> bool:
        return bool(self.llm_api_key)


settings = Settings()
