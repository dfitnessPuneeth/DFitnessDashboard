from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_liveness_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_members_endpoint_requires_firebase_bearer_token() -> None:
    response = client.get("/api/v1/members")
    assert response.status_code == 401
