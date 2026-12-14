"""Authentication and student profile Pydantic schemas."""

from typing import Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    college_name: str = Field(default="", max_length=150)
    branch: str = Field(default="", max_length=100)
    academic_year: str = Field(default="1st Year", max_length=40)
    technical_skills: Dict[str, int] = Field(default_factory=dict)
    career_interests: List[str] = Field(default_factory=list)

    @field_validator("technical_skills")
    @classmethod
    def validate_skills(cls, value: Dict[str, int]) -> Dict[str, int]:
        cleaned: Dict[str, int] = {}
        for k, v in value.items():
            name = k.strip()
            if not name:
                continue
            if v < 0 or v > 100:
                raise ValueError(f"Skill proficiency for '{name}' must be between 0 and 100.")
            cleaned[name] = int(v)
        return cleaned


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    college_name: Optional[str] = Field(default=None, max_length=150)
    branch: Optional[str] = Field(default=None, max_length=100)
    academic_year: Optional[str] = Field(default=None, max_length=40)
    technical_skills: Optional[Dict[str, int]] = None
    career_interests: Optional[List[str]] = None
    target_career_id: Optional[str] = None
    bio: Optional[str] = Field(default=None, max_length=500)

    @field_validator("technical_skills")
    @classmethod
    def validate_skills(cls, value: Optional[Dict[str, int]]) -> Optional[Dict[str, int]]:
        if value is None:
            return None
        cleaned: Dict[str, int] = {}
        for k, v in value.items():
            name = k.strip()
            if not name:
                continue
            if v < 0 or v > 100:
                raise ValueError(f"Skill proficiency for '{name}' must be between 0 and 100.")
            cleaned[name] = int(v)
        return cleaned


class UserPublic(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: str
    college_name: str = ""
    branch: str = ""
    academic_year: str = ""
    technical_skills: Dict[str, int] = Field(default_factory=dict)
    career_interests: List[str] = Field(default_factory=list)
    target_career_id: Optional[str] = None
    bio: str = ""
    is_active: bool = True
    created_at: str
    updated_at: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic
