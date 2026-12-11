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
