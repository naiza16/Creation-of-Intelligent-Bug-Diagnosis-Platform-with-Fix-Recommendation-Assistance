from pydantic import BaseModel, Field


class LogAnalysisResult(BaseModel):
    exception_type: str | None = Field(
        default=None,
        description="Type of exception or error detected in the logs",
    )

    error_message: str | None = Field(
        default=None,
        description="Main error message extracted from the logs",
    )

    failure_point: str | None = Field(
        default=None,
        description="Location where the failure occurred",
    )

    file_name: str | None = Field(
        default=None,
        description="Source file where the failure occurred",
    )

    class_name: str | None = Field(
        default=None,
        description="Class associated with the failure",
    )

    method_name: str | None = Field(
        default=None,
        description="Method or function associated with the failure",
    )

    line_number: int | None = Field(
        default=None,
        ge=1,
        description="Line number where the failure occurred",
    )

    code_path: str | None = Field(
        default=None,
        description="Execution path leading to the failure",
    )

    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence score between 0 and 1",
    )

    reasoning: str = Field(
        min_length=1,
        description="Reasoning behind the log analysis",
    )