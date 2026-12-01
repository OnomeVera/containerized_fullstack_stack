import os
import pytest

os.environ.setdefault("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/test")
os.environ.setdefault("SECRET_KEY", "test-secret")

from app import app


@pytest.fixture()
def client():
    app.config.update(TESTING=True)
    with app.test_client() as client:
        yield client


def test_liveness(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_create_requires_title(client):
    response = client.post("/api/tasks", json={"title": ""})
    assert response.status_code == 400


def test_create_rejects_missing_json(client):
    response = client.post("/api/tasks", data="not-json",
                           content_type="application/json")
    assert response.status_code == 400
