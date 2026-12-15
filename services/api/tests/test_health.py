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


def test_health_endpoint(client):\n    response = client.get("/health")\n    assert response.headers["x-content-type-options"] == "nosniff"\n\ndef test_untrusted_origin_is_rejected_for_state_changes(client):\n    response = client.post("/auth/register", headers={"Origin": "https://attacker.example"}, json={"email": "blocked@example.com", "password": "password-123"})\n    assert response.status_code == 403\n\ndef test_allowed_origin_can_register(client):\n    response = client.post("/auth/register", headers={"Origin": "http://localhost:3000"}, json={"email": "allowed@example.com", "password": "password-123"})\n    assert response.status_code == 201\n\ndef test_health_endpoint_duplicate_marker(client):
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


def test_quiz_scoring_and_analytics_are_account_scoped(client, monkeypatch):
    from app.routers import quizzes as quiz_router

    async def fake_generate_json(system_prompt, user_prompt):
        return {"questions": [
            {"question": f"Question {i + 1}?", "options": ["A", "B", "C", "D"], "correct_index": 1, "explanation": "B is supported by the notes."}
            for i in range(3)
        ]}

    monkeypatch.setattr(quiz_router, "generate_json", fake_generate_json)
    client.post("/auth/register", json={"email": "quiz-owner@example.com", "password": "password-123"})
    upload = client.post("/documents", files={"file": ("notes.txt", b"Core study notes.", "text/plain")})
    document_id = upload.json()["id"]

    generated = client.post("/quizzes/generate", json={"document_id": document_id, "count": 3})
    assert generated.status_code == 200
    quiz_id = generated.json()["id"]
    assert "correct_index" not in generated.json()["questions"][0]

    quiz = client.get(f"/quizzes/{quiz_id}")
    assert quiz.status_code == 200
    assert "correct_index" not in quiz.json()["questions"][0]

    submitted = client.post(f"/quizzes/{quiz_id}/attempts", json={"answers": [1, 0, 1]})
    assert submitted.status_code == 200
    assert submitted.json()["score"] == 2
    assert submitted.json()["percentage"] == 67

    summary = client.get("/analytics/summary")
    assert summary.status_code == 200
    assert summary.json()["quizzes_completed"] == 1
    assert summary.json()["quiz_accuracy"] == 67

    client.post("/auth/logout")
    client.post("/auth/register", json={"email": "quiz-other@example.com", "password": "password-123"})
    assert client.get(f"/quizzes/{quiz_id}").status_code == 404
    assert client.get("/analytics/summary").json()["quizzes_completed"] == 0


def test_scanned_pdf_is_queued_for_background_ocr(client, monkeypatch):
    import io
    from pypdf import PdfWriter
    from app.routers import documents as document_router

    queued = []
    monkeypatch.setattr(document_router, "enqueue_ocr_task", queued.append)
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    output = io.BytesIO()
    writer.write(output)

    client.post("/auth/register", json={"email": "ocr@example.com", "password": "password-123"})
    uploaded = client.post("/documents", files={"file": ("scan.pdf", output.getvalue(), "application/pdf")})
    assert uploaded.status_code == 201
    assert uploaded.json()["processing_status"] == "queued"
    assert uploaded.json()["character_count"] == 0
    assert queued == [uploaded.json()["id"]]
    listed = client.get("/documents")
    assert listed.json()[0]["processing_status"] == "queued"


def test_adaptive_recommendations_use_learning_signals_and_are_account_scoped(client):
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from app.models import Flashcard, PlanTask, StudyDocument, QuizAttempt, Quiz, User

    client.post("/auth/register", json={"email": "adaptive@example.com", "password": "password-123"})
    with TestingSessionLocal() as db:
        owner = db.scalar(select(User).where(User.email == "adaptive@example.com"))
        document = StudyDocument(user_id=owner.id, filename="algebra.txt", file_type="txt", content="Algebra notes", character_count=13)
        db.add(document)
        db.flush()
        card = Flashcard(user_id=owner.id, document_id=document.id, question="Define a variable", answer="A symbol", due_at=datetime.now(timezone.utc) - timedelta(days=1))
        quiz = Quiz(user_id=owner.id, document_id=document.id, title="Algebra quiz", questions_json="[]")
        db.add_all([card, quiz])
        db.flush()
        db.add(QuizAttempt(user_id=owner.id, quiz_id=quiz.id, score=1, total=4, answers_json="[0,0,0,0]"))
        db.add(PlanTask(user_id=owner.id, day_number=1, title="Review equations", description="Practice", estimated_minutes=20))
        db.commit()

    response = client.get("/adaptive/recommendations")
    assert response.status_code == 200
    data = response.json()
    assert data["quiz_accuracy"] == 25
    assert data["due_cards"] == 1
    keys = [item["key"] for item in data["recommendations"]]
    assert "review-due" in keys
    assert "strengthen-quiz-topics" in keys
    assert "complete-plan" in keys

    client.post("/auth/logout")
    client.post("/auth/register", json={"email": "adaptive-other@example.com", "password": "password-123"})
    other = client.get("/adaptive/recommendations")
    assert other.status_code == 200
    assert other.json()["due_cards"] == 0
    assert other.json()["quiz_accuracy"] is None


