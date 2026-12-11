import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

TEST_ENGINE = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE, autoflush=False, autocommit=False)


@pytest.fixture(autouse=True)
def isolated_database():
    Base.metadata.create_all(bind=TEST_ENGINE)
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "studymate-api"}


def test_ready_endpoint(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_register_login_and_logout(client):
    registered = client.post("/auth/register", json={
        "email": "Learner@example.com", "password": "correct-horse-42", "display_name": "Learner"
    })
    assert registered.status_code == 201
    assert registered.json()["email"] == "learner@example.com"
    assert "studymate_session" in registered.cookies
    assert registered.json()["profile"]["display_name"] == "Learner"

    duplicate = client.post("/auth/register", json={
        "email": "learner@example.com", "password": "correct-horse-42"
    })
    assert duplicate.status_code == 409

    me = client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["email"] == "learner@example.com"

    logout = client.post("/auth/logout")
    assert logout.status_code == 204
    assert client.get("/auth/me").status_code == 401


def test_login_rejects_invalid_credentials(client):
    client.post("/auth/register", json={"email": "a@example.com", "password": "password-123"})
    client.post("/auth/logout")
    response = client.post("/auth/login", json={"email": "a@example.com", "password": "wrong-password"})
    assert response.status_code == 401


def test_profile_requires_auth_and_is_user_scoped(client):
    assert client.get("/users/me/profile").status_code == 401
    client.post("/auth/register", json={"email": "one@example.com", "password": "password-123"})
    updated = client.put("/users/me/profile", json={
        "display_name": "One", "learning_goal": "Master algebra", "timezone": "Asia/Karachi"
    })
    assert updated.status_code == 200
    assert updated.json()["learning_goal"] == "Master algebra"
    client.post("/auth/logout")
    client.post("/auth/register", json={"email": "two@example.com", "password": "password-123"})
    own_profile = client.get("/users/me/profile")
    assert own_profile.status_code == 200
    assert own_profile.json()["learning_goal"] == ""


def test_document_upload_and_cross_account_isolation(client):
    client.post("/auth/register", json={"email": "doc-owner@example.com", "password": "password-123"})
    uploaded = client.post("/documents", files={"file": ("biology.txt", b"Cells are the basic unit of life.", "text/plain")})
    assert uploaded.status_code == 201
    document_id = uploaded.json()["id"]
    assert uploaded.json()["character_count"] > 0
    assert client.get(f"/documents/{document_id}").status_code == 200
    client.post("/auth/logout")
    client.post("/auth/register", json={"email": "other-owner@example.com", "password": "password-123"})
    assert client.get(f"/documents/{document_id}").status_code == 404
    assert client.delete(f"/documents/{document_id}").status_code == 404


def test_upload_rejects_unsupported_and_empty_files(client):
    client.post("/auth/register", json={"email": "upload@example.com", "password": "password-123"})
    unsupported = client.post("/documents", files={"file": ("notes.exe", b"nope", "application/octet-stream")})
    assert unsupported.status_code == 415
    empty = client.post("/documents", files={"file": ("empty.txt", b"", "text/plain")})
    assert empty.status_code == 400


def test_study_plan_is_personal_and_completable(client):
    client.post("/auth/register", json={"email": "planner@example.com", "password": "password-123"})
    generated = client.post("/study-plan/generate", json={"goal": "Prepare for biology", "days": 4, "minutes_per_day": 25})
    assert generated.status_code == 200
    assert len(generated.json()["tasks"]) == 4
    task_id = generated.json()["tasks"][0]["id"]
    assert client.post(f"/study-plan/{task_id}/complete").json()["completed"] is True
    assert client.get("/study-plan").json()[0]["completed"] is True


def test_ai_tools_require_provider_configuration(client):
    client.post("/auth/register", json={"email": "ai@example.com", "password": "password-123"})
    uploaded = client.post("/documents", files={"file": ("notes.txt", b"Photosynthesis converts light energy into chemical energy.", "text/plain")})
    document_id = uploaded.json()["id"]
    assert client.post("/tutor/ask", json={"question": "Explain photosynthesis"}).status_code == 503
    assert client.post("/flashcards/generate", json={"document_id": document_id, "count": 3}).status_code == 503
