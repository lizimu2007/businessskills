from __future__ import annotations

import asyncio
import csv
import io
import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, Response, StreamingResponse
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session

from ..database import SessionLocal, get_db
from ..models import MetricRecord, RunEvent, ScoreCard, StepRun, TaskRun, now_ms
from ..orchestrator.engine import (
    RunValidationError,
    create_run,
    execute_run_sync,
    rerun_payload,
    start_run_background,
)
from ..orchestrator.scoring import compute_run_score, get_task_scorecard
from ..schemas import (
    MetricOut,
    RunCompareOut,
    RunCreate,
    RunDetailOut,
    RunListOut,
    RunOut,
    ScoreCardOut,
    ScoreRecomputeRequest,
    ScoreResponse,
    StepListOut,
    StepOut,
)
from .common import get_or_404

router = APIRouter(prefix="/runs", tags=["runs"])


def _detail(db: Session, run: TaskRun, include_metrics: bool = True) -> RunDetailOut:
    steps = sorted(run.steps, key=lambda step: step.step_index)
    scorecard = get_task_scorecard(db, run)
    metrics = []
    if include_metrics:
        metrics = (
            db.query(MetricRecord)
            .filter(MetricRecord.run_id == run.id, MetricRecord.scope == "task")
            .order_by(MetricRecord.id.asc())
            .all()
        )
    base = RunOut.model_validate(run).model_dump()
    return RunDetailOut(
        **base,
        steps=[StepOut.model_validate(step) for step in steps],
        scorecard=ScoreCardOut.model_validate(scorecard) if scorecard else None,
        metrics=[MetricOut.model_validate(metric) for metric in metrics],
    )


def _score_response(db: Session, run: TaskRun) -> ScoreResponse:
    scorecard = get_task_scorecard(db, run)
    metrics = (
        db.query(MetricRecord)
        .filter(MetricRecord.run_id == run.id, MetricRecord.scope == "task")
        .order_by(MetricRecord.id.asc())
        .all()
    )
    step_cards = (
        db.query(ScoreCard)
        .filter(ScoreCard.run_id == run.id, ScoreCard.scope == "step")
        .order_by(ScoreCard.created_at.asc())
        .all()
    )
    return ScoreResponse(
        scorecard=ScoreCardOut.model_validate(scorecard) if scorecard else None,
        metrics=[MetricOut.model_validate(metric) for metric in metrics],
        step_cards=[ScoreCardOut.model_validate(card) for card in step_cards],
    )


