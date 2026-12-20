
import json
from unittest.mock import patch

from app.orchestration.bug_orchestrator import BugOrchestrator
from app.schemas.bugs import BugSubmission


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def create_bug():
    return BugSubmission(
        title="Database connection failure",
        description="Application cannot connect to the database.",
        logs="ERROR: Database connection timeout",
        environment="Production",
    )


def valid_ollama_response():
    return json.dumps({
        "remediation": {
            "recommended_fix": (
                "Add proper database connection timeout handling."
            ),
            "alternative_fixes": [
                "Implement database connection pooling."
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
    })


# =========================================================
# EXISTING ORCHESTRATOR TESTS
# =========================================================

def test_bug_orchestrator_runs_all_agents():
    bug = BugSubmission(
        title="Login API returning 500 error",
        description=(
            "Users cannot login because the authentication API is failing."
        ),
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
    assert result["log_analysis"]["error_message"] == (
        "Database connection timeout"
    )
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

    assert {
        "triage",
        "log_analysis",
        "root_cause",
        "duplicate_detection",
        "remediation",
        "historical_bugs",
        "ai_diagnosis",
        "errors",
    }.issubset(result.keys())

    assert result["errors"] == []

    assert result["triage"]["component"] == "Database"
    assert result["log_analysis"]["error_message"] == (
        "Database connection timeout"
    )


def test_bug_orchestrator_handles_triage_failure():
    bug = create_bug()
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


# =========================================================
# ADDITIONAL AGENT FAILURE TESTS
# =========================================================

def test_bug_orchestrator_handles_duplicate_detection_failure():
    bug = create_bug()
    orchestrator = BugOrchestrator()

    with (
        patch.object(
            orchestrator.rag_service,
            "retrieve_similar_bugs",
            return_value=[],
        ),
        patch.object(
            orchestrator.duplicate_detection_agent,
            "analyze",
            side_effect=Exception("Duplicate detection failed"),
        ),
        patch.object(
            orchestrator.ollama_client,
            "generate",
            return_value=valid_ollama_response(),
        ),
    ):
        result = orchestrator.analyze_bug(bug)

    assert result["duplicate_detection"] is None
    assert result["root_cause"] is not None
    assert result["remediation"] is not None

    assert any(
        error["agent"] == "duplicate_detection"
        and error["message"] == "Duplicate detection failed"
        for error in result["errors"]
    )


def test_bug_orchestrator_handles_root_cause_failure():
    bug = create_bug()
    orchestrator = BugOrchestrator()

    with (
        patch.object(
            orchestrator.rag_service,
            "retrieve_similar_bugs",
            return_value=[],
        ),
        patch.object(
            orchestrator.root_cause_agent,
            "analyze",
            side_effect=Exception("Root cause analysis failed"),
        ),
        patch.object(
            orchestrator.ollama_client,
            "generate",
            return_value=valid_ollama_response(),
        ),
    ):
        result = orchestrator.analyze_bug(bug)

    assert result["root_cause"] is None
    assert result["duplicate_detection"] is not None
    assert result["remediation"] is not None

    assert any(
        error["agent"] == "root_cause"
        and error["message"] == "Root cause analysis failed"
        for error in result["errors"]
    )


# =========================================================
# COMBINED OLLAMA RESPONSE FAILURE TESTS
# =========================================================

def test_bug_orchestrator_handles_invalid_ollama_response():
    bug = create_bug()
    orchestrator = BugOrchestrator()

    with (
        patch.object(
            orchestrator.rag_service,
            "retrieve_similar_bugs",
            return_value=[],
        ),
        patch.object(
            orchestrator.ollama_client,
            "generate",
            return_value="This is not valid JSON",
        ),
    ):
        result = orchestrator.analyze_bug(bug)

    assert result["remediation"] is None
    assert result["ai_diagnosis"] is None

    assert any(
        error["agent"] == "combined_remediation_ai_diagnosis"
        for error in result["errors"]
    )


def test_bug_orchestrator_handles_invalid_remediation_schema():
    bug = create_bug()
    orchestrator = BugOrchestrator()

    invalid_response = json.loads(valid_ollama_response())
    invalid_response["remediation"]["confidence"] = 1.5

    with (
        patch.object(
            orchestrator.rag_service,
            "retrieve_similar_bugs",
            return_value=[],
        ),
        patch.object(
            orchestrator.ollama_client,
            "generate",
            return_value=json.dumps(invalid_response),
        ),
    ):
        result = orchestrator.analyze_bug(bug)

    assert result["remediation"] is None
    assert result["ai_diagnosis"] is None

    assert any(
        error["agent"] == "combined_remediation_ai_diagnosis"
        for error in result["errors"]
    )


# =========================================================
# NEW END-TO-END STRUCTURED OUTPUT TEST
# =========================================================

def test_bug_orchestrator_returns_complete_structured_output():

    with patch(
        "app.orchestration.bug_orchestrator.RAGService"
    ) as rag_class:

        rag = rag_class.return_value
        rag.retrieve_similar_bugs.return_value = []
        rag.build_historical_context.return_value = (
            "No relevant historical bugs."
        )

        orchestrator = BugOrchestrator()

        with patch.object(
            orchestrator.ollama_client,
            "generate",
            return_value=valid_ollama_response(),
        ):
            result = orchestrator.analyze_bug(create_bug())

    assert result["triage"] is not None
    assert result["log_analysis"] is not None
    assert result["historical_bugs"] == []
    assert result["duplicate_detection"] is not None
    assert result["root_cause"] is not None
    assert result["remediation"] is not None
    assert result["ai_diagnosis"] is not None

    assert result["ai_diagnosis"]["response"]
    assert result["errors"] == []

    assert "timings" in result
    assert "total" in result["timings"]
    assert result["timings"]["total"] >= 0


# =========================================================
# NEW HISTORICAL RETRIEVAL FAILURE TEST
# =========================================================

def test_bug_orchestrator_handles_historical_retrieval_failure():

    with patch(
        "app.orchestration.bug_orchestrator.RAGService"
    ) as rag_class:

        rag = rag_class.return_value
        rag.retrieve_similar_bugs.side_effect = Exception(
            "RAG retrieval failed"
        )
        rag.build_historical_context.return_value = (
            "No historical context."
        )

        orchestrator = BugOrchestrator()

        with patch.object(
            orchestrator.ollama_client,
            "generate",
            return_value=valid_ollama_response(),
        ):
            result = orchestrator.analyze_bug(create_bug())

    assert result["historical_bugs"] == []
    assert result["duplicate_detection"] is not None
    assert result["root_cause"] is not None
    assert result["remediation"] is not None

    assert any(
        error["agent"] == "historical_bug_retrieval"
        for error in result["errors"]
    )


# =========================================================
# NEW EMPTY AI DIAGNOSIS VALIDATION TEST
# =========================================================

def test_bug_orchestrator_rejects_empty_ai_diagnosis():

    invalid_response = json.loads(valid_ollama_response())
    invalid_response["ai_diagnosis"] = ""

    with patch(
        "app.orchestration.bug_orchestrator.RAGService"
    ) as rag_class:

        rag = rag_class.return_value
        rag.retrieve_similar_bugs.return_value = []
        rag.build_historical_context.return_value = (
            "No relevant historical bugs."
        )

        orchestrator = BugOrchestrator()

        with patch.object(
            orchestrator.ollama_client,
            "generate",
            return_value=json.dumps(invalid_response),
        ):
            result = orchestrator.analyze_bug(create_bug())

    assert result["remediation"] is None
    assert result["ai_diagnosis"] is None

    assert any(
        error["agent"] == "combined_remediation_ai_diagnosis"
        for error in result["errors"]
    )

# =========================================================
# CONTEXT PROPAGATION BETWEEN AGENTS TEST
# =========================================================

def test_bug_orchestrator_passes_context_between_agents():
    with patch(
        "app.orchestration.bug_orchestrator.RAGService"
    ) as rag_class:
        rag = rag_class.return_value
        rag.retrieve_similar_bugs.return_value = [
            {
                "bug_id": "HIST-77",
                "title": "Historical database timeout",
            }
        ]
        rag.build_historical_context.return_value = (
            "HISTORICAL_CONTEXT_MARKER"
        )

        orchestrator = BugOrchestrator()

        with (
            patch.object(
                orchestrator.triage_agent,
                "analyze",
                return_value=type(
                    "Result",
                    (),
                    {
                        "model_dump": lambda self: {
                            "severity": "High",
                            "priority": "P1",
                            "component": "Database",
                        }
                    },
                )(),
            ),
            patch.object(
                orchestrator.log_analysis_agent,
                "analyze",
                return_value=type(
                    "Result",
                    (),
                    {
                        "model_dump": lambda self: {
                            "exception_type": "ConnectionError",
                            "error_message": "CONTEXT_LOG_MARKER",
                        }
                    },
                )(),
            ),
            patch.object(
                orchestrator.duplicate_detection_agent,
                "analyze",
                return_value=type(
                    "Result",
                    (),
                    {
                        "model_dump": lambda self: {
                            "is_duplicate": True,
                            "similar_bug_id": "HIST-77",
                        }
                    },
                )(),
            ),
            patch.object(
                orchestrator.root_cause_agent,
                "analyze",
                return_value=type(
                    "Result",
                    (),
                    {
                        "model_dump": lambda self: {
                            "hypothesis": "CONTEXT_ROOT_CAUSE_MARKER",
                            "confidence": 0.8,
                        }
                    },
                )(),
            ),
            patch.object(
                orchestrator.ollama_client,
                "generate",
                return_value=valid_ollama_response(),
            ) as ollama_generate,
        ):
            result = orchestrator.analyze_bug(create_bug())

    assert result["errors"] == []

    prompt = ollama_generate.call_args.kwargs["prompt"]

    assert '"severity": "High"' in prompt
    assert "CONTEXT_LOG_MARKER" in prompt
    assert '"is_duplicate": true' in prompt
    assert "CONTEXT_ROOT_CAUSE_MARKER" in prompt
    assert "HISTORICAL_CONTEXT_MARKER" in prompt

    assert result["timings"]["total"] >= 0

