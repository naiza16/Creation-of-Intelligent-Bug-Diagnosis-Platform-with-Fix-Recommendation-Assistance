from io import BytesIO

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_submit_bug():
    payload = {
        "title": "Login API returning 500 error",
        "description": "The login API returns an internal server error.",
        "stack_trace": "Internal Server Error",
        "logs": "ERROR: Database connection timeout",
        "environment": "Windows 11, Python 3.12",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["bug"]["title"] == "Login API returning 500 error"


def test_upload_log_file():
    file_content = b"ERROR: Database connection timeout"

    response = client.post(
        "/bugs/upload",
        files={
            "file": (
                "test.log",
                BytesIO(file_content),
                "text/plain",
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["bug"]["filename"] == "test.log"
    assert "Database connection timeout" in data["bug"]["content"]


def test_reject_unsupported_file():
    file_content = b"some image content"

    response = client.post(
        "/bugs/upload",
        files={
            "file": (
                "test.exe",
                BytesIO(file_content),
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 400