def test_daily_activity_tracks_reviews_quizzes_and_tasks_in_profile_timezone(client):
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select
    from app.models import Flashcard, PlanTask, StudyDocument, QuizAttempt, Quiz, User

    client.post("/auth/register", json={"email": "activity@example.com", "password": "password-123"})
    client.put("/users/me/profile", json={"display_name": "Learner", "learning_goal": "Study daily", "timezone": "Asia/Karachi"})
    with TestingSessionLocal() as db:
        owner = db.scalar(select(User).where(User.email == "activity@example.com"))
        document = StudyDocument(user_id=owner.id, filename="notes.txt", file_type="txt", content="Study notes", character_count=11)
        db.add(document)
        db.flush()
        quiz = Quiz(user_id=owner.id, document_id=document.id, title="Practice", questions_json="[]")
        db.add(quiz)
        db.flush()
        now = datetime.now(timezone.utc)
        card = Flashcard(user_id=owner.id, document_id=document.id, question="Q", answer="A")
        db.add(card)
        db.add(PlanTask(user_id=owner.id, day_number=1, title="Read", description="Read notes", estimated_minutes=15, completed_at=now))
        db.add(QuizAttempt(user_id=owner.id, quiz_id=quiz.id, score=1, total=1, answers_json="[0]", completed_at=now))
        db.commit()
        card_id = card.id

    reviewed = client.post(f"/flashcards/{card_id}/review")
    assert reviewed.status_code == 200
    assert reviewed.json()["review_count"] == 1
    response = client.get("/analytics/activity")
    assert response.status_code == 200
    data = response.json()
    assert data["timezone"] == "Asia/Karachi"
    assert data["daily_goal"] == 3
    assert data["today_actions"] == 3
    assert data["current_streak"] >= 1
    assert data["best_streak"] >= 1
    assert data["week"][-1]["goal_met"] is True

    client.post("/auth/logout")
    client.post("/auth/register", json={"email": "activity-other@example.com", "password": "password-123"})
    other = client.get("/analytics/activity")
    assert other.status_code == 200
    assert other.json()["today_actions"] == 0
    assert other.json()["current_streak"] == 0


def test_custom_study_preferences_update_activity_and_reminder(client):
    client.post("/auth/register", json={"email": "preferences@example.com", "password": "password-123"})
    defaults = client.get("/users/me/study-preferences")
    assert defaults.status_code == 200
    assert defaults.json() == {"daily_goal_actions": 3, "reminder_enabled": False, "reminder_time": "18:00"}

    invalid_goal = client.put("/users/me/study-preferences", json={"daily_goal_actions": 0, "reminder_enabled": True, "reminder_time": "19:30"})
    assert invalid_goal.status_code == 422
    invalid_time = client.put("/users/me/study-preferences", json={"daily_goal_actions": 5, "reminder_enabled": True, "reminder_time": "25:99"})
    assert invalid_time.status_code == 422

    from datetime import datetime, timezone
    reminder_time = datetime.now(timezone.utc).strftime("%H:%M")
    updated = client.put("/users/me/study-preferences", json={"daily_goal_actions": 5, "reminder_enabled": True, "reminder_time": reminder_time})
    assert updated.status_code == 200
    assert updated.json() == {"daily_goal_actions": 5, "reminder_enabled": True, "reminder_time": reminder_time}

    activity = client.get("/analytics/activity")
    assert activity.status_code == 200
    assert activity.json()["daily_goal"] == 5
    assert activity.json()["reminder_enabled"] is True
    assert activity.json()["reminder_time"] == reminder_time
    assert activity.json()["reminder_due"] is True
    assert activity.json()["today_actions"] == 0

    client.post("/auth/logout")
    client.post("/auth/register", json={"email": "preferences-other@example.com", "password": "password-123"})
    other = client.get("/users/me/study-preferences")
    assert other.status_code == 200
    assert other.json()["daily_goal_actions"] == 3
    assert other.json()["reminder_enabled"] is False
