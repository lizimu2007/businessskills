from __future__ import annotations

import time

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..schemas import (
    DeepSeekTestRequest,
    DeepSeekTestResponse,
    SettingsOut,
    SettingsUpdate,
    normalize_weights,
)
from ..settings_store import get_settings, save_settings

router = APIRouter(prefix="/settings", tags=["settings"])


def _to_out(data: dict) -> SettingsOut:
    return SettingsOut(
        model_mode=data.get("model_mode", "mock"),
        deepseek_model=data.get("deepseek_model", "deepseek-chat"),
        deepseek_base_url=data.get("deepseek_base_url", "https://api.deepseek.com"),
        deepseek_configured=bool(data.get("deepseek_configured")),
        deepseek_api_key_set=bool(data.get("deepseek_api_key_set")),
        deepseek_api_key_hint=data.get("deepseek_api_key_hint", ""),
        deepseek_key_source=data.get("deepseek_key_source", "none"),
        temperature=float(data.get("temperature", 0.4)),
        mock_latency_ms=int(data.get("mock_latency_ms", 0)),
        default_budget=float(data.get("default_budget", 5000)),
        default_compute_budget=float(data.get("default_compute_budget", 0.05)),
        latency_budget_ms=int(data.get("latency_budget_ms", 90000)),
        weights=data.get("weights") or {},
        compliance_words=data.get("compliance_words") or [],
        absolute_words=data.get("absolute_words") or [],
        channels=data.get("channels") or [],
        tones=data.get("tones") or [],
        updated_at=data.get("updated_at"),
    )


@router.get("", response_model=SettingsOut, summary="读取设置（永不返回密钥）")
def read_settings(db: Session = Depends(get_db)) -> SettingsOut:
    return _to_out(get_settings(db))


@router.put("", response_model=SettingsOut, summary="更新模型、权重、预算与词表")
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)) -> SettingsOut:
    patch = payload.model_dump(exclude_unset=True)
    if "weights" in patch and patch["weights"] is not None:
        normalized = normalize_weights(patch["weights"])
        if not normalized:
            raise HTTPException(status_code=400, detail="评分权重必须至少包含一个正数")
        patch["weights"] = normalized
    for key in ("compliance_words", "absolute_words"):
        if key in patch and patch[key] is not None:
            seen: list[str] = []
            for word in patch[key]:
                word = str(word).strip()
                if word and word not in seen:
                    seen.append(word)
            if len(seen) > 300:
                raise HTTPException(status_code=400, detail=f"{key} 最多 300 个词")
            patch[key] = seen
    if "deepseek_base_url" in patch and patch["deepseek_base_url"]:
        url = patch["deepseek_base_url"].strip()
        if not (url.startswith("https://") or url.startswith("http://")):
            raise HTTPException(status_code=400, detail="DeepSeek Base URL 必须以 http:// 或 https:// 开头")
        patch["deepseek_base_url"] = url.rstrip("/")
    if "deepseek_model" in patch and patch["deepseek_model"] is not None:
        patch["deepseek_model"] = patch["deepseek_model"].strip() or "deepseek-chat"
    if "temperature" in patch and patch["temperature"] is not None:
        patch["temperature"] = round(float(patch["temperature"]), 2)
    if "deepseek_api_key" in patch and patch["deepseek_api_key"] is not None:
        patch["deepseek_api_key"] = str(patch["deepseek_api_key"]).strip()
    data = save_settings(db, patch)
    return _to_out(data)


@router.post("/test-deepseek", response_model=DeepSeekTestResponse, summary="测试 DeepSeek 连接（不保存 Key）")
def test_deepseek(payload: DeepSeekTestRequest, db: Session = Depends(get_db)) -> DeepSeekTestResponse:
    current = get_settings(db)
    key = (payload.api_key or current.get("_deepseek_api_key") or "").strip()
    base_url = (payload.base_url or current.get("deepseek_base_url") or "https://api.deepseek.com").strip()
    model = (payload.model or current.get("deepseek_model") or "deepseek-chat").strip()
    if not key:
        raise HTTPException(status_code=400, detail="未配置 DeepSeek API Key，请先粘贴 Key 或设置环境变量 DEEPSEEK_API_KEY")
    if not (base_url.startswith("https://") or base_url.startswith("http://")):
        raise HTTPException(status_code=400, detail="Base URL 必须以 http:// 或 https:// 开头")
    base_url = base_url.rstrip("/")
    for suffix in ("/chat/completions", "/v1"):
        if base_url.endswith(suffix):
            base_url = base_url[: -len(suffix)].rstrip("/")

    started = time.perf_counter()
    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": "只输出 JSON。"},
                        {"role": "user", "content": '输出 {"ok": true}，不要额外解释。'},
                    ],
                    "temperature": 0,
                    "max_tokens": 24,
                    "response_format": {"type": "json_object"},
                    "stream": False,
                },
            )
    except httpx.TimeoutException:
        return DeepSeekTestResponse(
            ok=False, model=model, latency_ms=int((time.perf_counter() - started) * 1000), message="连接超时（>20s），请检查网络或 Base URL"
        )
    except httpx.HTTPError as exc:
        return DeepSeekTestResponse(
            ok=False, model=model, latency_ms=int((time.perf_counter() - started) * 1000), message=f"网络错误：{exc}"
        )

    latency = int((time.perf_counter() - started) * 1000)
    if response.status_code >= 400:
        return DeepSeekTestResponse(
            ok=False,
            model=model,
            latency_ms=latency,
            message=f"HTTP {response.status_code}：{response.text[:180]}",
        )
    try:
        body = response.json()
        content = body["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        return DeepSeekTestResponse(ok=False, model=model, latency_ms=latency, message="接口返回 200，但不是 OpenAI 兼容的 JSON 结构")
    return DeepSeekTestResponse(
        ok=True,
        model=str(body.get("model") or model),
        latency_ms=latency,
        message=f"连接成功，模型返回：{str(content)[:80]}",
    )

