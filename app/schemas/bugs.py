
from pydantic import BaseModel, Field


class BugSubmission(BaseModel):
    title: str = Field(
        ...,
        min_length=3,
        max_length=200,
        description="Short title describing the bug",
    )

    description: str = Field(
        ...,
        min_length=10,
        description="Detailed description of the bug",
    )

    stack_trace: str | None = Field(
        default=None,
        description="Optional exception or stack trace",
    )

    logs: str | None = Field(
        default=None,
        description="Optional application logs",
    )

    environment: str | None = Field(
        default=None,
        description="Environment where the bug occurred",
    )


class ResolvedBugConfirmation(BaseModel):
    resolution: str = Field(
        ...,
        min_length=3,
        description="Confirmed resolution of the bug",
    )

    root_cause: str = Field(
        ...,
        min_length=3,
        description="Verified root cause of the bug",
    )

    fix: str = Field(
        ...,
        min_length=3,
        description="Fix successfully applied to resolve the bug",
    )

    confirmed_resolved: bool = Field(
        ...,
        description="Human confirmation that the bug is resolved",
    )
