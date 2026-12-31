from pydantic import BaseModel, Field
from typing import List, Optional


class ResumeSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    skills: List[str] = Field(default_factory=list)

    min_experience: Optional[float] = Field(
        default=None,
        ge=0,
        le=50
    )

    location: Optional[str] = Field(
        default=None, max_length=150
    )

    limit: int = Field(default=10, ge=1, le=500)
    offset: int = Field(default=0, ge=0)
    
