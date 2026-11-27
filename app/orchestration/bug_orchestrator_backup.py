from app.agents.log_analysis_agent import LogAnalysisAgent
from app.agents.triage_agent import TriageAgent
from app.ai.ollama_client import OllamaClient
from app.schemas.bugs import BugSubmission


class BugOrchestrator:
    """
    Coordinates multiple bug-analysis agents.

    Current agents:
    - Triage Agent
    - Log Analysis Agent
    - AI Diagnosis Agent (Gemma via Ollama)

    Future agents:
    - Duplicate Detection Agent
    - Root Cause Agent
    - Remediation Agent
    """

    def __init__(self):
        self.triage_agent = TriageAgent()
        self.log_analysis_agent = LogAnalysisAgent()
        self.ollama_client = OllamaClient()

    def analyze_bug(self, bug: BugSubmission) -> dict:
        """
        Run all available analysis agents.

        If one agent fails, the other agent's result is still
        returned instead of crashing the entire pipeline.
        """

        result = {
            "triage": None,
            "log_analysis": None,
            "ai_diagnosis": None,
            "errors": [],
        }

        # -----------------------------------------
        # 1. Triage Agent
        # -----------------------------------------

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

        # -----------------------------------------
        # 2. Log Analysis Agent
        # -----------------------------------------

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

        # -----------------------------------------
        # 3. Gemma AI Diagnosis
        # -----------------------------------------

        try:
            prompt = self.build_ai_diagnosis_prompt(
                bug=bug,
                triage=result["triage"],
                log_analysis=result["log_analysis"],
            )

            ai_response = self.ollama_client.generate(prompt)

            result["ai_diagnosis"] = {
                "model": self.ollama_client.model,
                "response": ai_response,
            }

        except Exception as exc:
            result["errors"].append(
                {
                    "agent": "ai_diagnosis",
                    "message": str(exc),
                }
            )

        return result

    @staticmethod
    def build_ai_diagnosis_prompt(
        bug: BugSubmission,
        triage: dict | None,
        log_analysis: dict | None,
    ) -> str:
        """
        Build a structured prompt using the bug report,
        triage result, and log analysis result.
        """

        return f"""
You are an AI software bug diagnosis assistant.

Analyze the following bug using the available information.

BUG REPORT
----------
Title:
{bug.title}

Description:
{bug.description}

Stack Trace:
{bug.stack_trace or "Not provided"}

Logs:
{bug.logs or "Not provided"}

Environment:
{bug.environment or "Not provided"}


TRIAGE ANALYSIS
---------------
{triage or "Not available"}


LOG ANALYSIS
------------
{log_analysis or "Not available"}


TASK
----
Provide a concise technical diagnosis.

Include:

1. Bug Summary
2. Likely Root Cause
3. Impact
4. Recommended Investigation Steps
5. Possible Fix

Do not invent information that is not supported by the
bug report, logs, stack trace, or analysis results.

Clearly distinguish confirmed information from possible causes.
"""