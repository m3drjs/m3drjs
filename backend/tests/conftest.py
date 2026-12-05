"""Test fixtures: isolated SQLite DB + mock AI provider (no network, no keys)."""
from __future__ import annotations

import os
import tempfile

# Configure the environment BEFORE the app is imported.
_tmpdir = tempfile.mkdtemp(prefix="nexus-test-")
# CI can point TEST_DATABASE_URL at PostgreSQL; default is an isolated SQLite file.
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL", f"sqlite:///{_tmpdir}/test.db")
os.environ["AI_PROVIDER"] = "mock"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-for-hs256"
os.environ["RATE_LIMIT_PER_MINUTE"] = "10000"
os.environ["ENVIRONMENT"] = "development"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.ai.registry import reset_providers  # noqa: E402
from app.core.ratelimit import default_limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def _fresh_db():
    from app.db import models  # noqa: F401

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    default_limiter.reset()
    reset_providers()
    yield
    reset_providers()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def _register(client, email: str, password: str = "s3cret-password", name: str = "Test User"):
    r = client.post("/api/v1/auth/register", json={"email": email, "password": password, "full_name": name})
    assert r.status_code == 201, r.text
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def auth(client):
    return _register(client, "alice@example.com")


@pytest.fixture()
def other_auth(client):
    return _register(client, "bob@example.com", name="Bob")


SAMPLE_TEXT = (
    "Photosynthesis is the process plants use to convert sunlight into chemical energy. "
    "Chlorophyll inside the chloroplasts absorbs light, mostly in the blue and red wavelengths. "
    "During the light reactions, water molecules are split and oxygen is released as a byproduct. "
    "The Calvin cycle then uses carbon dioxide from the atmosphere to build glucose molecules. "
    "Glucose provides energy for plant growth and is stored as starch for later use. "
    "Photosynthesis is essential for life on Earth because it produces the oxygen animals breathe. "
    "Forests and oceans with phytoplankton are the largest contributors of global photosynthesis. "
    "Scientists study photosynthesis to design better crops and renewable solar fuels."
)


@pytest.fixture()
def sample_text():
    return SAMPLE_TEXT
