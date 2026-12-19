"""Application configuration loaded from backend/.env.

Secrets are never printed or returned from API endpoints.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(value: str | None) -> list[str]:
    if not value:
        return ["http://localhost:5173"]
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "development"))
    database_path: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_PATH", str(BACKEND_DIR / "supportmind.db")
        )
    )
    cors_origins: list[str] = field(
        default_factory=lambda: _parse_origins(os.getenv("CORS_ORIGINS"))
    )

    # Hindsight Cloud settings
    hindsight_api_key: str = field(
        default_factory=lambda: os.getenv("HINDSIGHT_API_KEY", "").strip()
    )
    hindsight_base_url: str = field(
        default_factory=lambda: os.getenv(
            "HINDSIGHT_BASE_URL", "https://api.hindsight.vectorize.io"
        ).strip()
    )
    hindsight_recall_budget: str = field(
        default_factory=lambda: os.getenv("HINDSIGHT_RECALL_BUDGET", "low").strip()
    )
    enable_shared_playbook: bool = field(
        default_factory=lambda: _parse_bool(
            os.getenv("ENABLE_SHARED_PLAYBOOK"), default=False
        )
    )
    shared_playbook_bank_id: str = field(
        default_factory=lambda: os.getenv(
            "HINDSIGHT_SHARED_PLAYBOOK_BANK_ID", "shared_support_playbook"
        ).strip()
    )

    # Groq LLM settings
    groq_api_key: str = field(
        default_factory=lambda: os.getenv("GROQ_API_KEY", "").strip()
    )
    groq_primary_model: str = field(
        default_factory=lambda: os.getenv(
            "GROQ_PRIMARY_MODEL", "openai/gpt-oss-120b"
        ).strip()
    )
    groq_fallback_model: str = field(
        default_factory=lambda: os.getenv(
            "GROQ_FALLBACK_MODEL", "qwen/qwen3-32b"
        ).strip()
    )

    @property
    def hindsight_configured(self) -> bool:
        return bool(self.hindsight_api_key) and "your_" not in self.hindsight_api_key

    @property
    def groq_configured(self) -> bool:
        return bool(self.groq_api_key) and "your_" not in self.groq_api_key

    def resolved_database_path(self) -> Path:
        raw = Path(self.database_path)
        if raw.is_absolute():
            return raw
        return (BACKEND_DIR / raw).resolve()


settings = Settings()
