
import json
import pytest

from app.agents.duplicate_detection_agent import DuplicateDetectionAgent
from app.agents.root_cause_agent import RootCauseAgent
from app.orchestration.bug_orchestrator import BugOrchestrator
from app.schemas.remediation import RemediationResult


# =========================================================
# HELPER
# =========================================================

def sample_historical_bug(distance=0.5):
    return {
        "bug_id": "12345",
        "text": (
            "Database connection timeout occurred "
            "while processing the request."
        ),
        "distance": distance,
        "metadata": {
            "resolution": "FIXED",
            "severity": "high",
            "component": "Database",
        },
    }


def valid_combined_response():
    return {
        "remediation": {
            "recommended_fix": (
                "Add proper database connection timeout handling."
            ),
            "alternative_fixes": [
                "Implement connection pooling."
            ],
            "investigation_steps": [
                "Check database connectivity.",
                "Verify timeout configuration.",
            ],
            "confidence": 0.90,
            "supporting_evidence": [
                "Historical database timeout defects."
            ],
            "reasoning": (
                "The failure indicates a database connection timeout."
            ),
        },
        "ai_diagnosis": (
            "The application is experiencing a database connection timeout."
        ),
    }


# =========================================================
# DUPLICATE DETECTION TESTS
# =========================================================

def test_duplicate_detection_identifies_duplicate():
    agent = DuplicateDetectionAgent(distance_threshold=1.05)

    result = agent.analyze([
        sample_historical_bug(distance=0.5)
    ])

    assert result.is_duplicate is True
    assert result.similar_bug_id == "12345"
    assert result.similarity > 0
    assert 0 <= result.confidence <= 1
    assert len(result.evidence) > 0


def test_duplicate_detection_rejects_distant_match():
    agent = DuplicateDetectionAgent(distance_threshold=1.05)

    result = agent.analyze([
        sample_historical_bug(distance=1.5)
    ])

    assert result.is_duplicate is False
    assert result.similar_bug_id == "12345"
    assert result.similarity > 0


def test_duplicate_detection_handles_empty_results():
    agent = DuplicateDetectionAgent()

    result = agent.analyze([])

    assert result.is_duplicate is False
    assert result.similar_bug_id is None
    assert result.similarity == 0.0
    assert result.evidence == []


# =========================================================
# ROOT CAUSE ANALYSIS TESTS
# =========================================================

def test_root_cause_identifies_connection_error():
    agent = RootCauseAgent()

    result = agent.analyze(
        bug_title="Database connection failure",
        bug_description="Application cannot connect to database.",
        log_analysis={
            "exception_type": "ConnectionError",
            "error_message": "Database connection timeout",
            "failure_point": "auth.py:42",
        },
        historical_bugs=[sample_historical_bug()],
    )

    assert "connection" in result.root_cause.lower()
    assert result.confidence == 0.85
    assert len(result.supporting_evidence) > 0

    assert any(
        "ConnectionError" in evidence
        for evidence in result.supporting_evidence
    )


def test_root_cause_identifies_null_pointer_exception():
    agent = RootCauseAgent()

    result = agent.analyze(
        bug_title="Null reference error",
        bug_description="Application crashes during execution.",
        log_analysis={
            "exception_type": "NullPointerException",
            "error_message": "Object reference is null",
            "failure_point": "UserService.java:25",
        },
        historical_bugs=[sample_historical_bug()],
    )

    assert "null" in result.root_cause.lower()
    assert result.confidence == 0.85
    assert len(result.supporting_evidence) > 0


def test_root_cause_handles_missing_historical_evidence():
    agent = RootCauseAgent()

    result = agent.analyze(
        bug_title="Unknown application error",
        bug_description="Application is failing.",
        log_analysis=None,
        historical_bugs=[],
    )

    assert "insufficient historical evidence" in (
        result.root_cause.lower()
    )
    assert result.confidence == 0.30
    assert result.supporting_evidence == []


# =========================================================
# REMEDIATION SCHEMA TESTS
# =========================================================

def test_remediation_accepts_valid_response():
    data = valid_combined_response()

    result = RemediationResult.model_validate(
        data["remediation"]
    )

    assert result.recommended_fix
    assert result.confidence == 0.90
    assert len(result.alternative_fixes) == 1
    assert len(result.investigation_steps) == 2


def test_remediation_rejects_empty_recommended_fix():
    data = valid_combined_response()["remediation"]
    data["recommended_fix"] = ""

    with pytest.raises(ValueError):
        RemediationResult.model_validate(data)


def test_remediation_rejects_invalid_confidence():
    data = valid_combined_response()["remediation"]
    data["confidence"] = 1.5

    with pytest.raises(ValueError):
        RemediationResult.model_validate(data)


# =========================================================
# COMBINED OLLAMA RESPONSE PARSER TESTS
# =========================================================

def test_parser_accepts_valid_json():
    response = json.dumps(valid_combined_response())

    result = BugOrchestrator.parse_combined_response(response)

    assert "remediation" in result
    assert "ai_diagnosis" in result


def test_parser_accepts_markdown_wrapped_json():
    response = (
        "```json\n"
        + json.dumps(valid_combined_response())
        + "\n```"
    )

    result = BugOrchestrator.parse_combined_response(response)

    assert result["remediation"]["recommended_fix"]


def test_parser_rejects_invalid_json():
    with pytest.raises(ValueError):
        BugOrchestrator.parse_combined_response(
            "This is not valid JSON"
        )


def test_parser_rejects_missing_remediation():
    response = json.dumps({
        "ai_diagnosis": "Database failure detected."
    })

    with pytest.raises(
        ValueError,
        match="Remediation object missing",
    ):
        BugOrchestrator.parse_combined_response(response)


def test_parser_rejects_empty_ai_diagnosis():
    data = valid_combined_response()
    data["ai_diagnosis"] = ""

    with pytest.raises(
        ValueError,
        match="AI diagnosis cannot be empty",
    ):
        BugOrchestrator.parse_combined_response(
            json.dumps(data)
        )
