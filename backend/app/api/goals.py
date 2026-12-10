from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AgentDefinition, GoalTemplate
from ..schemas import GoalCreate, GoalOut, normalize_weights
from .common import get_or_404, slugify, unique_goal_key

router = APIRouter(prefix="/goals", tags=["goals"])


def _pipeline_dict(goal: GoalTemplate) -> list[dict]:
    return list(goal.default_pipeline or [])


def _build_steps(db: Session, payload: GoalCreate) -> list[dict]:
    if not payload.default_pipeline:
        raise HTTPException(status_code=400, detail="流水线不能为空，请至少选择一个智能体")
    steps = []
    for index, entry in enumerate(payload.default_pipeline):
        agent = db.query(AgentDefinition).filter(AgentDefinition.key == entry.agent_key).first()
        if not agent:
            raise HTTPException(status_code=400, detail=f"第 {index + 1} 步智能体「{entry.agent_key}」不存在")
        steps.append(
            {
                "agent_key": agent.key,
                "label": entry.label or agent.name,
                "critical": entry.critical,
                "timeout_seconds": entry.timeout_seconds or agent.timeout_seconds,
                "max_retries": agent.max_retries if entry.max_retries is None else entry.max_retries,
            }
        )
    return steps


@router.get("", response_model=list[GoalOut], summary="工作目的模板列表")
def list_goals(db: Session = Depends(get_db)) -> list[GoalOut]:
    goals = db.query(GoalTemplate).order_by(GoalTemplate.is_builtin.desc(), GoalTemplate.created_at.asc()).all()
    return [GoalOut.model_validate(goal) for goal in goals]


@router.get("/{goal_id}", response_model=GoalOut, summary="工作目的详情（支持 id 或 key）")
def get_goal(goal_id: str, db: Session = Depends(get_db)) -> GoalOut:
    goal = db.get(GoalTemplate, goal_id) or db.query(GoalTemplate).filter(GoalTemplate.key == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail=f"工作目的不存在：{goal_id}")
    return GoalOut.model_validate(goal)


@router.post("", response_model=GoalOut, status_code=201, summary="自定义工作目的与流水线")
def create_goal(payload: GoalCreate, db: Session = Depends(get_db)) -> GoalOut:
    steps = _build_steps(db, payload)
    weights = normalize_weights(payload.weight_template)
    if not weights:
        raise HTTPException(status_code=400, detail="评分权重必须至少包含一个正数")
    key = unique_goal_key(db, slugify(payload.key or payload.name, prefix="goal"))
    deliverables = payload.deliverables or sorted({step["agent_key"] for step in steps})
    goal = GoalTemplate(
        key=key,
        name=payload.name.strip(),
        description=payload.description,
        purpose=payload.purpose,
        icon=payload.icon,
        default_pipeline=steps,
        required_inputs=payload.required_inputs,
        deliverables=deliverables,
        weight_template=weights,
        is_builtin=False,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return GoalOut.model_validate(goal)


@router.put("/{goal_id}", response_model=GoalOut, summary="更新自定义工作目的")
def update_goal(goal_id: str, payload: GoalCreate, db: Session = Depends(get_db)) -> GoalOut:
    goal = db.get(GoalTemplate, goal_id) or db.query(GoalTemplate).filter(GoalTemplate.key == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail=f"工作目的不存在：{goal_id}")
    if goal.is_builtin:
        raise HTTPException(status_code=403, detail="平台预置工作目的不可修改，请新建自定义目的")
    steps = _build_steps(db, payload)
    weights = normalize_weights(payload.weight_template)
    if not weights:
        raise HTTPException(status_code=400, detail="评分权重必须至少包含一个正数")
    goal.name = payload.name.strip()
    goal.description = payload.description
    goal.purpose = payload.purpose
    goal.icon = payload.icon
    goal.default_pipeline = steps
    goal.required_inputs = payload.required_inputs
    goal.deliverables = payload.deliverables or sorted({step["agent_key"] for step in steps})
    goal.weight_template = weights
    db.commit()
    db.refresh(goal)
    return GoalOut.model_validate(goal)


@router.delete("/{goal_id}", status_code=204, summary="删除自定义工作目的")
def delete_goal(goal_id: str, db: Session = Depends(get_db)) -> None:
    goal = get_or_404(db, GoalTemplate, goal_id, "工作目的")
    if goal.is_builtin:
        raise HTTPException(status_code=403, detail="平台预置工作目的不可删除")
    db.delete(goal)
    db.commit()
