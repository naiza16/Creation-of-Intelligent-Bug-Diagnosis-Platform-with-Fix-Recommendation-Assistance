from app.schemas.duplicate_detection import DuplicateDetectionResult


class DuplicateDetectionAgent:
    """
    Detects whether a newly submitted bug is likely
    to be a duplicate of an existing historical bug.
    """

    def __init__(self, distance_threshold: float = 1.05):
        self.distance_threshold = distance_threshold

    def analyze(
        self,
        similar_bugs: list[dict],
    ) -> DuplicateDetectionResult:
        """
        Analyze retrieved historical bugs and determine
        whether the current bug is likely to be a duplicate.
        """

        if not similar_bugs:
            return DuplicateDetectionResult(
                is_duplicate=False,
                similar_bug_id=None,
                similarity=0.0,
                confidence=0.95,
                reasoning="No similar historical bugs were found.",
                evidence=[],
            )

        # Smaller ChromaDB distance = more similar result.
        best_match = min(
            similar_bugs,
            key=lambda bug: bug.get(
                "distance",
                float("inf"),
            ),
        )

        distance = best_match.get(
            "distance",
            float("inf"),
        )

        bug_id = best_match.get("bug_id")
        metadata = best_match.get("metadata") or {}

        resolution = metadata.get("resolution")
        severity = metadata.get("severity")
        component = metadata.get("component")

        # Convert distance into a simple normalized score.
        # This is a ranking score, not a calibrated cosine similarity.
        similarity = 1 / (1 + distance)

        is_duplicate = distance <= self.distance_threshold

        evidence = [
            f"Best historical bug distance: {distance:.4f}",
            f"Configured duplicate threshold: {self.distance_threshold:.4f}",
        ]

        if resolution:
            evidence.append(
                f"Historical bug resolution: {resolution}"
            )

        if severity:
            evidence.append(
                f"Historical bug severity: {severity}"
            )

        if component:
            evidence.append(
                f"Historical bug component: {component}"
            )

        if is_duplicate:

            confidence = min(
                0.95,
                max(
                    0.50,
                    1 - (
                        distance / self.distance_threshold
                    ) * 0.45,
                ),
            )

            reasoning = (
                f"The current bug is likely a duplicate of "
                f"historical bug {bug_id}. "
                f"The retrieved historical bug has a semantic "
                f"distance of {distance:.4f}, which is within "
                f"the configured duplicate detection threshold."
            )

        else:

            confidence = 0.80

            reasoning = (
                f"The current bug does not appear to be a strong "
                f"duplicate of historical bug {bug_id}. "
                f"The best retrieved match has a semantic distance "
                f"of {distance:.4f}, which is above the duplicate "
                f"detection threshold of "
                f"{self.distance_threshold:.4f}."
            )

        return DuplicateDetectionResult(
            is_duplicate=is_duplicate,
            similar_bug_id=str(bug_id) if bug_id else None,
            similarity=round(similarity, 4),
            confidence=round(confidence, 4),
            reasoning=reasoning,
            evidence=evidence,
        )