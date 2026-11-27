from app.services.historical_bug_retriever import (
    HistoricalBugRetriever,
)


class RAGService:
    """
    Handles Retrieval-Augmented Generation context
    for bug diagnosis.

    This service retrieves historically similar bugs
    from ChromaDB and prepares them as context for
    the LLM.
    """

    def __init__(self, top_k: int = 5):
        self.top_k = top_k
        self.retriever = HistoricalBugRetriever()

    def retrieve_similar_bugs(
        self,
        query: str,
    ) -> list[dict]:
        """
        Retrieve historically similar bugs from ChromaDB.
        """

        return self.retriever.search(
            query=query,
            top_k=self.top_k,
        )

    def build_historical_context(
        self,
        similar_bugs: list[dict],
    ) -> str:
        """
        Convert retrieved historical bugs into
        structured context for the LLM.
        """

        if not similar_bugs:
            return "No similar historical bugs were found."

        context_parts = []

        for index, bug in enumerate(
            similar_bugs,
            start=1,
        ):
            metadata = bug.get("metadata") or {}

            context_parts.append(
                f"""
Historical Bug {index}
---------------------
Bug ID: {bug.get("bug_id")}
Similarity Distance: {bug.get("distance")}

Title / Description:
{bug.get("text")}

Metadata:
Severity: {metadata.get("severity", "Unknown")}
Priority: {metadata.get("priority", "Unknown")}
Component: {metadata.get("component", "Unknown")}
Resolution: {metadata.get("resolution", "Unknown")}
Status: {metadata.get("status", "Unknown")}
"""
            )

        return "\n".join(context_parts)