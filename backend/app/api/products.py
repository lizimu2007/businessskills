from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Product, new_id
from ..schemas import ImportPayload, ImportResult, ProductListOut, ProductOut, ProductUpsert
from .common import get_or_404

router = APIRouter(prefix="/products", tags=["products"])


def _apply_payload(product: Product, payload: ProductUpsert) -> Product:
    product.title = payload.title.strip()
    product.brand = payload.brand
    product.category = payload.category
    product.sub_category = payload.sub_category
    product.sku = payload.sku or f"SKU-{product.id.upper()}"
    product.price = float(payload.price)
    product.original_price = float(payload.original_price)
    product.cost = float(payload.cost) if payload.cost is not None else None
    product.stock = payload.stock
    product.rating = float(payload.rating)
    product.review_count = payload.review_count
    product.selling_points = payload.selling_points
    product.attributes = payload.attributes
    product.target_audience = payload.target_audience
    product.comment_summary = payload.comment_summary
    product.review_samples = payload.review_samples
    product.accent = payload.accent
    return product


@router.get("", response_model=ProductListOut, summary="商品列表")
def list_products(
    q: str | None = Query(default=None, max_length=64),
    category: str | None = None,
    brand: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> ProductListOut:
    query = db.query(Product)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Product.title.like(like),
                Product.brand.like(like),
                Product.category.like(like),
                cast(Product.selling_points, String).like(like),
                cast(Product.target_audience, String).like(like),
            )
        )
    if category:
        query = query.filter(Product.category == category)
    if brand:
        query = query.filter(Product.brand == brand)
    total = query.count()
    items = query.order_by(Product.id.asc()).offset(offset).limit(limit).all()
    return ProductListOut(
        items=[ProductOut.model_validate(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{product_id}", response_model=ProductOut, summary="商品详情")
def get_product(product_id: str, db: Session = Depends(get_db)) -> ProductOut:
    return ProductOut.model_validate(get_or_404(db, Product, product_id, "商品"))


@router.post("", response_model=ProductOut, status_code=201, summary="新建商品")
def create_product(payload: ProductUpsert, db: Session = Depends(get_db)) -> ProductOut:
    product = _apply_payload(Product(id=new_id("p")), payload)
    db.add(product)
    db.commit()
    db.refresh(product)
    return ProductOut.model_validate(product)


@router.put("/{product_id}", response_model=ProductOut, summary="更新商品")
def update_product(product_id: str, payload: ProductUpsert, db: Session = Depends(get_db)) -> ProductOut:
    product = get_or_404(db, Product, product_id, "商品")
    _apply_payload(product, payload)
    db.commit()
    db.refresh(product)
    return ProductOut.model_validate(product)


@router.delete("/{product_id}", status_code=204, summary="删除商品")
def delete_product(product_id: str, db: Session = Depends(get_db)) -> None:
    product = get_or_404(db, Product, product_id, "商品")
    db.delete(product)
    db.commit()


@router.post("/import", response_model=ImportResult, summary="JSON 批量导入商品")
def import_products(payload: ImportPayload, db: Session = Depends(get_db)) -> ImportResult:
    imported = 0
    skipped = 0
    errors: list[str] = []
    preview: list[dict] = []
    for index, raw in enumerate(payload.items):
        try:
            if not isinstance(raw, dict):
                raise ValueError("不是 JSON 对象")
            parsed = ProductUpsert.model_validate(raw)
            product = _apply_payload(Product(id=new_id("p")), parsed)
            preview.append({"title": product.title, "category": product.category, "price": product.price})
            if payload.dry_run:
                imported += 1
                continue
            existing = db.get(Product, raw.get("id") or "")
            if existing:
                skipped += 1
                errors.append(f"第 {index + 1} 条：id「{raw['id']}」已存在，已跳过")
                continue
            if raw.get("id"):
                product.id = str(raw["id"])[:32]
            db.add(product)
            imported += 1
        except Exception as exc:
            skipped += 1
            errors.append(f"第 {index + 1} 条：{str(exc).replace(chr(10), ' ')[:220]}")
    if not payload.dry_run:
        db.commit()
    return ImportResult(imported=imported, skipped=skipped, errors=errors[:20], preview=preview[:10])
