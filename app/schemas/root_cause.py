from pydantic import BaseModel, Field


class RootCauseResult(BaseModel):
    root_cause: str = Field(
        min_length=1,
        description="Probable root cause of the bug"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1"
    )

    supporting_evidence: list[str] = Field(
        default_factory=list,
        description="Historical evidence supporting the root cause"
    )

    reasoning: str = Field(
        min_length=1,
        description="Reasoning behind the root cause hypothesis"
    )