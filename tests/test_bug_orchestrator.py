from unittest.mock import patch

from app.orchestration.bug_orchestrator import BugOrchestrator
from app.schemas.bugs import BugSubmission


def test_bug_orchestrator_runs_all_agents():
    bug = BugSubmission(
        title="Login API returning 500 error",
        description="Users cannot login because the authentication API is failing.",
        stack_trace="""Traceback (most recent call last):
  File "auth.py", line 42, in login
    raise ConnectionError("Database connection timeout")

ConnectionError: Database connection timeout""",
        logs="ERROR: Database connection timeout",
        environment="Production",
    )

    orchestrator = BugOrchestrator()

    result = orchestrator.analyze_bug(bug)

    assert "triage" in result
    assert "log_analysis" in result

    assert result["triage"]["severity"] == "High"
    assert result["triage"]["priority"] == "P1"

    assert result["log_analysis"]["exception_type"] == "ConnectionError"
    assert result["log_analysis"]["error_message"] == "Database connection timeout"
    assert result["log_analysis"]["file_name"] == "auth.py"
    assert result["log_analysis"]["method_name"] == "login"
    assert result["log_analysis"]["line_number"] == 42


def test_bug_orchestrator_handles_missing_logs():
    bug = BugSubmission(
        title="Minor UI issue",
        description="The button alignment is slightly incorrect.",
        environment="Development",
    )

    orchestrator = BugOrchestrator()

    result = orchestrator.analyze_bug(bug)

    assert "triage" in result
    assert "log_analysis" in result

    assert result["triage"]["severity"] == "Low"
    assert result["triage"]["priority"] == "P4"

    assert result["log_analysis"]["exception_type"] is None
    assert result["log_analysis"]["error_message"] is None
    assert result["log_analysis"]["failure_point"] is None


def test_bug_orchestrator_returns_combined_context():
    bug = BugSubmission(
        title="Database timeout",
        description="Database requests are timing out.",
        logs="ERROR: Database connection timeout",
        environment="Production",
    )

    orchestrator = BugOrchestrator()

    result = orchestrator.analyze_bug(bug)

    assert set(result.keys()) == {
        "triage",
        "log_analysis",
        "errors",
    }

    assert result["errors"] == []

    assert result["triage"]["component"] == "Database"
    assert result["log_analysis"]["error_message"] == (
        "Database connection timeout"
    )


def test_bug_orchestrator_handles_triage_failure():
    bug = BugSubmission(
        title="Database timeout",
        description="Database requests are timing out.",
        logs="ERROR: Database connection timeout",
        environment="Production",
    )

    orchestrator = BugOrchestrator()

    with patch.object(
        orchestrator.triage_agent,
        "analyze",
        side_effect=Exception("Triage agent failed"),
    ):
        result = orchestrator.analyze_bug(bug)

    assert result["triage"] is None

    assert result["log_analysis"] is not None
    assert result["log_analysis"]["error_message"] == (
        "Database connection timeout"
    )

    assert len(result["errors"]) == 1
    assert result["errors"][0]["agent"] == "triage"
    assert result["errors"][0]["message"] == "Triage agent failed"


def test_bug_orchestrator_handles_log_analysis_failure():
    bug = BugSubmission(
        title="Login API error",
        description="Users cannot login because the API is failing.",
        logs="ERROR: Internal server error",
        environment="Production",
    )

    orchestrator = BugOrchestrator()

    with patch.object(
        orchestrator.log_analysis_agent,
        "analyze",
        side_effect=Exception("Log analysis agent failed"),
    ):
        result = orchestrator.analyze_bug(bug)

    assert result["triage"] is not None
    assert result["triage"]["severity"] == "High"

    assert result["log_analysis"] is None

    assert len(result["errors"]) == 1
    assert result["errors"][0]["agent"] == "log_analysis"
    assert result["errors"][0]["message"] == (
        "Log analysis agent failed"
    )