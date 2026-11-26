from app.schemas.bugs import BugSubmission
from app.schemas.triage import TriageResult


class TriageAgent:
    """
    Rule-based baseline triage agent.

    The agent analyzes the available bug information and produces:
    - severity
    - priority
    - component
    - confidence
    - reasoning
    """

    def analyze(self, bug: BugSubmission) -> TriageResult:
        text = " ".join(
            [
                bug.title,
                bug.description,
                bug.stack_trace or "",
                bug.logs or "",
            ]
        ).lower()

        severity = "Low"
        priority = "P4"
        confidence = 0.70

        # ---------------------------------------------------------
        # Critical severity
        # ---------------------------------------------------------
        critical_keywords = [
            "data loss",
            "security breach",
            "system crash",
            "system crashed",
            "production down",
            "production system is down",
            "complete outage",
            "system unavailable",
            "application unavailable",
            "application is unavailable",
            "system is unavailable",
            "system is down",
            "application is down",
            "application has crashed",
            "production system has crashed",
        ]

        if any(keyword in text for keyword in critical_keywords):
            severity = "Critical"
            priority = "P0"
            confidence = 0.90

        # ---------------------------------------------------------
        # High severity
        # ---------------------------------------------------------
        elif any(
            keyword in text
            for keyword in [
                "500",
                "internal server error",
                "crash",
                "unusable",
                "cannot login",
                "cannot log in",
                "login failed",
                "unable to login",
                "unable to log in",
                "unable to sign in",
                "authentication failed",
                "authentication service failed",
                "password reset failed",
            ]
        ):
            severity = "High"
            priority = "P1"
            confidence = 0.85

        # ---------------------------------------------------------
        # Medium severity
        # ---------------------------------------------------------
        elif any(
            keyword in text
            for keyword in [
                "timeout",
                "slow",
                "performance",
                "intermittent",
                "degraded",
            ]
        ):
            severity = "Medium"
            priority = "P2"
            confidence = 0.80

        component = self._detect_component(text)

        reasoning = (
            f"The bug was classified as {severity} severity and "
            f"{priority} priority based on the detected keywords and "
            f"available bug context. The affected component was "
            f"identified as {component}."
        )

        return TriageResult(
            severity=severity,
            priority=priority,
            component=component,
            confidence=confidence,
            reasoning=reasoning,
        )

    def _detect_component(self, text: str) -> str:
        if any(
            keyword in text
            for keyword in [
                "login",
                "authentication",
                "password",
                "signin",
                "sign in",
            ]
        ):
            return "Authentication"

        if any(
            keyword in text
            for keyword in [
                "database",
                "sql",
                "postgresql",
                "mysql",
            ]
        ):
            return "Database"

        if any(
            keyword in text
            for keyword in [
                "api",
                "endpoint",
                "http",
                "request",
            ]
        ):
            return "API"

        if any(
            keyword in text
            for keyword in [
                "ui",
                "button",
                "screen",
                "frontend",
            ]
        ):
            return "User Interface"

        return "Unknown"