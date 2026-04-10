"""
models/schemas.py
-----------------
Pydantic models for request/response validation.
These serve as the single source of truth for data shapes across the system.
"""

from typing import List, Optional
from pydantic import BaseModel, Field, validator


# ---------------------------------------------------------------------------
# Request Models
# ---------------------------------------------------------------------------

class UserProfile(BaseModel):
    """
    Represents a citizen's profile submitted via POST /recommend.
    All fields are optional; the Planner Agent handles missing data gracefully.
    """
    age:      Optional[int]   = Field(None, ge=0, le=120, description="Age of the user in years")
    income:   Optional[int]   = Field(None, ge=0,          description="Annual household income in INR")
    state:    Optional[str]   = Field(None,                 description="Indian state, e.g. 'Tamil Nadu'")
    category: Optional[str]   = Field(None,                 description="Occupation category: student | farmer | bpl | self_employed | senior | parent")
    gender:   Optional[str]   = Field(None,                 description="Gender: male | female | other (affects some schemes)")
    name:     Optional[str]   = Field(None,                 description="User's name (used for personalisation)")

    @validator("category", pre=True, always=True)
    def lowercase_category(cls, v):
        return v.lower().strip() if v else v

    @validator("state", pre=True, always=True)
    def titlecase_state(cls, v):
        return v.strip().title() if v else v


# ---------------------------------------------------------------------------
# Internal Models (used between agents)
# ---------------------------------------------------------------------------

class StructuredProfile(BaseModel):
    """
    Normalised user profile produced by the Planner Agent.
    Contains the same fields as UserProfile plus derived flags and warnings.
    """
    age:              Optional[int]
    income:           Optional[int]
    state:            Optional[str]
    category:         Optional[str]
    gender:           Optional[str]
    name:             Optional[str]
    missing_fields:   List[str]  = Field(default_factory=list, description="Fields absent from the original input")
    profile_complete: bool       = Field(True, description="False when critical fields are missing")


class SchemeResult(BaseModel):
    """A single scheme returned by the Retriever Agent."""
    id:          str
    name:        str
    category:    str
    benefits:    str
    description: str
    apply_link:  str
    score:       float = Field(0.0, description="Relevance score used for ranking (higher = better)")
    tags:        List[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Response Models
# ---------------------------------------------------------------------------

class SchemeAdvice(BaseModel):
    """Enriched scheme with advisory content from the Advisor Agent."""
    name:       str
    benefits:   str
    reason:     str   = Field(description="Why this user qualifies")
    next_steps: List[str]
    apply_link: str


class RecommendationResponse(BaseModel):
    """
    Final API response from POST /recommend.
    Strictly typed so consumers can rely on its shape.
    """
    top_schemes:   List[SchemeAdvice]
    other_schemes: List[SchemeAdvice]
    reasoning:     str = Field(description="Overall reasoning narrative from the Advisor Agent")
    next_steps:    List[str] = Field(description="Generic action items for the user")
    warnings:      List[str] = Field(default_factory=list, description="Alerts for incomplete profiles or no matches")
