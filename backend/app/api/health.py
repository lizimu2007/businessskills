from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import AgentDefinition, GoalTemplate, Product, TaskRun, UserProfile, now_ms
from ..schemas import HealthOut
from ..settings_store import get_settings

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthOut, summary="健康检查与种子数据计数")
def health(db: Session = Depends(get_db)) -> HealthOut:
    counts = {
        "users": db.query(func.count(UserProfile.id)).scalar() or 0,
        "products": db.query(func.count(Product.id)).scalar() or 0,
        "agents": db.query(func.count(AgentDefinition.id)).scalar() or 0,
        "goals": db.query(func.count(GoalTemplate.id)).scalar() or 0,
        "runs": db.query(func.count(TaskRun.id)).scalar() or 0,
        "finished_runs": db.query(func.count(TaskRun.id))
        .filter(TaskRun.status.in_(["success", "degraded", "failed"]))
        .scalar()
        or 0,
    }
    app_settings = get_settings(db)
    db_status = "ok"
    try:
        db.execute(select(1)).scalar()
    except Exception:  # pragma: no cover - only on a broken SQLite file
        db_status = "error"
    return HealthOut(
        status="ok" if db_status == "ok" else "error",
        app=settings.APP_NAME,
        version=settings.VERSION,
        time=now_ms(),
        database=f"sqlite:{db_status}",
        model_mode=app_settings.get("model_mode", "mock"),
        deepseek_configured=bool(app_settings.get("deepseek_configured")),
        counts=counts,
    )
