from __future__ import annotations

import os
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parent.parent
TEST_DB = BACKEND_DIR / "tests" / "_test_studio.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["SEED_DEMO_RUN"] = "0"
os.environ["MOCK_LATENCY_MS"] = "0"
os.environ["RESET_DB_ON_START"] = "0"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.seed import seed_database  # noqa: E402


@pytest.fixture()
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    seed_database(session, seed_demo_run=False)
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def client(db):
    with TestClient(fastapi_app) as test_client:
        yield test_client


@pytest.fixture()
def seeded_ids(db):
    return {"user_id": "u001", "product_id": "p001", "goal_key": "new_launch"}
