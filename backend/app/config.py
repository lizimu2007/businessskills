"""Application configuration loaded from environment variables.

No secret is ever hard-coded. The default is a fully local, mock-only mode
that requires no API key at all.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent          # backend/
PROJECT_ROOT = BASE_DIR.parent                             # ai-commerce-studio/

# Load project-root .env first, then backend/.env (which wins if both exist).
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env", override=True)


def _is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def _resolve_data_dir() -> Path:
    explicit = os.getenv("APP_DATA_DIR")
    if explicit:
        return Path(explicit).expanduser()
    if _is_frozen():
        base = os.getenv("LOCALAPPDATA") or os.getenv("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
        return Path(base) / "AICommerceStudio"
    return BASE_DIR / "data"


def _resolve_frontend_dist() -> Path:
    explicit = os.getenv("FRONTEND_DIST")
    if explicit:
        return Path(explicit).expanduser()
    if _is_frozen():
        meipass = Path(getattr(sys, "_MEIPASS", BASE_DIR))
        return meipass / "frontend_dist"
    return PROJECT_ROOT / "frontend" / "dist"


DATA_DIR = _resolve_data_dir()
FRONTEND_DIST = _resolve_frontend_dist()


def _bool_env(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


class Settings:
    APP_NAME: str = "AI Commerce Studio"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    DATA_DIR: Path = DATA_DIR
    FRONTEND_DIST: Path = FRONTEND_DIST
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{(DATA_DIR / 'app.db').as_posix()}"
    )

    # DeepSeek is opt-in: only the presence of DEEPSEEK_API_KEY can enable it.
    DEEPSEEK_API_KEY: str = os.getenv("DEEPSEEK_API_KEY", "").strip()
    DEEPSEEK_BASE_URL: str = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    DEEPSEEK_MODEL: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]

    RESET_DB_ON_START: bool = _bool_env("RESET_DB_ON_START", False)
    SEED_DEMO_RUN: bool = _bool_env("SEED_DEMO_RUN", True)
    MOCK_LATENCY_MS: int = _int_env("MOCK_LATENCY_MS", 260)
    AUTO_CREATE_TABLES: bool = _bool_env("AUTO_CREATE_TABLES", True)

    def ensure_data_dir(self) -> None:
        if self.DATABASE_URL.startswith("sqlite:///"):
            path = self.DATABASE_URL.removeprefix("sqlite:///")
            Path(path).parent.mkdir(parents=True, exist_ok=True)

    @property
    def deepseek_configured(self) -> bool:
        return bool(self.DEEPSEEK_API_KEY)


settings = Settings()
settings.ensure_data_dir()
