from pydantic import BaseModel, Field


class SkillEntry(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    self_level: int = Field(ge=0, le=100)


class ProfileUpdate(BaseModel):
    """Only these fields can be edited; email, role and password are not accepted here."""
    name: str | None = Field(default=None, min_length=2, max_length=80)
    qualification: str | None = Field(default=None, max_length=120)
    branch: str | None = Field(default=None, max_length=80)
    year: int | None = Field(default=None, ge=1, le=6)
    skills: list[SkillEntry] | None = None
    interests: list[str] | None = None
    target_career: str | None = Field(default=None, max_length=80)
