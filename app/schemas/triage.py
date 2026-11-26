from typing import Literal

from pydantic import BaseModel, Field


class TriageResult(BaseModel):
    severity: Literal["Critical", "High", "Medium", "Low"] = Field(
        description="Impact level of the bug"
    )

    priority: Literal["P0", "P1", "P2", "P3", "P4"] = Field(
        description="Urgency of resolving the bug"
    )

    component: str = Field(
        min_length=1,
        description="Affected software component"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1"
    )

    reasoning: str = Field(
        min_length=1,
        description="Reasoning behind the triage decision"
    )