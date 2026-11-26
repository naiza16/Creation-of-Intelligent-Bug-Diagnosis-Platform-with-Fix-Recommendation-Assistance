from app.agents.log_analysis_agent import LogAnalysisAgent
from app.agents.triage_agent import TriageAgent
from app.schemas.bugs import BugSubmission


class BugOrchestrator:
    """
    Coordinates multiple bug-analysis agents.

    Current agents:
    - Triage Agent
    - Log Analysis Agent

    Future agents:
    - Duplicate Detection Agent
    - Root Cause Agent
    - Remediation Agent
    """

    def __init__(self):
        self.triage_agent = TriageAgent()
        self.log_analysis_agent = LogAnalysisAgent()

    def analyze_bug(self, bug: BugSubmission) -> dict:
        """
        Run all available analysis agents.

        If one agent fails, the other agent's result is still
        returned instead of crashing the entire pipeline.
        """

        result = {
            "triage": None,
            "log_analysis": None,
            "errors": [],
        }

        try:
            triage_result = self.triage_agent.analyze(bug)

            result["triage"] = triage_result.model_dump()

        except Exception as exc:
            result["errors"].append(
                {
                    "agent": "triage",
                    "message": str(exc),
                }
            )

        try:
            log_analysis_result = self.log_analysis_agent.analyze(bug)

            result["log_analysis"] = log_analysis_result.model_dump()

        except Exception as exc:
            result["errors"].append(
                {
                    "agent": "log_analysis",
                    "message": str(exc),
                }
            )

        return result