from fastapi import APIRouter, Depends
from app.core.deps import require_admin
from app.core.security import hash_password, verify_password
from app.main import app

PW = "Passw0rd123"


def test_password_is_hashed_not_plain():
    h = hash_password(PW)
    assert h != PW and verify_password(PW, h) and not verify_password("wrong", h)


def test_register_success_returns_token_and_no_password(client):
    r = client.post("/api/auth/register", json={"name": "Asha", "email": "A@Example.com", "password": PW})
    assert r.status_code == 201
    body = r.json()
    assert body["access_token"] and body["user"]["email"] == "a@example.com"
    assert body["user"]["role"] == "student" and "password" not in str(body).lower().replace("access", "")


def test_register_cannot_self_assign_admin(client):
    r = client.post("/api/auth/register", json={"name": "Eve", "email": "e@x.com", "password": PW, "role": "admin"})
    assert r.json()["user"]["role"] == "student"


def test_register_duplicate_email_rejected(client, make_user):
    make_user()
    r = client.post("/api/auth/register", json={"name": "Dup", "email": "stu@example.com", "password": PW})
    assert r.status_code == 409


def test_register_weak_password_rejected(client):
    r = client.post("/api/auth/register", json={"name": "Weak", "email": "w@x.com", "password": "alllettersonly"})
    assert r.status_code == 422


def test_login_success(client, make_user):
    make_user()
    r = client.post("/api/auth/login", json={"email": "stu@example.com", "password": PW})
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"


def test_login_invalid_password_and_unknown_email_same_error(client, make_user):
    make_user()
    bad_pw = client.post("/api/auth/login", json={"email": "stu@example.com", "password": "Wrong12345"})
    no_user = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": PW})
    assert bad_pw.status_code == no_user.status_code == 401
    assert bad_pw.json() == no_user.json()


def test_profile_requires_authentication(client):
    assert client.get("/api/student/profile").status_code == 401
    assert client.get("/api/student/profile", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_profile_update_persists(client, make_user):
    h = make_user()
    payload = {"branch": "CSE", "year": 3, "qualification": "B.Tech", "target_career": "Data Analyst",
               "skills": [{"name": "Python", "self_level": 70}], "interests": ["AI"]}
    assert client.put("/api/student/profile", json=payload, headers=h).status_code == 200
    got = client.get("/api/student/profile", headers=h).json()
    assert got["branch"] == "CSE" and got["year"] == 3 and got["skills"][0]["name"] == "Python"


def test_profile_update_validation_and_protected_fields(client, make_user):
    h = make_user()
    assert client.put("/api/student/profile", json={"year": 99}, headers=h).status_code == 422
    client.put("/api/student/profile", json={"role": "admin", "email": "hack@x.com"}, headers=h)
    got = client.get("/api/student/profile", headers=h).json()
    assert got["role"] == "student" and got["email"] == "stu@example.com"


def test_students_have_separate_private_data(client, make_user):
    h1, h2 = make_user("one@x.com"), make_user("two@x.com")
    client.put("/api/student/profile", json={"branch": "ECE"}, headers=h1)
    assert client.get("/api/student/profile", headers=h2).json()["branch"] is None


def test_forgot_and_reset_password_flow_single_use(client, make_user):
    make_user()
    tok = client.post("/api/auth/forgot-password", json={"email": "stu@example.com"}).json()["dev_reset_token"]
    assert client.post("/api/auth/reset-password", json={"token": tok, "new_password": "NewPass456"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "stu@example.com", "password": "NewPass456"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "stu@example.com", "password": PW}).status_code == 401
    assert client.post("/api/auth/reset-password", json={"token": tok, "new_password": "Another789"}).status_code == 400


def test_forgot_password_does_not_reveal_unknown_email(client):
    r = client.post("/api/auth/forgot-password", json={"email": "ghost@x.com"})
    assert r.status_code == 200 and "dev_reset_token" not in r.json()


def test_access_token_cannot_be_used_as_reset_token(client, make_user):
    h = make_user()
    access = h["Authorization"].split()[1]
    r = client.post("/api/auth/reset-password", json={"token": access, "new_password": "NewPass456"})
    assert r.status_code == 400


def test_require_admin_blocks_students(client, make_user):
    probe = APIRouter()

    @probe.get("/api/_probe/admin")
    async def admin_only(_=Depends(require_admin)):
        return {"ok": True}

    app.include_router(probe)
    h = make_user()
    assert client.get("/api/_probe/admin", headers=h).status_code == 403
    assert client.get("/api/_probe/admin").status_code == 401
