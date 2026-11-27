from pydantic import BaseModel, Field


class DuplicateDetectionResult(BaseModel):
    is_duplicate: bool = Field(
        description="Whether the current bug is likely to be a duplicate of a historical bug"
    )

    similar_bug_id: str | None = Field(
        default=None,
        description="ID of the most similar historical bug"
    )

    similarity: float = Field(
        ge=0.0,
        description="Similarity score based on historical bug retrieval"
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence in the duplicate detection decision"
    )

    reasoning: str = Field(
        min_length=1,
        description="Reasoning behind the duplicate detection decision"
    )

    evidence: list[str] = Field(
        default_factory=list,
        description="Evidence supporting the duplicate detection decision"
   )