from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CandidateProfileRequest(BaseModel):
    phone: Optional[str] = Field(default=None, max_length=20)
    location: Optional[str] = Field(default=None, max_length=150)
    education: Optional[str] = None
    experience_years: Optional[float] = Field(default=None, ge=0, le=60)

class CandidateProfileResponse(BaseModel):
    id: int
    user_id: int
    phone: Optional[str] = None
    location: Optional[str] = None
    education: Optional[str] = None
    experience_years: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class CandidateProfileResult(BaseModel):
    profile: CandidateProfileResponse