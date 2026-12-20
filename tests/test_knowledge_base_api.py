from fastapi.testclient import TestClient

from app.main import app
import app.api.bugs as bugs_api


client = TestClient(app)


def test_knowledge_base_semantic_search(monkeypatch):
    expected_results = [
        {
            "bug_id": "528558",
            "text": "Title: Many UI elements too small",
            "distance": 0.645,
            "metadata": {
                "component": "Theme",
                "severity": "normal",
                "status": "NEW",
            },
        }
    ]

    monkeypatch.setattr(
        bugs_api.bug_orchestrator.rag_service,
        "retrieve_similar_bugs",
        lambda query: expected_results,
    )

    response = client.get(
        "/bugs/knowledge-base/search",
        params={"q": "Minor UI issue"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["query"] == "Minor UI issue"
    assert data["count"] == 1
    assert data["results"] == expected_results


def test_knowledge_base_search_rejects_short_query():
    response = client.get(
        "/bugs/knowledge-base/search",
        params={"q": "ab"},
    )

    assert response.status_code == 422


def test_knowledge_base_search_handles_retrieval_failure(monkeypatch):
    def raise_error(query):
        raise RuntimeError("ChromaDB unavailable")

    monkeypatch.setattr(
        bugs_api.bug_orchestrator.rag_service,
        "retrieve_similar_bugs",
        raise_error,
    )

    response = client.get(
        "/bugs/knowledge-base/search",
        params={"q": "application crash"},
    )

    assert response.status_code == 503
    assert "Knowledge base search failed" in response.json()["detail"]


def test_knowledge_base_stats(monkeypatch):
    class FakeQuery:
        def all(self):
            return []

    class FakeDB:
        def query(self, model):
            return FakeQuery()

        def close(self):
            pass

    class FakeCollection:
        def count(self):
            return 394879

    monkeypatch.setattr(
        bugs_api,
        "SessionLocal",
        lambda: FakeDB(),
    )

    monkeypatch.setattr(
        bugs_api,
        "get_chroma_collection",
        lambda: FakeCollection(),
    )

    response = client.get("/bugs/knowledge-base/stats")

    assert response.status_code == 200

    data = response.json()

    assert "historical_dataset_count" in data
    assert data["chroma_collection_count"] == 394879
    assert data["team_added_count"] == 0
    assert data["pending_sync_count"] == 0
    assert data["duplicate_review_count"] == 0
