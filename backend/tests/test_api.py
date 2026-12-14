"""Comprehensive 20-test suite covering Auth, Assessments, Skill Gap, Careers, AI/RAG, Roadmaps, Admin, Privacy & Errors."""

from unittest.mock import AsyncMock, patch
import pytest
from pydantic import ValidationError

from app.ai.schemas import SkillGapAIExplanation
from app.core.config import get_settings


def _register_student(client, email="alice@college.edu", full_name="Alice Sharma", password="Password@123"):
    return client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "college_name": "NIT Engineering College",
            "branch": "Computer Science",
            "academic_year": "3rd Year",
            "technical_skills": {"Python": 75, "SQL": 40},
            "career_interests": ["Data Science", "AI"],
        },
    )


def test_01_student_registration(client):
    resp = _register_student(client)
    assert resp.status_code == 201
    data = resp.json()
    assert data["access_token"]
    assert data["user"]["email"] == "alice@college.edu"
    assert data["user"]["role"] == "student"


def test_02_duplicate_registration_blocked(client):
    assert _register_student(client).status_code == 201
    dup = _register_student(client)
    assert dup.status_code == 409
    assert "already exists" in dup.json()["detail"].lower()


def test_03_valid_login(client):
    _register_student(client)
    resp = client.post("/api/auth/login", json={"email": "alice@college.edu", "password": "Password@123"})
    assert resp.status_code == 200
    assert resp.json()["access_token"]


def test_04_invalid_login(client):
    _register_student(client)
    resp = client.post("/api/auth/login", json={"email": "alice@college.edu", "password": "WrongPassword"})
    assert resp.status_code == 401


