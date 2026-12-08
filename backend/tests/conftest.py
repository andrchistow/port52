import os
import tempfile
from pathlib import Path

import pytest

TEST_DIR = Path(tempfile.mkdtemp(prefix="port52-tests-"))
os.environ["DATABASE_PATH"] = str(TEST_DIR / "test.sqlite3")
os.environ["P52_ENV"] = "test"
os.environ["P52_AUTH_MODE"] = "bearer"
os.environ["P52_ALLOWED_ORIGINS"] = (
    "https://andrchistow.github.io,http://localhost:8000"
)
os.environ["P52_ARGON2_TIME_COST"] = "1"
os.environ["P52_ARGON2_MEMORY_COST"] = "8192"
os.environ["P52_ARGON2_PARALLELISM"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def auth(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "student@example.com",
            "password": "correct horse battery",
            "display_name": "Студент",
            "timezone": "Europe/Moscow",
        },
    )
    if response.status_code == 409:
        response = client.post(
            "/api/auth/login",
            json={"email": "student@example.com", "password": "correct horse battery"},
        )
    assert response.status_code in (200, 201), response.text
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
