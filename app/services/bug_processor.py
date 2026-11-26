from app.schemas.bugs import BugSubmission


def clean_text(value: str | None) -> str | None:
    """Remove unnecessary whitespace from optional text."""
    if value is None:
        return None

    cleaned = value.strip()
    return cleaned if cleaned else None


def process_bug(bug: BugSubmission) -> dict:
    """
    Normalize a manually submitted bug report
    before sending it to the diagnosis pipeline.
    """

    return {
        "title": bug.title.strip(),
        "description": bug.description.strip(),
        "stack_trace": clean_text(bug.stack_trace),
        "logs": clean_text(bug.logs),
        "environment": clean_text(bug.environment),
    }


def process_uploaded_bug(
    filename: str,
    content: str,
) -> dict:
    """
    Normalize a bug report uploaded as a text/log file.
    """

    cleaned_content = content.strip()

    return {
        "source": "file_upload",
        "filename": filename,
        "content": cleaned_content,
        "content_length": len(cleaned_content),
    }