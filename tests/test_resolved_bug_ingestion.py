
from types import SimpleNamespace

import pytest

from app.services import resolved_bug_ingestion as ingestion


class FakeEmbedding:
    def tolist(self):
        return [0.1, 0.2, 0.3]


class FakeModel:
    def encode(self, text):
        return FakeEmbedding()


class FakeCollection:
    def __init__(
        self,
        results=None,
        query_error=None,
        upsert_error=None,
        records=10,
    ):
        self.results = results or {
            "ids": [[]],
            "distances": [[]],
            "metadatas": [[]],
        }
        self.query_error = query_error
        self.upsert_error = upsert_error
        self.records = records
        self.upsert_called = False

    def count(self):
        return self.records

    def query(self, **kwargs):
        if self.query_error:
            raise self.query_error
        return self.results

    def upsert(self, **kwargs):
        if self.upsert_error:
            raise self.upsert_error

        self.upsert_called = True
        self.records += len(kwargs.get("ids", []))


@pytest.fixture
def bug():
    return SimpleNamespace(
        id=999,
        title="Login button alignment issue",
        description="The login button is incorrectly aligned on the settings page.",
        component="User Interface",
        severity="Low",
        priority="P3",
    )


def setup_ingestion(monkeypatch, collection):
    monkeypatch.setattr(
        ingestion,
        "get_embedding_model",
        lambda: FakeModel(),
    )
    monkeypatch.setattr(
        ingestion,
        "get_chroma_collection",
        lambda: collection,
    )


def test_duplicate_is_flagged_without_inserting(
    monkeypatch, bug
):
    collection = FakeCollection(
        results={
            "ids": [["submitted-123"]],
            "distances": [[0.25]],
            "metadatas": [[
                {"database_bug_id": 123}
            ]],
        }
    )

    setup_ingestion(monkeypatch, collection)

    result = ingestion.ingest_resolved_bug(
        bug=bug,
        resolution="Fixed",
        root_cause="Incorrect layout constraint",
        fix="Updated alignment constraint",
        confirmed_resolved=True,
    )

    assert result["duplicate_detected"] is True
    assert collection.upsert_called is False


def test_new_bug_is_inserted_when_no_duplicate(
    monkeypatch, bug
):
    collection = FakeCollection(
        results={
            "ids": [[]],
            "distances": [[]],
            "metadatas": [[]],
        }
    )

    setup_ingestion(monkeypatch, collection)

    result = ingestion.ingest_resolved_bug(
        bug=bug,
        resolution="Fixed",
        root_cause="Incorrect layout constraint",
        fix="Updated alignment constraint",
        confirmed_resolved=True,
    )

    assert result["duplicate_detected"] is False
    assert result["bug_id"] == "submitted-999"
    assert collection.upsert_called is True
    


def test_same_bug_id_is_not_flagged_as_duplicate(
    monkeypatch, bug
):
    collection = FakeCollection(
        results={
            "ids": [["submitted-999"]],
            "distances": [[0.1]],
            "metadatas": [[
                {"database_bug_id": 999}
            ]],
        }
    )

    setup_ingestion(monkeypatch, collection)

    result = ingestion.ingest_resolved_bug(
        bug=bug,
        resolution="Fixed",
        root_cause="Incorrect layout constraint",
        fix="Updated alignment constraint",
        confirmed_resolved=True,
    )

    assert result["duplicate_detected"] is False
    assert collection.upsert_called is True


def test_chroma_query_failure_is_raised(
    monkeypatch, bug
):
    collection = FakeCollection(
        query_error=RuntimeError("Chroma query failed")
    )

    setup_ingestion(monkeypatch, collection)

    with pytest.raises(
        RuntimeError,
        match="Chroma query failed",
    ):
        ingestion.ingest_resolved_bug(
            bug=bug,
            resolution="Fixed",
            root_cause="Incorrect layout constraint",
            fix="Updated alignment constraint",
            confirmed_resolved=True,
        )


def test_upsert_failure_is_raised(
    monkeypatch, bug
):
    collection = FakeCollection(
        upsert_error=RuntimeError("Chroma upsert failed")
    )

    setup_ingestion(monkeypatch, collection)

    with pytest.raises(
        RuntimeError,
        match="Chroma upsert failed",
    ):
        ingestion.ingest_resolved_bug(
            bug=bug,
            resolution="Fixed",
            root_cause="Incorrect layout constraint",
            fix="Updated alignment constraint",
            confirmed_resolved=True,
        )


def test_unconfirmed_bug_is_rejected(bug):
    with pytest.raises(
        ValueError,
        match="Human confirmation is required",
    ):
        ingestion.ingest_resolved_bug(
            bug=bug,
            resolution="Fixed",
            root_cause="Incorrect layout constraint",
            fix="Updated alignment constraint",
            confirmed_resolved=False,
        )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("resolution", ""),
        ("root_cause", ""),
        ("fix", ""),
    ],
)
def test_empty_resolution_details_are_rejected(
    bug, field, value
):
    kwargs = {
        "resolution": "Fixed",
        "root_cause": "Incorrect layout constraint",
        "fix": "Updated alignment constraint",
    }

    kwargs[field] = value

    with pytest.raises(ValueError):
        ingestion.ingest_resolved_bug(
            bug=bug,
            confirmed_resolved=True,
            **kwargs,
        )


@pytest.mark.parametrize(
    ("field", "expected_message"),
    [
        ("title", "Bug title cannot be empty"),
        ("description", "Bug description cannot be empty"),
    ],
)
def test_empty_bug_details_are_rejected(
    bug, field, expected_message
):
    setattr(bug, field, "")

    with pytest.raises(
        ValueError,
        match=expected_message,
    ):
        ingestion.ingest_resolved_bug(
            bug=bug,
            resolution="Fixed",
            root_cause="Incorrect layout constraint",
            fix="Updated alignment constraint",
            confirmed_resolved=True,
        )

def test_empty_component_is_rejected(bug):
    bug.component = ""

    with pytest.raises(
        ValueError,
        match="Bug component cannot be empty",
    ):
        ingestion.ingest_resolved_bug(
            bug=bug,
            resolution="Fixed",
            root_cause="Incorrect layout constraint",
            fix="Updated alignment constraint",
            confirmed_resolved=True,
        )
