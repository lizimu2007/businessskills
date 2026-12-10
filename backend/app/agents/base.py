"""Unified agent execution result types."""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any


def log_entry(level: str, message: str) -> dict[str, Any]:
    return {"ts": int(time.time() * 1000), "level": level, "message": message}


@dataclass
class AgentExecution:
    ok: bool
    data: dict[str, Any] = field(default_factory=dict)
    provider: str = "mock"
    model: str = ""
    fallback: bool = False
    fallback_reason: str = ""
    latency_ms: int = 0
    tokens: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost: float = 0.0
    schema_valid: bool = False
    schema_errors: list[str] = field(default_factory=list)
    input_errors: list[str] = field(default_factory=list)
    logs: list[dict[str, Any]] = field(default_factory=list)
    prompt_preview: str = ""
    error: str = ""

    @property
    def status(self) -> str:
        if self.ok:
            return "degraded" if self.fallback else "success"
        return "failed"


class AgentExecutionError(RuntimeError):
    pass
