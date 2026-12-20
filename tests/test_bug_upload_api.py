
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import bugs as bugs_api


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mocked_upload_dependencies(monkeypatch):

    process_upload = Mock(
        return_value={
            "filename": "report.txt",
            "status": "processed",
        }
    )

    analyze_bug = Mock(
        return_value={
            "triage": {
                "severity": "High",
                "priority": "P1",
                "component": "Backend",
            },
            "log_analysis": {},
            "duplicate_detection": {},
            "root_cause": {},
            "remediation": {},
            "historical_bugs": [],
            "ai_diagnosis": {},
            "errors": [],
            "timings": {"total": 0.5},
        }
    )

    detect_language = Mock(return_value="Python")

    save_bug = Mock(
        side_effect=lambda bug, analysis_result, detected_language:
        SimpleNamespace(
            id=101,
            detected_language=detected_language,
        )
    )

    monkeypatch.setattr(
        bugs_api,
        "process_uploaded_bug",
        process_upload,
    )

    monkeypatch.setattr(
        bugs_api.bug_orchestrator,
        "analyze_bug",
        analyze_bug,
    )

    monkeypatch.setattr(
        bugs_api,
        "detect_language",
        detect_language,
    )

    monkeypatch.setattr(
        bugs_api,
        "save_bug_to_database",
        save_bug,
    )

    return {
        "process_upload": process_upload,
        "analyze_bug": analyze_bug,
        "detect_language": detect_language,
        "save_bug": save_bug,
    }


# ============================================================
# VALID FILE UPLOAD TESTS
# ============================================================

@pytest.mark.parametrize(
    "filename",
    [
        "error_report.txt",
        "application_logs.log",
    ],
)
def test_valid_file_upload(
    client,
    mocked_upload_dependencies,
    filename,
):

    content = (
        "Application Error\n"
        "NullPointerException occurred.\n"
        "Environment: Python 3.12\n"
        "Component: Backend"
    )

    response = client.post(
        "/bugs/upload",
        files={
            "file": (
                filename,
                content.encode("utf-8"),
                "text/plain",
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["bug_id"] == 101
    assert data["detected_language"] == "Python"

    assert data["message"] == (
        "Bug report uploaded and analyzed successfully"
    )

    assert data["timings"]["total"] == 0.5

    mocked_upload_dependencies[
        "process_upload"
    ].assert_called_once()

    mocked_upload_dependencies[
        "analyze_bug"
    ].assert_called_once()

    mocked_upload_dependencies[
        "detect_language"
    ].assert_called_once()

    bug = mocked_upload_dependencies[
        "analyze_bug"
    ].call_args.args[0]

    assert bug.title == f"Uploaded bug report: {filename}"
    assert bug.environment == "Python 3.12"
    assert bug.stack_trace == content
    assert bug.logs == content


# ============================================================
# INVALID FILE UPLOAD TESTS
# ============================================================

@pytest.mark.parametrize(
    "filename, content, expected_detail",
    [
        (
            "report.pdf",
            b"Some bug report content",
            "Only .txt and .log files are supported.",
        ),
        (
            "empty.txt",
            b"",
            "Uploaded file is empty.",
        ),
        (
            "invalid_encoding.txt",
            b"\xff\xfe\xfa",
            "File must be UTF-8 encoded text.",
        ),
        (
            "whitespace.txt",
            b"   \n\t  ",
            "File does not contain readable text.",
        ),
    ],
)
def test_invalid_file_upload(
    client,
    mocked_upload_dependencies,
    filename,
    content,
    expected_detail,
):

    response = client.post(
        "/bugs/upload",
        files={
            "file": (
                filename,
                content,
                "text/plain",
            )
        },
    )

    assert response.status_code == 400

    assert response.json()["detail"] == expected_detail

    # Invalid files must not enter the analysis pipeline.
    mocked_upload_dependencies[
        "process_upload"
    ].assert_not_called()

    mocked_upload_dependencies[
        "analyze_bug"
    ].assert_not_called()

    mocked_upload_dependencies[
        "save_bug"
    ].assert_not_called()
