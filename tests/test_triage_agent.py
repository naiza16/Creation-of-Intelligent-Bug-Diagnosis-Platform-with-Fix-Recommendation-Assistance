from app.agents.triage_agent import TriageAgent
from app.schemas.bugs import BugSubmission


def test_critical_bug():
    bug = BugSubmission(
        title="Production system crash",
        description="The production system is completely down and users are facing data loss.",
        logs="CRITICAL: complete outage detected",
        environment="Production",
    )

    agent = TriageAgent()
    result = agent.analyze(bug)

    assert result.severity == "Critical"
    assert result.priority == "P0"
    assert result.confidence >= 0.8


def test_high_severity_login_bug():
    bug = BugSubmission(
        title="Login API returning 500 error",
        description="Users cannot login because the authentication API is failing.",
        logs="Internal Server Error 500",
        environment="Production",
    )

    agent = TriageAgent()
    result = agent.analyze(bug)

    assert result.severity == "High"
    assert result.priority == "P1"
    assert result.component == "Authentication"


def test_medium_severity_timeout_bug():
    bug = BugSubmission(
        title="API request timeout",
        description="The API request is slow and frequently results in a timeout.",
        logs="Request timeout after 30 seconds",
        environment="Production",
    )

    agent = TriageAgent()
    result = agent.analyze(bug)

    assert result.severity == "Medium"
    assert result.priority == "P2"


def test_low_severity_bug():
    bug = BugSubmission(
        title="Minor UI issue",
        description="The button alignment is slightly incorrect on the settings screen.",
        environment="Development",
    )

    agent = TriageAgent()
    result = agent.analyze(bug)

    assert result.severity == "Low"
    assert result.priority == "P4"
    assert result.component == "User Interface"