@router.get("", response_model=RunListOut, summary="任务历史")
def list_runs(
    status: str | None = None,
    goal_key: str | None = None,
    q: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> RunListOut:
    query = db.query(TaskRun)
    if status:
        query = query.filter(TaskRun.status == status)
    if goal_key:
        query = query.filter(TaskRun.goal_key == goal_key)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                TaskRun.id.like(like),
                TaskRun.goal_name.like(like),
                TaskRun.channel.like(like),
                TaskRun.tone.like(like),
                cast(TaskRun.input_snapshot, String).like(like),
            )
        )
    total = query.count()
    runs = query.order_by(TaskRun.created_at.desc()).offset(offset).limit(limit).all()
    return RunListOut(
        items=[RunOut.model_validate(run) for run in runs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=RunOut, status_code=202, summary="创建并启动任务")
def create_task(
    payload: RunCreate,
    execute: Literal["async", "sync"] = Query(default="async", description="sync 仅用于测试与脚本"),
    db: Session = Depends(get_db),
) -> RunOut:
    try:
        run = create_run(db, payload.model_dump())
    except RunValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    run_id = run.id
    if execute == "sync":
        execute_run_sync(run_id)
    else:
        start_run_background(run_id)
    db.expire_all()
    fresh = db.get(TaskRun, run_id)
    return RunOut.model_validate(fresh)


@router.get("/compare", response_model=RunCompareOut, summary="两次运行对比")
def compare_runs(
    base_id: str = Query(..., description="基准运行 ID"),
    target_id: str = Query(..., description="对比运行 ID"),
    db: Session = Depends(get_db),
) -> RunCompareOut:
    base = get_or_404(db, TaskRun, base_id, "运行")
    target = get_or_404(db, TaskRun, target_id, "运行")
    base_detail = _detail(db, base)
    target_detail = _detail(db, target)

    base_components = {c["key"]: c for c in (base_detail.scorecard.components if base_detail.scorecard else [])}
    target_components = {c["key"]: c for c in (target_detail.scorecard.components if target_detail.scorecard else [])}
    diff = []
    for key in base_components.keys() | target_components.keys():
        base_component = base_components.get(key, {})
        target_component = target_components.get(key, {})
        base_score = float(base_component.get("score", 0))
        target_score = float(target_component.get("score", 0))
        diff.append(
            {
                "key": key,
                "label": base_component.get("label") or target_component.get("label") or key,
                "base_score": round(base_score, 1),
                "target_score": round(target_score, 1),
                "delta": round(target_score - base_score, 1),
                "base_weight": base_component.get("weight", 0),
                "target_weight": target_component.get("weight", 0),
            }
        )
    diff.sort(key=lambda item: abs(item["delta"]), reverse=True)

    base_steps = {step.step_key: step for step in base_detail.steps}
    target_steps = {step.step_key: step for step in target_detail.steps}
    latency_diff = []
    for key in sorted(base_steps.keys() | target_steps.keys()):
        left = base_steps.get(key)
        right = target_steps.get(key)
        latency_diff.append(
            {
                "step_key": key,
                "label": (left.label if left else (right.label if right else key)),
                "base_latency_ms": left.latency_ms if left else 0,
                "target_latency_ms": right.latency_ms if right else 0,
                "delta_ms": (right.latency_ms if right else 0) - (left.latency_ms if left else 0),
                "base_status": left.status if left else "missing",
                "target_status": right.status if right else "missing",
            }
        )

    return RunCompareOut(
        base=base_detail,
        target=target_detail,
        component_diff=diff,
        total_diff=round((target_detail.score_total or 0) - (base_detail.score_total or 0), 1),
        step_latency_diff=latency_diff,
    )


@router.get("/{run_id}", response_model=RunDetailOut, summary="运行详情")
def get_run(run_id: str, db: Session = Depends(get_db)) -> RunDetailOut:
    run = get_or_404(db, TaskRun, run_id, "运行")
    return _detail(db, run)


@router.get("/{run_id}/steps", response_model=StepListOut, summary="步骤列表与步骤评分")
def get_run_steps(run_id: str, db: Session = Depends(get_db)) -> StepListOut:
    run = get_or_404(db, TaskRun, run_id, "运行")
    steps = sorted(run.steps, key=lambda step: step.step_index)
    cards = (
        db.query(ScoreCard)
        .filter(ScoreCard.run_id == run.id, ScoreCard.scope == "step")
        .order_by(ScoreCard.created_at.asc())
        .all()
    )
    return StepListOut(
        items=[StepOut.model_validate(step) for step in steps],
        scorecards=[ScoreCardOut.model_validate(card) for card in cards],
    )


@router.get("/{run_id}/score", response_model=ScoreResponse, summary="量化评分与分项指标")
def get_run_score(run_id: str, db: Session = Depends(get_db)) -> ScoreResponse:
    run = get_or_404(db, TaskRun, run_id, "运行")
    scorecard = get_task_scorecard(db, run)
    if not scorecard:
        if run.status in {"pending", "running"}:
            raise HTTPException(status_code=409, detail="任务尚未结束，评分还未生成")
        compute_run_score(db, run)
    return _score_response(db, run)


@router.post("/{run_id}/score/recompute", response_model=ScoreResponse, summary="修改权重后重算总分")
def recompute_score(
    run_id: str,
    payload: ScoreRecomputeRequest,
    db: Session = Depends(get_db),
) -> ScoreResponse:
    run = get_or_404(db, TaskRun, run_id, "运行")
    if run.status in {"pending", "running"}:
        raise HTTPException(status_code=409, detail="任务尚未结束，暂不能重算")
    compute_run_score(db, run, weights=payload.weights)
    return _score_response(db, run)


@router.put("/{run_id}/score", response_model=ScoreResponse, summary="重算评分（PUT 别名）")
def put_run_score(
    run_id: str,
    payload: ScoreRecomputeRequest,
    db: Session = Depends(get_db),
) -> ScoreResponse:
    return recompute_score(run_id, payload, db)


@router.post("/{run_id}/rerun", response_model=RunOut, status_code=202, summary="按原配置重跑")
def rerun(run_id: str, db: Session = Depends(get_db)) -> RunOut:
    source = get_or_404(db, TaskRun, run_id, "运行")
    try:
        new_run = create_run(db, rerun_payload(source))
    except RunValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    start_run_background(new_run.id)
    db.expire_all()
    return RunOut.model_validate(db.get(TaskRun, new_run.id))


@router.get("/{run_id}/export", summary="导出 JSON / CSV 报告")
def export_run(
    run_id: str,
    format: Literal["json", "csv"] = Query(default="json"),
    db: Session = Depends(get_db),
):
    run = get_or_404(db, TaskRun, run_id, "运行")
    detail = _detail(db, run)
    score = _score_response(db, run)
    report = {
        "schema_version": "1.0",
        "exported_at": now_ms(),
        "formula_version": "v1.0",
        "run": detail.model_dump(),
        "scorecard": score.scorecard.model_dump() if score.scorecard else None,
        "metrics": [metric.model_dump() for metric in score.metrics],
        "step_scorecards": [card.model_dump() for card in score.step_cards],
    }
    if format == "json":
        return JSONResponse(
            content=jsonable_encoder(report),
            headers={"Content-Disposition": f'attachment; filename="run-{run.id}.json"'},
        )

    buffer = io.StringIO()
    buffer.write("\ufeff")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        ["scope", "step_key", "metric_key", "label", "weight", "score", "weighted", "formula", "inputs", "deductions"]
    )
    for metric in (score.scorecard.components if score.scorecard else []):
        writer.writerow(
            [
                "task",
                "",
                metric["key"],
                metric["label"],
                metric["weight"],
                metric["score"],
                metric.get("weighted", round(metric["score"] * metric["weight"], 2)),
                metric["formula"],
                json.dumps(metric["inputs"], ensure_ascii=False),
                json.dumps(metric["deductions"], ensure_ascii=False),
            ]
        )
    for card in score.step_cards:
        for component in card.components:
            writer.writerow(
                [
                    "step",
                    card.id,
                    component["key"],
                    component["label"],
                    component["weight"],
                    component["score"],
                    round(component["score"] * component["weight"], 2),
                    component["formula"],
                    json.dumps(component["inputs"], ensure_ascii=False),
                    "[]",
                ]
            )
    return Response(
        content=buffer.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="run-{run.id}-metrics.csv"'},
    )


