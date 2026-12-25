import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.sessions import session_service


@pytest.fixture
def client():
    original_repository = session_service.repository
    from app.sessions.repository import SessionRepository

    session_service.repository = SessionRepository(":memory:")

    with TestClient(app) as test_client:
        yield test_client

    session_service.repository.close()
    session_service.repository = original_repository


def test_create_session(client):
    response = client.post(
        "/api/sessions",
        json={"project_name": "Test API"},
    )

    assert response.status_code == 201
    assert response.json()["project_name"] == "Test API"
    assert response.json()["state"] == "interview"


def test_list_sessions(client):
    client.post("/api/sessions", json={"project_name": "Projekt A"})
    client.post("/api/sessions", json={"project_name": "Projekt B"})

    response = client.get("/api/sessions")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_session(client):
    created = client.post(
        "/api/sessions",
        json={"project_name": "Projekt"},
    ).json()

    response = client.get(f"/api/sessions/{created['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_missing_session(client):
    response = client.get("/api/sessions/nieistniejace")

    assert response.status_code == 404


def test_change_session_state(client):
    created = client.post("/api/sessions", json={}).json()

    response = client.patch(
        f"/api/sessions/{created['id']}/state",
        json={"state": "plan"},
    )

    assert response.status_code == 200
    assert response.json()["state"] == "plan"


def test_invalid_transition(client):
    created = client.post("/api/sessions", json={}).json()

    response = client.patch(
        f"/api/sessions/{created['id']}/state",
        json={"state": "coding"},
    )

    assert response.status_code == 400


def test_delete_session(client):
    created = client.post("/api/sessions", json={}).json()

    response = client.delete(
        f"/api/sessions/{created['id']}"
    )

    assert response.status_code == 204

    missing = client.get(f"/api/sessions/{created['id']}")
    assert missing.status_code == 404