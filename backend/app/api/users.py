from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import String, cast, func, or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import UserProfile, new_id
from ..schemas import ImportPayload, ImportResult, UserListOut, UserProfileOut, UserUpsert
from .common import get_or_404, mask_email, mask_name, mask_phone

router = APIRouter(prefix="/users", tags=["users"])


def _apply_payload(user: UserProfile, payload: UserUpsert) -> UserProfile:
    user.name = payload.name.strip()
    user.name_masked = mask_name(payload.name)
    user.gender = payload.gender
    user.age = payload.age
    user.city = payload.city
    user.city_tier = payload.city_tier
    user.lifecycle_stage = payload.lifecycle_stage
    user.preferred_categories = payload.preferred_categories
    user.price_band = payload.price_band
    user.activity_score = payload.activity_score
    user.orders_count = payload.orders_count
    user.total_spend = float(payload.total_spend)
    user.avg_order_value = float(payload.avg_order_value)
    user.last_active_days = payload.last_active_days
    user.tags = payload.tags
    demographics = dict(payload.demographics or {})
    demographics.setdefault("city_tier", payload.city_tier)
    user.demographics = demographics
    user.behavior_summary = payload.behavior_summary
    user.orders = payload.orders
    user.reviews = payload.reviews
    user.phone_masked = mask_phone(payload.phone)
    user.email_masked = mask_email(payload.email)
    user.consent_marketing = payload.consent_marketing
    return user


def _list_query(db: Session, q: str | None, city_tier: str | None, lifecycle: str | None, price_band: str | None):
    query = db.query(UserProfile)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                UserProfile.name.like(like),
                UserProfile.city.like(like),
                UserProfile.behavior_summary.like(like),
                cast(UserProfile.tags, String).like(like),
                cast(UserProfile.demographics, String).like(like),
            )
        )
    if city_tier:
        query = query.filter(UserProfile.city_tier == city_tier)
    if lifecycle:
        query = query.filter(UserProfile.lifecycle_stage == lifecycle)
    if price_band:
        query = query.filter(UserProfile.price_band == price_band)
    return query


@router.get("", response_model=UserListOut, summary="用户列表（默认脱敏）")
def list_users(
    q: str | None = Query(default=None, max_length=64),
    city_tier: str | None = None,
    lifecycle: str | None = None,
    price_band: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> UserListOut:
    query = _list_query(db, q, city_tier, lifecycle, price_band)
    total = query.count()
    items = query.order_by(UserProfile.id.asc()).offset(offset).limit(limit).all()
    return UserListOut(
        items=[UserProfileOut.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{user_id}", response_model=UserProfileOut, summary="用户详情")
def get_user(user_id: str, db: Session = Depends(get_db)) -> UserProfileOut:
    return UserProfileOut.model_validate(get_or_404(db, UserProfile, user_id, "用户"))


@router.post("", response_model=UserProfileOut, status_code=201, summary="新建用户")
def create_user(payload: UserUpsert, db: Session = Depends(get_db)) -> UserProfileOut:
    user = _apply_payload(UserProfile(id=new_id("u")), payload)
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserProfileOut.model_validate(user)


@router.put("/{user_id}", response_model=UserProfileOut, summary="更新用户")
def update_user(user_id: str, payload: UserUpsert, db: Session = Depends(get_db)) -> UserProfileOut:
    user = get_or_404(db, UserProfile, user_id, "用户")
    _apply_payload(user, payload)
    db.commit()
    db.refresh(user)
    return UserProfileOut.model_validate(user)


@router.delete("/{user_id}", status_code=204, summary="删除用户")
def delete_user(user_id: str, db: Session = Depends(get_db)) -> None:
    user = get_or_404(db, UserProfile, user_id, "用户")
    db.delete(user)
    db.commit()


@router.post("/import", response_model=ImportResult, summary="JSON 批量导入用户（校验 + 脱敏）")
def import_users(payload: ImportPayload, db: Session = Depends(get_db)) -> ImportResult:
    imported = 0
    skipped = 0
    errors: list[str] = []
    preview: list[dict] = []
    for index, raw in enumerate(payload.items):
        try:
            if not isinstance(raw, dict):
                raise ValueError("不是 JSON 对象")
            parsed = UserUpsert.model_validate(raw)
            user = _apply_payload(UserProfile(id=new_id("u")), parsed)
            preview.append(
                {
                    "name_masked": user.name_masked,
                    "city_tier": user.city_tier,
                    "lifecycle_stage": user.lifecycle_stage,
                    "price_band": user.price_band,
                    "tags": user.tags,
                }
            )
            if payload.dry_run:
                imported += 1
                continue
            existing = db.get(UserProfile, raw.get("id") or "")
            if existing:
                skipped += 1
                errors.append(f"第 {index + 1} 条：id「{raw['id']}」已存在，已跳过")
                continue
            if raw.get("id"):
                user.id = str(raw["id"])[:32]
            db.add(user)
            imported += 1
        except Exception as exc:
            skipped += 1
            detail = str(exc).replace("\n", " ")[:220]
            errors.append(f"第 {index + 1} 条：{detail}")
    if not payload.dry_run:
        db.commit()
    return ImportResult(imported=imported, skipped=skipped, errors=errors[:20], preview=preview[:10])