@router.get("/{run_id}/events", summary="SSE 实时事件流")
async def run_events(request: Request, run_id: str, after: int = Query(default=0, ge=0)):
    check_db = SessionLocal()
    try:
        run = check_db.get(TaskRun, run_id)
        if not run:
            raise HTTPException(status_code=404, detail=f"运行不存在：{run_id}")
    finally:
        check_db.close()

    async def generator():
        last_id = after
        idle_cycles = 0
        while True:
            if await request.is_disconnected():
                break
            db = SessionLocal()
            try:
                events = (
                    db.query(RunEvent)
                    .filter(RunEvent.run_id == run_id, RunEvent.id > last_id)
                    .order_by(RunEvent.id.asc())
                    .limit(100)
                    .all()
                )
                run = db.get(TaskRun, run_id)
                payloads = [
                    {
                        "id": event.id,
                        "type": event.type,
                        "step_id": event.step_id,
                        "message": event.message,
                        "payload": event.payload,
                        "created_at": event.created_at,
                    }
                    for event in events
                ]
                status = run.status if run else "missing"
                progress = run.progress if run else 0
            finally:
                db.close()

            for item in payloads:
                last_id = item["id"]
                yield (
                    f"id: {item['id']}\n"
                    f"event: {item['type']}\n"
                    f"data: {json.dumps(item, ensure_ascii=False)}\n\n"
                )
            if payloads:
                idle_cycles = 0
            else:
                idle_cycles += 1
                yield (
                    "event: heartbeat\n"
                    f"data: {json.dumps({'status': status, 'progress': progress, 'time': now_ms()}, ensure_ascii=False)}\n\n"
                )
            terminal = status in {"success", "failed", "degraded"}
            if terminal and not payloads and idle_cycles >= 1:
                yield f"event: stream_end\ndata: {json.dumps({'status': status, 'progress': progress}, ensure_ascii=False)}\n\n"
                break
            if idle_cycles > 150:
                yield "event: stream_end\ndata: {\"reason\": \"timeout\"}\n\n"
                break
            await asyncio.sleep(0.8)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
