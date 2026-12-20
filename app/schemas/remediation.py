
from pydantic import BaseModel, Field


class RemediationResult(BaseModel):
    recommended_fix: str = Field(
        min_length=1,
        description="Specific technical fix recommended for the reported bug"
    )

    alternative_fixes: list[str] = Field(
        default_factory=list,
        description="Alternative approaches to resolve the bug"
    )

    investigation_steps: list[str] = Field(
        default_factory=list,
        description="Steps to investigate and verify the recommended fix"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1"
    )

    supporting_evidence: list[str] = Field(
        default_factory=list,
        description="Historical resolutions and evidence supporting the recommendation"
    )

    reasoning: str = Field(
        min_length=1,
        description="Explanation of why the recommended fix is appropriate"
    )
