"""Persisted application settings and local, encrypted secrets.

Public settings never expose the API key. The key is stored in a separate
AppSetting row, encrypted with Windows DPAPI where available, and only a masked
hint is returned to the browser.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from sqlalchemy.orm import Session

from .config import settings as env_settings
from .models import AppSetting, now_ms
from .secret_store import mask_secret, protect_secret, unprotect_secret

SETTINGS_KEY = "app_settings"
SECRET_KEY = "deepseek_api_secret"

DEFAULT_COMPLIANCE_WORDS = [
    "治疗",
    "治愈",
    "药效",
    "根治",
    "包治",
    "减肥",
    "丰胸",
    "壮阳",
    "假一赔十",
    "刷单",
    "返现",
    "私下转账",
    "加微信转账",
    "无副作用",
    "绝对安全",
    "零风险",
]

DEFAULT_ABSOLUTE_WORDS = [
    "最好",
    "最佳",
    "最低价",
    "最强",
    "最高级",
    "第一品牌",
    "全网第一",
    "顶级",
    "国家级",
    "世界级",
    "绝对",
    "100%",
    "永久",
    "史上最",
    "唯一",
    "万能",
    "首个",
    "秒杀全网",
    "无人能及",
]

DEFAULT_CHANNELS = ["小红书", "抖音", "微信", "电商详情页", "直播间", "短信"]

DEFAULT_TONES = ["真诚种草", "专业理性", "高级质感", "活泼俏皮", "温情陪伴", "紧迫促销"]

DEFAULT_WEIGHTS = {
    "goal_completion": 0.20,
    "marketing_quality": 0.20,
    "personalization": 0.15,
    "diversity": 0.10,
    "compliance": 0.10,
    "efficiency": 0.10,
    "stability": 0.10,
    "cost_control": 0.05,
}


def default_settings() -> dict[str, Any]:
    return {
        "model_mode": "mock",
        "deepseek_model": env_settings.DEEPSEEK_MODEL,
        "deepseek_base_url": env_settings.DEEPSEEK_BASE_URL,
        "deepseek_api_key_set": False,
        "deepseek_api_key_hint": "",
        "deepseek_key_source": "none",
        "deepseek_configured": False,
        "temperature": 0.4,
        "mock_latency_ms": env_settings.MOCK_LATENCY_MS,
        "default_budget": 5000.0,
        "default_compute_budget": 0.05,
        "latency_budget_ms": 90000,
        "weights": deepcopy(DEFAULT_WEIGHTS),
        "compliance_words": list(DEFAULT_COMPLIANCE_WORDS),
        "absolute_words": list(DEFAULT_ABSOLUTE_WORDS),
        "channels": list(DEFAULT_CHANNELS),
        "tones": list(DEFAULT_TONES),
        "updated_at": None,
    }


def _read_stored_secret(db: Session) -> tuple[str, str]:
    row = db.get(AppSetting, SECRET_KEY)
    if not row or not isinstance(row.value, dict):
        return "", ""
    token = str(row.value.get("token") or "")
    secret = unprotect_secret(token)
    hint = str(row.value.get("hint") or mask_secret(secret))
    return secret, hint


def _write_stored_secret(db: Session, secret: str) -> None:
    row = db.get(AppSetting, SECRET_KEY)
    value = {
        "token": protect_secret(secret),
        "hint": mask_secret(secret),
        "updated_at": now_ms(),
    }
    if row is None:
        db.add(AppSetting(key=SECRET_KEY, value=value, updated_at=now_ms()))
    else:
        row.value = value
        row.updated_at = now_ms()


def _clear_stored_secret(db: Session) -> None:
    row = db.get(AppSetting, SECRET_KEY)
    if row is not None:
        db.delete(row)


def _resolve_key(db: Session) -> tuple[str, str, str]:
    """Return (effective key, source, masked hint). Environment wins for ops."""
    stored_key, stored_hint = _read_stored_secret(db)
    env_key = (env_settings.DEEPSEEK_API_KEY or "").strip()
    if env_key:
        return env_key, "env", f"环境变量 · {mask_secret(env_key)}"
    if stored_key:
        return stored_key, "settings", f"设置页 · {stored_hint}"
    return "", "none", ""


def get_settings(db: Session) -> dict[str, Any]:
    row = db.get(AppSetting, SETTINGS_KEY)
    merged = default_settings()
    if row and isinstance(row.value, dict):
        merged.update(row.value)
        merged["updated_at"] = row.updated_at
    effective_key, source, hint = _resolve_key(db)
    merged["_deepseek_api_key"] = effective_key
    merged["deepseek_configured"] = bool(effective_key)
    merged["deepseek_api_key_set"] = bool(effective_key)
    merged["deepseek_api_key_hint"] = hint
    merged["deepseek_key_source"] = source
    return merged


def save_settings(db: Session, patch: dict[str, Any]) -> dict[str, Any]:
    row = db.get(AppSetting, SETTINGS_KEY)
    current = dict(row.value) if row and isinstance(row.value, dict) else {}
    # Never persist a plaintext key in the public settings row.
    for legacy_key in ("deepseek_api_key", "api_key"):
        current.pop(legacy_key, None)

    new_key = patch.pop("deepseek_api_key", None)
    current.update({k: v for k, v in patch.items() if v is not None})
    current["updated_at"] = now_ms()
    if row is None:
        row = AppSetting(key=SETTINGS_KEY, value=current, updated_at=now_ms())
        db.add(row)
    else:
        row.value = current
        row.updated_at = now_ms()

    if new_key is not None:
        cleaned = str(new_key).strip()
        if cleaned:
            _write_stored_secret(db, cleaned)
        else:
            _clear_stored_secret(db)

    db.commit()
    db.refresh(row)
    return get_settings(db)


def resolve_model_mode(db: Session, requested: str | None = None) -> str:
    """Keep the explicit mode; callers surface a fallback when no key exists."""
    current = get_settings(db).get("model_mode", "mock")
    mode = requested or current
    return mode if mode in {"mock", "deepseek"} else "mock"