def test_05_jwt_auth_and_logout(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@college.edu"

    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200

    after_logout = client.get("/api/auth/me", headers=headers)
    assert after_logout.status_code == 401


def test_06_unauthorized_access_rejected(client):
    assert client.get("/api/student/profile").status_code == 401
    assert client.get("/api/student/dashboard").status_code == 401
    assert client.get("/api/admin/dashboard").status_code == 401


def test_07_admin_authorization_and_rbac(client):
    student = _register_student(client).json()
    student_headers = {"Authorization": f"Bearer {student['access_token']}"}
    assert client.get("/api/admin/dashboard", headers=student_headers).status_code == 403
    assert client.get("/api/admin/students", headers=student_headers).status_code == 403

    settings = get_settings()
    admin_login = client.post(
        "/api/auth/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert admin_login.status_code == 200
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    dash = client.get("/api/admin/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    assert dash.json()["metrics"]["total_students"] == 1


def test_08_profile_update(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.put(
        "/api/student/profile",
        headers=headers,
        json={
            "college_name": "IIT Delhi",
            "academic_year": "4th Year",
            "technical_skills": {"Python": 85, "SQL": 60, "Machine Learning": 45},
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["college_name"] == "IIT Delhi"
    assert body["technical_skills"]["Python"] == 85


def test_09_assessment_retrieval_hides_answers(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.get("/api/assessments?category=Python", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["questions"]) == 3
    for q in data["questions"]:
        assert "correct_option" not in q
        assert "explanation" not in q


def test_10_and_11_assessment_submission_and_automatic_scoring(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    # Correct answers for seeded Python questions: q-py-1 -> 0, q-py-2 -> 1, q-py-3 -> 1
    # Submit 2 right, 1 wrong => exact score 66.67%
    resp = client.post(
        "/api/assessments/submit",
        headers=headers,
        json={
            "category": "Python",
            "difficulty": "mixed",
            "answers": {"q-py-1": 0, "q-py-2": 1, "q-py-3": 3},
            "time_taken_seconds": 120,
        },
    )
    assert resp.status_code == 201
    result = resp.json()
    assert result["total_questions"] == 3
    assert result["correct_answers"] == 2
    assert result["score_percentage"] == pytest.approx(66.67, abs=0.01)

    hist = client.get("/api/assessments/history", headers=headers)
    assert hist.status_code == 200
    assert hist.json()["count"] == 1


def test_12_skill_gap_calculation_deterministic(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.post(
        "/api/skill-gap/analyze",
        headers=headers,
        json={"career_id": "career-data-scientist", "include_ai_explanation": True},
    )
    assert resp.status_code == 200
    report = resp.json()
    assert report["career_title"] == "Data Scientist"
    assert report["overall_gap_percentage"] > 0
    assert "Machine Learning" in report["missing_skills"]
    assert "SQL" in report["weak_skills"]
    # Python is 75 vs 90 required => gap 15
    py_row = next(c for c in report["comparisons"] if c["skill"] == "Python")
    assert py_row["current_level"] == 75
    assert py_row["required_level"] == 90
    assert py_row["gap"] == 15
    assert report["ai_status"] == "NOT_CONFIGURED"
    assert len(report["rag_sources"]) > 0


def test_13_career_compatibility_calculation(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    resp = client.post(
        "/api/careers/recommend",
        headers=headers,
        json={"include_ai_explanation": False},
    )
    assert resp.status_code == 200
    recs = resp.json()["recommendations"]
    assert len(recs) == 7
    scores = [r["compatibility_percentage"] for r in recs]
    assert scores == sorted(scores, reverse=True)
    # Save goal
    goal = client.post(
        "/api/careers/select-goal",
        headers=headers,
        json={"career_id": recs[0]["career_id"]},
    )
    assert goal.status_code == 200


def test_14_ai_response_pydantic_validation_and_mocked_gemini(client):
    with pytest.raises(ValidationError):
        SkillGapAIExplanation.model_validate({"executive_summary": "short"})

    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Without GEMINI_API_KEY configured, /api/ai/skill-analysis must honestly report 503 NOT CONFIGURED
    unconfigured = client.post(
        "/api/ai/skill-analysis",
        headers=headers,
        json={"career_id": "career-data-scientist"},
    )
    assert unconfigured.status_code == 503

    # With Gemini configured and returning valid structured JSON, explanation succeeds without altering scores
    mocked_ai = {
        "data": {
            "executive_summary": "Your Python baseline is solid at 75%, while SQL and ML require focused study.",
            "priority_focus_areas": ["Machine Learning", "SQL"],
            "actionable_recommendations": ["Complete SQL joins & window function drills."],
            "study_strategy": "Allocate 6 hours weekly to ML projects and 4 hours to SQL analytics.",
            "referenced_sources": ["Data Scientist & Data Analyst Career Guide"],
        },
        "model": "gemini-2.5-flash",
        "token_usage": {"prompt_tokens": 120, "completion_tokens": 80, "total_tokens": 200},
    }
    with patch("app.services.skill_gap_service.gemini_service.is_configured", return_value=True), patch(
        "app.services.skill_gap_service.gemini_service.explain_skill_gap",
        new=AsyncMock(return_value=mocked_ai),
    ):
        ai_resp = client.post(
            "/api/skill-gap/analyze",
            headers=headers,
            json={"career_id": "career-data-scientist", "include_ai_explanation": True},
        )
    assert ai_resp.status_code == 200
    body = ai_resp.json()
    assert body["ai_status"] == "GENERATED"
    assert "Machine Learning" in body["ai_explanation"]["priority_focus_areas"]


def test_15_and_16_roadmap_generation_progress_and_overwrite_protection(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    gen = client.post(
        "/api/roadmap/generate",
        headers=headers,
        json={"career_id": "career-python-dev", "weekly_hours": 10, "target_weeks": 12},
    )
    assert gen.status_code == 201
    roadmap = gen.json()
    assert len(roadmap["levels"]) == 3
    assert len(roadmap["tasks"]) >= 4
    assert roadmap["progress_percentage"] == 0.0

    first_task = roadmap["tasks"][0]
    upd = client.put(
        "/api/roadmap/progress",
        headers=headers,
        json={"roadmap_id": roadmap["id"], "task_id": first_task["task_id"], "status": "completed"},
    )
    assert upd.status_code == 200
    assert upd.json()["completed_tasks"] == 1
    assert upd.json()["progress_percentage"] > 0

    # Regenerating without confirm_overwrite=true must return 409 Conflict
    blocked = client.post(
        "/api/roadmap/generate",
        headers=headers,
        json={"career_id": "career-python-dev", "confirm_overwrite": False},
    )
    assert blocked.status_code == 409

    # Regenerating with confirm_overwrite=true succeeds
    allowed = client.post(
        "/api/roadmap/generate",
        headers=headers,
        json={"career_id": "career-python-dev", "confirm_overwrite": True},
    )
    assert allowed.status_code == 201


def test_17_student_data_privacy_enforced(client):
    alice = _register_student(client, email="alice@college.edu").json()
    bob = _register_student(client, email="bob@college.edu", full_name="Bob Patel").json()
    alice_h = {"Authorization": f"Bearer {alice['access_token']}"}
    bob_h = {"Authorization": f"Bearer {bob['access_token']}"}

    # Alice submits an assessment & generates a roadmap
    assess = client.post(
        "/api/assessments/submit",
        headers=alice_h,
        json={"category": "Python", "answers": {"q-py-1": 0}},
    ).json()
    road = client.post(
        "/api/roadmap/generate",
        headers=alice_h,
        json={"career_id": "career-python-dev"},
    ).json()

    # Bob must get 403 Forbidden on Alice's resources
    assert client.get(f"/api/assessments/{assess['id']}", headers=bob_h).status_code == 403
    assert client.get(f"/api/roadmap/{road['id']}", headers=bob_h).status_code == 403
    assert (
        client.put(
            "/api/roadmap/progress",
            headers=bob_h,
            json={"roadmap_id": road["id"], "task_id": road["tasks"][0]["task_id"], "status": "completed"},
        ).status_code
        == 403
    )


def test_18_api_error_handling_and_dashboard_live_data(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # 422 validation error on invalid skill score > 100
    bad_profile = client.put(
        "/api/student/profile",
        headers=headers,
        json={"technical_skills": {"Python": 150}},
    )
    assert bad_profile.status_code == 422
    assert bad_profile.json()["code"] == "VALIDATION_ERROR"

    # 404 on unknown assessment/career
    assert client.get("/api/assessments/non-existent-id", headers=headers).status_code == 404
    assert client.get("/api/careers/non-existent-career", headers=headers).status_code == 404

    # Dashboard pulls real live metrics
    dash = client.get("/api/student/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["stats"]["total_assessments_taken"] == 0


def test_19_admin_crud_careers_and_resources(client):
    settings = get_settings()
    admin_token = client.post(
        "/api/auth/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {admin_token}"}

    created_career = client.post(
        "/api/admin/careers",
        headers=headers,
        json={
            "title": "DevSecOps Engineer",
            "slug": "devsecops-engineer",
            "description": "Integrates automated security into CI/CD pipelines and cloud infrastructure.",
            "required_skills": {"Python": 80, "Web Development": 80},
            "recommended_courses": ["DevSecOps Foundations"],
            "career_opportunities": ["DevSecOps Engineer"],
        },
    )
    assert created_career.status_code == 201
    cid = created_career.json()["id"]

    updated = client.put(
        f"/api/admin/careers/{cid}",
        headers=headers,
        json={"salary_range": "$110k - $160k"},
    )
    assert updated.status_code == 200
    assert updated.json()["salary_range"] == "$110k - $160k"

    res = client.post(
        "/api/admin/resources",
        headers=headers,
        json={
            "title": "Container Security Checklist",
            "category": "Cybersecurity",
            "provider": "OWASP",
            "level": "intermediate",
            "url": "https://owasp.org/",
            "resource_type": "Guide",
        },
    )
    assert res.status_code == 201


def test_20_integrations_status_and_n8n_auth(client):
    reg = _register_student(client).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    status_resp = client.get("/api/integrations/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["n8n"]["status"] == "NOT_CONFIGURED"
    assert status_resp.json()["openclaw"]["status"] == "NOT_CONFIGURED"

    trig = client.post(
        "/api/integrations/n8n/trigger",
        headers=headers,
        json={"event_type": "assessment_completed", "user_id": reg["user"]["id"], "data": {"score": 90}},
    )
    assert trig.status_code == 200
    assert trig.json()["status"] == "NOT_CONFIGURED"

    # Inbound callback without secret must fail with 401
    cb_unauth = client.post("/api/integrations/n8n/webhook", json={"event_type": "test"})
    assert cb_unauth.status_code == 401
