from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_critical_bug_api():
    payload = {
        "title": "Production system crash",
        "description": "The production system is completely down and users are experiencing data loss.",
        "logs": "CRITICAL: complete outage detected",
        "environment": "Production",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    # Timing validation
    assert "timings" in data
    assert "total" in data["timings"]
    assert data["timings"]["total"] >= 0

    assert data["status"] == "success"
    assert data["triage"]["severity"] == "Critical"
    assert data["triage"]["priority"] == "P0"
    assert data["triage"]["confidence"] >= 0.8


def test_high_bug_api():
    payload = {
        "title": "Login API returning 500 error",
        "description": "Users cannot login because the authentication API is failing.",
        "logs": "Internal Server Error 500",
        "environment": "Production",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["triage"]["severity"] == "High"
    assert data["triage"]["priority"] == "P1"
    assert data["triage"]["component"] == "Authentication"


def test_medium_bug_api():
    payload = {
        "title": "API request timeout",
        "description": "The API request is slow and frequently results in a timeout.",
        "logs": "Request timeout after 30 seconds",
        "environment": "Production",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["triage"]["severity"] == "Medium"
    assert data["triage"]["priority"] == "P2"


def test_low_bug_api():
    payload = {
        "title": "Minor UI issue",
        "description": "The button alignment is slightly incorrect on the settings screen.",
        "environment": "Development",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["triage"]["severity"] == "Low"
    assert data["triage"]["priority"] == "P4"
    assert data["triage"]["component"] == "User Interface"