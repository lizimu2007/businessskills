"""FastAPI entry point for AI Commerce Studio."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api import agents, goals, health, products, runs, settings as settings_api, users
from .config import settings
from .database import SessionLocal, create_all, drop_all
from .seed import seed_database

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger("ai-commerce-studio")

FRONTEND_DIST: Path = settings.FRONTEND_DIST
FRONTEND_INDEX: Path = FRONTEND_DIST / "index.html"
HAS_FRONTEND = FRONTEND_INDEX.is_file()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.RESET_DB_ON_START:
        logger.warning("RESET_DB_ON_START=1，正在重建数据库")
        drop_all()
    create_all()
    db = SessionLocal()
    try:
        created = seed_database(db, seed_demo_run=settings.SEED_DEMO_RUN, latency_override=180)
        logger.info("数据库就绪，种子数据补全：%s", created)
    except Exception:
        logger.exception("种子数据初始化失败")
        raise
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description=(
        "模拟 AI 电商平台：可插拔智能体 + 串行任务编排 + 透明可复算的量化评分。\n\n"
        "默认使用确定性 Mock LLM，无需任何 API Key；配置 DEEPSEEK_API_KEY 后可切换真实模型，"
        "失败时会显式降级并在步骤与评分中标注。"
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error.get("loc", []) if part != "body") or "body"
        errors.append({"field": location, "message": error.get("msg", "参数校验失败"), "type": error.get("type")})
    return JSONResponse(
        status_code=422,
        content={"error": "validation_error", "detail": "请求参数校验失败", "errors": errors},
    )


app.include_router(health.router, prefix=settings.API_PREFIX)
app.include_router(users.router, prefix=settings.API_PREFIX)
app.include_router(products.router, prefix=settings.API_PREFIX)
app.include_router(agents.router, prefix=settings.API_PREFIX)
app.include_router(goals.router, prefix=settings.API_PREFIX)
app.include_router(runs.router, prefix=settings.API_PREFIX)
app.include_router(settings_api.router, prefix=settings.API_PREFIX)

if HAS_FRONTEND:
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/", include_in_schema=False)
def root():
    """Serve the built SPA when present; otherwise return API metadata."""
    if HAS_FRONTEND:
        return FileResponse(FRONTEND_INDEX)
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "api": settings.API_PREFIX,
        "frontend": "http://127.0.0.1:5173",
        "mode": "mock" if not settings.deepseek_configured else "mock/deepseek",
    }


@app.get("/api", tags=["meta"], summary="API 索引")
def api_index() -> dict:
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "mode": "mock" if not settings.deepseek_configured else "mock/deepseek",
        "frontend_embedded": HAS_FRONTEND,
        "endpoints": [
            "/api/health",
            "/api/users",
            "/api/products",
            "/api/agents",
            "/api/agents/{id}/test",
            "/api/goals",
            "/api/runs",
            "/api/runs/{id}",
            "/api/runs/{id}/steps",
            "/api/runs/{id}/events",
            "/api/runs/{id}/score",
            "/api/runs/{id}/export",
            "/api/runs/{id}/rerun",
            "/api/runs/compare",
            "/api/settings",
            "/api/settings/test-deepseek",
        ],
    }


if HAS_FRONTEND:

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa_fallback(full_path: str):
        """Serve static files and fall back to index.html for client-side routes."""
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API endpoint not found")
        if full_path.startswith(("docs", "redoc", "openapi.json")):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (FRONTEND_DIST / full_path).resolve()
        try:
            candidate.relative_to(FRONTEND_DIST.resolve())
        except ValueError:
            raise HTTPException(status_code=404, detail="Not found") from None
        if candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_INDEX)

