"""Authentication endpoints: register, login, logout, current user."""

from typing import Any, Dict

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.rate_limit import rate_limit_auth
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    revoke_token,
    verify_password,
)
from app.database.connection import get_database
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserPublic
from app.utils.helpers import new_id, utc_now_iso

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _to_public_user(doc: Dict[str, Any]) -> UserPublic:
    return UserPublic(
        id=doc["id"],
        full_name=doc["full_name"],
        email=doc["email"],
        role=doc["role"],
        college_name=doc.get("college_name", ""),
        branch=doc.get("branch", ""),
        academic_year=doc.get("academic_year", ""),
        technical_skills=doc.get("technical_skills") or {},
        career_interests=doc.get("career_interests") or [],
        target_career_id=doc.get("target_career_id"),
        bio=doc.get("bio", ""),
        is_active=doc.get("is_active", True),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register_student(
    payload: RegisterRequest,
    _rl: None = Depends(rate_limit_auth),
    db: Any = Depends(get_database),
) -> AuthResponse:
    """Register a new student account. Never accepts client-supplied admin role."""
    normalized_email = payload.email.strip().lower()
    existing = await db["users"].find_one({"email": normalized_email})
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    now = utc_now_iso()
    user_doc = {
        "id": new_id(),
        "full_name": payload.full_name.strip(),
        "email": normalized_email,
        "password_hash": hash_password(payload.password),
        "role": "student",  # Strictly enforced server-side
        "college_name": payload.college_name.strip(),
        "branch": payload.branch.strip(),
        "academic_year": payload.academic_year.strip(),
        "technical_skills": payload.technical_skills,
        "verified_assessment_scores": {},
        "career_interests": [i.strip() for i in payload.career_interests if i.strip()],
        "target_career_id": None,
        "bio": "",
        "is_active": True,
        "is_seed": False,
        "created_at": now,
        "updated_at": now,
    }
    await db["users"].insert_one(user_doc)
    token = create_access_token(
        subject=user_doc["id"],
        role=user_doc["role"],
        email=user_doc["email"],
    )
    return AuthResponse(access_token=token, user=_to_public_user(user_doc))


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    _rl: None = Depends(rate_limit_auth),
    db: Any = Depends(get_database),
) -> AuthResponse:
    """Authenticate student or admin and return a signed JWT."""
    normalized_email = payload.email.strip().lower()
    user = await db["users"].find_one({"email": normalized_email})
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    token = create_access_token(
        subject=user["id"],
        role=user["role"],
        email=user["email"],
    )
    return AuthResponse(access_token=token, user=_to_public_user(user))


@router.post("/logout")
async def logout(current_user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, str]:
    """Revoke current access token."""
    token = current_user.get("_token")
    if token:
        revoke_token(token)
    return {"message": "Successfully logged out."}


@router.get("/me", response_model=UserPublic)
async def get_me(current_user: Dict[str, Any] = Depends(get_current_user)) -> UserPublic:
    """Return the authenticated user's profile."""
    return _to_public_user(current_user)
