from datetime import datetime, timezone
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.db import mongo
from app.models.auth import ForgotIn, LoginIn, RegisterIn, ResetIn

router = APIRouter(prefix="/api/auth", tags=["auth"])


def public_user(u: dict) -> dict:
    return {
        "id": str(u["_id"]), "name": u["name"], "email": u["email"], "role": u["role"],
        "qualification": u.get("qualification"), "branch": u.get("branch"), "year": u.get("year"),
        "skills": u.get("skills", []), "interests": u.get("interests", []),
        "target_career": u.get("target_career"),
    }


def _token_response(u: dict) -> dict:
    s = get_settings()
    token = create_token(str(u["_id"]), minutes=s.access_token_expire_minutes, extra={"role": u["role"]})
    return {"access_token": token, "token_type": "bearer", "user": public_user(u)}


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(body: RegisterIn, db=Depends(mongo.get_db)):
    email = body.email.lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    doc = {
        "name": body.name, "email": email, "password_hash": hash_password(body.password),
        "role": "student",  # role is never taken from client input
        "skills": [], "interests": [], "created_at": datetime.now(timezone.utc),
    }
    try:
        doc["_id"] = (await db.users.insert_one(doc)).inserted_id
    except Exception:  # unique index race
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    return _token_response(doc)


@router.post("/login")
async def login(body: LoginIn, db=Depends(mongo.get_db)):
    user = await db.users.find_one({"email": body.email.lower()})
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    return _token_response(user)


@router.post("/logout")
async def logout(_: dict = Depends(get_current_user)):
    # JWTs are stateless: the client discards the token. Server-side revocation is out of scope.
    return {"message": "Logged out. Discard the token on the client."}


@router.post("/forgot-password")
async def forgot_password(body: ForgotIn, db=Depends(mongo.get_db)):
    s = get_settings()
    user = await db.users.find_one({"email": body.email.lower()})
    resp: dict = {"message": "If that email is registered, a reset link has been sent."}
    if user:
        token = create_token(str(user["_id"]), minutes=s.reset_token_expire_minutes, purpose="reset",
                             extra={"pwf": user["password_hash"][-12:]})
        # TODO(Stage 8): deliver by email through n8n. Until then, token is exposed outside production only.
        if s.app_env != "production":
            resp["dev_reset_token"] = token
    return resp  # identical response whether or not the email exists (no user enumeration)


@router.post("/reset-password")
async def reset_password(body: ResetIn, db=Depends(mongo.get_db)):
    try:
        claims = decode_token(body.token, "reset")
        user = await db.users.find_one({"_id": ObjectId(claims["sub"])})
    except Exception:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset token")
    if not user or user["password_hash"][-12:] != claims.get("pwf"):  # token is single-use
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired reset token")
    await db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": hash_password(body.new_password)}})
    return {"message": "Password updated"}
