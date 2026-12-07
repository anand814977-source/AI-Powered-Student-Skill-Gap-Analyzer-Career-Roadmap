import os
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET"] = "test-secret"

import pytest
from fastapi.testclient import TestClient
from mongomock_motor import AsyncMongoMockClient
from app.main import app
from app.db import mongo


@pytest.fixture
def client():
    db = AsyncMongoMockClient()["test_db"]
    app.dependency_overrides[mongo.get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(client):
    def _make(email="stu@example.com", password="Passw0rd123", name="Test Student"):
        r = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
        assert r.status_code == 201, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}
    return _make
