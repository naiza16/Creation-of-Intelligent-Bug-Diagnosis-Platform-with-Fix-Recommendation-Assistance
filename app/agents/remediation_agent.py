
import json
import re

from app.ai.ollama_client import OllamaClient
from app.schemas.remediation import RemediationResult


class RemediationAgent:
    """
    Generates evidence-based technical fix recommendations
    using root cause analysis, log details, and historical
    bug resolutions through Ollama.
    """

    def __init__(self):
        self.ollama_client = OllamaClient()

    def analyze(
        self,
        bug_title: str,
        bug_description: str,
        log_analysis: dict | None,
        root_cause: dict | None,
        historical_bugs: list[dict],
    ) -> RemediationResult:

        historical_context = self.build_historical_context(
            historical_bugs
        )

        prompt = self.build_remediation_prompt(
            bug_title=bug_title,
            bug_description=bug_description,
            log_analysis=log_analysis,
            root_cause=root_cause,
            historical_context=historical_context,
        )

        response = self.ollama_client.generate(
            prompt=prompt,
            timeout=180,
        )

        result_data = self.parse_response(response)

        return RemediationResult.model_validate(result_data)

    @staticmethod
    def build_historical_context(
        historical_bugs: list[dict],
    ) -> str:

        if not historical_bugs:
            return "No relevant historical bugs were retrieved."

        context_parts = []

        for index, bug in enumerate(
            historical_bugs,
            start=1,
        ):
            metadata = bug.get("metadata") or {}

            resolution = metadata.get("resolution")

            context_parts.append(
                f"""
Historical Bug {index}
---------------------
Bug ID: {bug.get('bug_id', 'Unknown')}
Description: {bug.get('text', 'Not available')}
Component: {metadata.get('component', 'Unknown')}
Severity: {metadata.get('severity', 'Unknown')}
Resolution: {resolution or 'Not available'}
Distance: {bug.get('distance', 'Unknown')}
"""
            )

        return "\n".join(context_parts)

    @staticmethod
    def build_remediation_prompt(
        bug_title: str,
        bug_description: str,
        log_analysis: dict | None,
        root_cause: dict | None,
        historical_context: str,
    ) -> str:

        return f"""
You are an experienced software debugging and remediation assistant.

Your task is to recommend a technically appropriate fix
for the reported software bug.

CURRENT BUG
-----------
Title:
{bug_title}

Description:
{bug_description}

LOG ANALYSIS
------------
{json.dumps(log_analysis or {}, indent=2)}

ROOT CAUSE ANALYSIS
-------------------
{json.dumps(root_cause or {}, indent=2)}

HISTORICAL BUGS AND RESOLUTIONS
-------------------------------
{historical_context}

TASK
----
Generate a practical remediation recommendation.

Return ONLY a valid JSON object with exactly these fields:

{{
    "recommended_fix": "Specific technical fix for the current bug",
    "alternative_fixes": [
        "Alternative technical approach"
    ],
    "investigation_steps": [
        "Step to investigate or verify the issue"
    ],
    "confidence": 0.0,
    "supporting_evidence": [
        "Evidence supporting the recommendation"
    ],
    "reasoning": "Explanation of why this fix is appropriate"
}}

IMPORTANT RULES
---------------
1. Use the current bug report and logs as primary evidence.
2. Use the root cause analysis as a hypothesis, not confirmed fact.
3. Use historical resolutions only when relevant to the current bug.
4. Do not blindly copy a historical resolution.
5. Recommend specific and actionable technical fixes.
6. If evidence is insufficient, clearly mention that investigation
   is required before applying a fix.
7. Do not invent file names, code, APIs, or configurations.
8. Confidence must be a number between 0.0 and 1.0.
9. Supporting evidence must be based on available information.
10. Return valid JSON only. Do not include Markdown or code fences.
"""

    @staticmethod
    def parse_response(response: str) -> dict:
        """
        Extract JSON from the Ollama response and validate
        that a JSON object was returned.
        """

        cleaned = response.strip()

        # Remove Markdown code fences if the model adds them.
        cleaned = re.sub(
            r"^```(?:json)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE,
        )

        cleaned = re.sub(
            r"\s*```$",
            "",
            cleaned,
        )

        try:
            return json.loads(cleaned)

        except json.JSONDecodeError:
            # Attempt to extract the first JSON object.
            start = cleaned.find("{")

            if start == -1:
                raise ValueError(
                    "Ollama did not return a valid JSON object."
                )

            try:
                result, _ = json.JSONDecoder().raw_decode(
                    cleaned[start:]
                )

                if not isinstance(result, dict):
                    raise ValueError(
                        "Remediation response must be a JSON object."
                    )

                return result

            except json.JSONDecodeError as exc:
                raise ValueError(
                    "Unable to parse remediation JSON response."
                ) from exc
