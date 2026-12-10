"""Prompt rendering with dot/index paths and prior-step references."""
from __future__ import annotations

import json
import re
from typing import Any

from ..text_utils import clip

PLACEHOLDER = re.compile(r"\{\{\s*([^}]+?)\s*\}\}")
INDEX = re.compile(r"^([^\[]+)((?:\[\d+\])+)$")


def _json(data: Any, limit: int = 5000) -> str:
    try:
        text = json.dumps(data, ensure_ascii=False, indent=2, default=str)
    except (TypeError, ValueError):
        text = str(data)
    return text if len(text) <= limit else text[:limit] + "\n…（已截断）"


def _resolve(ctx: dict[str, Any], path: str) -> Any:
    path = path.strip()
    if path in {"input", "inputs"}:
        return _json(ctx)
    if path == "steps":
        return _json(ctx.get("prior_steps") or {})
    parts: list[str] = []
    for part in path.split("."):
        match = INDEX.match(part)
        if match:
            parts.append(match.group(1))
            parts.extend(re.findall(r"\[(\d+)\]", match.group(2)))
        else:
            parts.append(part)
    node: Any = ctx
    for part in parts:
        if isinstance(node, dict):
            node = node.get(part)
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            return None
        if node is None:
            return None
    return node


def render_template(template: str, ctx: dict[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        raw = match.group(1)
        if raw.startswith("json:"):
            value = _resolve(ctx, raw[5:])
            return _json(value)
        value = _resolve(ctx, raw)
        if value is None:
            return "（未提供）"
        if isinstance(value, (dict, list)):
            return _json(value)
        if isinstance(value, bool):
            return "是" if value else "否"
        return clip(str(value), 600)

    return PLACEHOLDER.sub(replace, template or "")


def build_user_prompt(template: str, ctx: dict[str, Any]) -> str:
    rendered = render_template(template, ctx).strip()
    if not rendered:
        return "请根据以下输入完成任务，只输出 JSON：\n" + _json(ctx)
    return rendered
