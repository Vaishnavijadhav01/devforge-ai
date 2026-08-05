import os
os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_register_and_login(client):
    email = "test_user_1@example.com"
    resp = client.post("/api/auth/register", json={
        "email": email, "password": "supersecret123", "full_name": "Test User"
    })
    assert resp.status_code in (201, 400)  # 400 if re-run against a persisted db

    resp = client.post("/api/auth/login", json={"email": email, "password": "supersecret123"})
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data


def test_create_project_requires_auth(client):
    resp = client.post("/api/projects", json={
        "name": "Demo", "requirement_text": "A simple todo app with login."
    })
    assert resp.status_code == 401


def test_create_project_with_auth(client):
    email = "test_user_2@example.com"
    client.post("/api/auth/register", json={"email": email, "password": "supersecret123"})
    login = client.post("/api/auth/login", json={"email": email, "password": "supersecret123"})
    token = login.json()["access_token"]

    resp = client.post(
        "/api/projects",
        json={"name": "Demo", "requirement_text": "A simple todo app with login and email reminders."},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "DRAFT"
