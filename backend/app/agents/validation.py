"""JSON Schema validation and deterministic schema-driven sample generation."""
from __future__ import annotations

import json
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from ..text_utils import stable_int


def check_schema(schema: dict[str, Any]) -> list[str]:
    if not isinstance(schema, dict):
        return ["Schema 必须是 JSON 对象"]
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        return [f"{'/'.join(str(p) for p in exc.path)}: {exc.message}".strip(": ")]
    return []


def validate_instance(instance: Any, schema: dict[str, Any]) -> list[str]:
    if not schema:
        return []
    try:
        validator = Draft202012Validator(schema)
    except SchemaError as exc:
        return [f"输出 Schema 本身非法: {exc.message}"]
    errors: list[str] = []
    for error in sorted(validator.iter_errors(instance), key=lambda e: list(e.path)):
        path = ".".join(str(part) for part in error.absolute_path) or "$"
        errors.append(f"{path}: {error.message}")
    return errors


def _resolve_ref(root: dict[str, Any], ref: str) -> dict[str, Any]:
    if not ref.startswith("#/"):
        return {}
    node: Any = root
    for part in ref[2:].split("/"):
        if not isinstance(node, dict) or part not in node:
            return {}
        node = node[part]
    return node if isinstance(node, dict) else {}


def _label(name: str) -> str:
    cleaned = name.replace("_", " ").strip()
    return cleaned or "要点"


def generate_value(
    schema: dict[str, Any],
    *,
    root: dict[str, Any] | None = None,
    seed: str = "seed",
    name: str = "value",
    depth: int = 0,
    hint: str = "",
) -> Any:
    """Deterministically synthesise a value that satisfies (most) JSON Schemas.

    Used by the Mock LLM for arbitrary user-defined output schemas. It is a
    rule/template generator - the same schema + seed always yields the same
    value, and different seeds yield different picks from a small Chinese bank.
    """
    root = root or schema
    if depth > 6:
        return f"{_label(name)}（达到最大嵌套深度）"
    if not isinstance(schema, dict):
        return f"{_label(name)}"

    if "$ref" in schema:
        resolved = _resolve_ref(root, str(schema["$ref"]))
        return generate_value(resolved, root=root, seed=seed, name=name, depth=depth + 1, hint=hint)

    if "const" in schema:
        return schema["const"]
    if isinstance(schema.get("enum"), list) and schema["enum"]:
        return schema["enum"][stable_int(f"{seed}:{name}", len(schema["enum"]))]

    for combinator in ("oneOf", "anyOf"):
        if isinstance(schema.get(combinator), list) and schema[combinator]:
            return generate_value(
                schema[combinator][0], root=root, seed=seed, name=name, depth=depth + 1, hint=hint
            )
    if isinstance(schema.get("allOf"), list) and schema["allOf"]:
        merged: dict[str, Any] = {}
        for part in schema["allOf"]:
            if isinstance(part, dict):
                merged.update(part)
        return generate_value(merged, root=root, seed=seed, name=name, depth=depth + 1, hint=hint)

    schema_type = schema.get("type")
    if isinstance(schema_type, list):
        schema_type = next((t for t in schema_type if t != "null"), "string")

    if schema_type == "object" or "properties" in schema:
        properties: dict[str, Any] = schema.get("properties") or {}
        result: dict[str, Any] = {}
        required = schema.get("required") or list(properties.keys())
        for prop_name in properties:
            if prop_name in required or prop_name in {"summary", "insight", "content"}:
                result[prop_name] = generate_value(
                    properties[prop_name],
                    root=root,
                    seed=f"{seed}:{prop_name}",
                    name=prop_name,
                    depth=depth + 1,
                    hint=hint,
                )
        # Fill required fields that were not declared under properties.
        for prop_name in required:
            if prop_name not in result:
                result[prop_name] = f"{_label(prop_name)}（依据输入生成）"
        if not properties and schema.get("additionalProperties") is not False:
            result[_label(name)] = f"{_label(name)}：基于输入的结构化生成结果"
        return result

    if schema_type == "array" or "items" in schema:
        items_schema = schema.get("items") or {"type": "string"}
        minimum = int(schema.get("minItems", 3))
        maximum = int(schema.get("maxItems", max(minimum, 3)))
        count = max(minimum, min(maximum, 3))
        return [
            generate_value(
                items_schema,
                root=root,
                seed=f"{seed}:{name}:{index}",
                name=f"{_label(name)}{index + 1}",
                depth=depth + 1,
                hint=hint,
            )
            for index in range(count)
        ]

    if schema_type in {"number", "integer"}:
        minimum = schema.get("minimum", 0)
        maximum = schema.get("maximum", 100 if name not in {"score"} else 100)
        try:
            low, high = float(minimum), float(maximum)
        except (TypeError, ValueError):
            low, high = 0.0, 100.0
        if high < low:
            low, high = high, low
        raw = low + (stable_int(f"{seed}:{name}", 1000) / 1000) * (high - low)
        if schema_type == "integer":
            return int(round(raw))
        return round(raw, 2)

    if schema_type == "boolean":
        return stable_int(f"{seed}:{name}:bool", 4) != 0

    if schema_type == "null":
        return None

    pattern_hint = schema.get("pattern")
    if pattern_hint:
        return "sample"
    variants = [
        f"{_label(name)}：围绕{hint or '用户画像与商品卖点'}的可执行结论",
        f"{_label(name)}：结合渠道特性给出的差异化表达",
        f"{_label(name)}：来自历史行为与偏好的证据化建议",
        f"{_label(name)}：面向目标人群的下一步动作",
    ]
    return variants[stable_int(f"{seed}:{name}:text", len(variants))]


def degrade_placeholder(schema: dict[str, Any], reason: str) -> dict[str, Any]:
    """Explicit placeholder for a non-critical failed step. Never pretends to be real AI output."""
    value = generate_value(schema or {"type": "object"}, seed="degraded", name="output")
    if not isinstance(value, dict):
        value = {"value": value}
    value["_degraded"] = True
    value["_degraded_reason"] = reason
    value["_notice"] = "该产物为失败降级占位，不代表模型真实生成内容，评分已扣减。"
    return value


def schema_required_fields(schema: dict[str, Any]) -> list[str]:
    return list((schema or {}).get("required") or [])


def compact_json(data: Any, limit: int = 4000) -> str:
    try:
        text = json.dumps(data, ensure_ascii=False, indent=2)
    except (TypeError, ValueError):
        text = str(data)
    return text if len(text) <= limit else text[:limit] + "\n…（已截断）"
