from app.agents.log_analysis_agent import LogAnalysisAgent
from app.agents.triage_agent import TriageAgent
from app.agents.duplicate_detection_agent import DuplicateDetectionAgent

from app.ai.ollama_client import OllamaClient
from app.schemas.bugs import BugSubmission

from app.services.rag_service import RAGService


class BugOrchestrator:
    """
    Coordinates multiple bug-analysis agents and
    retrieval-augmented AI diagnosis.

    Current agents:
    - Triage Agent
    - Log Analysis Agent
    - Historical Bug Retrieval
    - Duplicate Detection Agent
    - AI Diagnosis Agent (Gemma via Ollama)

    Future agents:
    - Root Cause Agent
    - Remediation Agent
    """

    def __init__(self):
        self.triage_agent = TriageAgent()
        self.log_analysis_agent = LogAnalysisAgent()
        self.duplicate_detection_agent = DuplicateDetectionAgent()

        self.rag_service = RAGService(top_k=5)

        self.ollama_client = OllamaClient()

    def analyze_bug(self, bug: BugSubmission) -> dict:
        """
        Run all available analysis components.

        If one component fails, the other components'
        results are still returned.
        """

        result = {
            "triage": None,
            "log_analysis": None,
            "historical_bugs": [],
            "duplicate_detection": None,
            "ai_diagnosis": None,
            "errors": [],
        }

        # =====================================================
        # 1. TRIAGE AGENT
        # =====================================================

        try:
            triage_result = self.triage_agent.analyze(bug)

            result["triage"] = (
                triage_result.model_dump()
            )

        except Exception as exc:

            result["errors"].append(
                {
                    "agent": "triage",
                    "message": str(exc),
                }
            )

        # =====================================================
        # 2. LOG ANALYSIS AGENT
        # =====================================================

        try:
            log_analysis_result = (
                self.log_analysis_agent.analyze(bug)
            )

            result["log_analysis"] = (
                log_analysis_result.model_dump()
            )

        except Exception as exc:

            result["errors"].append(
                {
                    "agent": "log_analysis",
                    "message": str(exc),
                }
            )

        # =====================================================
        # 3. HISTORICAL BUG RETRIEVAL
        # =====================================================

        try:

            retrieval_query = self.build_retrieval_query(
                bug=bug,
                log_analysis=result["log_analysis"],
            )

            similar_bugs = (
                self.rag_service.retrieve_similar_bugs(
                    query=retrieval_query,
                )
            )

            result["historical_bugs"] = (
                similar_bugs
            )

        except Exception as exc:

            result["errors"].append(
                {
                    "agent": "historical_bug_retrieval",
                    "message": str(exc),
                }
            )

        # =====================================================
        # 4. DUPLICATE DETECTION AGENT
        # =====================================================

        try:

            duplicate_result = (
                self.duplicate_detection_agent.analyze(
                    similar_bugs=result["historical_bugs"],
                )
            )

            result["duplicate_detection"] = (
                duplicate_result.model_dump()
            )

        except Exception as exc:

            result["errors"].append(
                {
                    "agent": "duplicate_detection",
                    "message": str(exc),
                }
            )

        # =====================================================
        # 5. GEMMA AI DIAGNOSIS
        # =====================================================

        try:

            historical_context = (
                self.rag_service.build_historical_context(
                    similar_bugs=result["historical_bugs"],
                )
            )

            prompt = self.build_ai_diagnosis_prompt(
                bug=bug,
                triage=result["triage"],
                log_analysis=result["log_analysis"],
                duplicate_detection=result[
                    "duplicate_detection"
                ],
                historical_context=historical_context,
            )

            ai_response = (
                self.ollama_client.generate(
                    prompt
                )
            )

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

    # =========================================================
    # BUILD RETRIEVAL QUERY
    # =========================================================

    @staticmethod
    def build_retrieval_query(
        bug: BugSubmission,
        log_analysis: dict | None,
    ) -> str:
        """
        Build a semantic search query for historical
        bug retrieval.
        """

        query_parts = [
            bug.title,
            bug.description,
        ]

        if bug.stack_trace:
            query_parts.append(
                bug.stack_trace
            )

        if bug.logs:
            query_parts.append(
                bug.logs
            )

        if log_analysis:

            exception_type = (
                log_analysis.get(
                    "exception_type"
                )
            )

            error_message = (
                log_analysis.get(
                    "error_message"
                )
            )

            failure_point = (
                log_analysis.get(
                    "failure_point"
                )
            )

            if exception_type:

                query_parts.append(
                    f"Exception: {exception_type}"
                )

            if error_message:

                query_parts.append(
                    f"Error: {error_message}"
                )

            if failure_point:

                query_parts.append(
                    f"Failure point: {failure_point}"
                )

        return "\n".join(
            query_parts
        )

    # =========================================================
    # BUILD AI DIAGNOSIS PROMPT
    # =========================================================

    @staticmethod
    def build_ai_diagnosis_prompt(
        bug: BugSubmission,
        triage: dict | None,
        log_analysis: dict | None,
        duplicate_detection: dict | None,
        historical_context: str,
    ) -> str:
        """
        Build a structured RAG prompt using the current
        bug, agent analysis, duplicate detection, and
        historical bug context.
        """

        return f"""
You are an AI software bug diagnosis assistant.

Analyze the current bug using the available bug information,
automated analysis, duplicate detection, and historical
bug examples.

CURRENT BUG REPORT
------------------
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


DUPLICATE DETECTION
-------------------
{duplicate_detection or "Not available"}


SIMILAR HISTORICAL BUGS
-----------------------
{historical_context}


TASK
----
Provide a concise technical diagnosis.

Include:

1. Bug Summary
2. Likely Root Cause
3. Impact
4. Duplicate Assessment
5. Recommended Investigation Steps
6. Possible Fix
7. Relevant Historical Evidence

IMPORTANT RULES
---------------
- Use the current bug information as the primary evidence.
- Use historical bugs as supporting evidence only.
- Treat duplicate detection as supporting evidence,
  not absolute proof.
- Do not assume that a historical bug has the same root cause
  as the current bug.
- Do not invent information that is not supported by the
  available evidence.
- Clearly distinguish confirmed information from possible causes.
- If the historical bugs are not sufficiently relevant,
  explicitly state that they provide limited evidence.
- If duplicate detection confidence is low, clearly mention
  that the duplicate assessment is uncertain.
"""