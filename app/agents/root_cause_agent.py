
from app.schemas.root_cause import RootCauseResult


class RootCauseAgent:
    """
    Determines the probable root cause of a bug
    using current log analysis and retrieved historical
    defect evidence.
    """

    def analyze(
        self,
        bug_title: str,
        bug_description: str,
        log_analysis: dict | None,
        historical_bugs: list[dict],
    ) -> RootCauseResult:

        if not historical_bugs:
            return RootCauseResult(
                root_cause=(
                    "Insufficient historical evidence to "
                    "determine a probable root cause."
                ),
                confidence=0.30,
                supporting_evidence=[],
                reasoning=(
                    "No relevant historical defects were retrieved, "
                    "so the root cause cannot be confidently inferred."
                ),
            )

        best_bug = min(
            historical_bugs,
            key=lambda bug: bug.get(
                "distance",
                float("inf"),
            ),
        )

        metadata = best_bug.get("metadata") or {}

        historical_text = best_bug.get(
            "text",
            "No historical bug description available.",
        )

        resolution = metadata.get("resolution", "Unknown")
        historical_root_cause = metadata.get("root_cause")
        verified_fix = metadata.get("fix")
        component = metadata.get("component", "Unknown")

        exception_type = None
        error_message = None
        failure_point = None

        if log_analysis:
            exception_type = log_analysis.get("exception_type")
            error_message = log_analysis.get("error_message")
            failure_point = log_analysis.get("failure_point")

        evidence = [
            f"Most similar historical bug: {best_bug.get('bug_id')}",
            f"Historical bug distance: {best_bug.get('distance', 'Unknown')}",
            f"Historical component: {component}",
            f"Historical resolution: {resolution}",
            f"Historical bug evidence: {historical_text[:500]}",
        ]

        if historical_root_cause:
            evidence.append(
                f"Confirmed historical root cause: "
                f"{historical_root_cause}"
            )

        if verified_fix:
            evidence.append(
                f"Verified historical fix: {verified_fix}"
            )

        if exception_type:
            evidence.append(
                f"Detected exception: {exception_type}"
            )

        if error_message:
            evidence.append(
                f"Detected error message: {error_message}"
            )

        if failure_point:
            evidence.append(
                f"Detected failure point: {failure_point}"
            )

        # Current log evidence takes priority.
        if exception_type == "NullPointerException":
            root_cause = (
                "A null object reference is being accessed during "
                "execution, indicating that the expected object "
                "was not initialized or was unavailable at the "
                "failure point."
            )
            confidence = 0.85
            reasoning = (
                "The current log analysis identified a "
                "NullPointerException. Historical defect evidence "
                "is used as supporting context only."
            )

        elif exception_type == "ConnectionError":
            root_cause = (
                "The application is unable to establish or maintain "
                "a connection to the required backend service, "
                "which is consistent with a database or network "
                "connectivity failure."
            )
            confidence = 0.85
            reasoning = (
                "The current log analysis identified a ConnectionError. "
                "Historical defect evidence is used as supporting "
                "context only."
            )

        elif error_message:
            root_cause = (
                f"The probable root cause is related to the failure "
                f"indicated by the current error message: {error_message}"
            )
            confidence = 0.65
            reasoning = (
                "The hypothesis is primarily based on current "
                "error evidence and supported by historical defects."
            )

        elif historical_root_cause:
            root_cause = (
                "The current bug may be related to the same underlying "
                "cause identified in the most similar resolved "
                f"historical defect: {historical_root_cause} "
                "This remains a hypothesis until independently verified."
            )
            confidence = 0.70
            reasoning = (
                "No current exception or error message was available. "
                "The hypothesis uses the confirmed root cause of the "
                "most similar historical defect as supporting evidence, "
                "not as proof of the current bug's cause."
            )

        else:
            root_cause = (
                "The probable root cause is related to the failure "
                "represented by the most similar historical defect."
            )
            confidence = 0.50
            reasoning = (
                "The available evidence is insufficient for a precise "
                "root-cause determination."
            )

        return RootCauseResult(
            root_cause=root_cause,
            confidence=confidence,
            supporting_evidence=evidence,
            reasoning=reasoning,
        )
