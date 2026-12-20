
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_log_analysis_api_with_python_stack_trace():
    payload = {
        "title": "Database connection failure",
        "description": "Login fails when connecting to the database.",
        "stack_trace": """Traceback (most recent call last):
  File "auth.py", line 42, in login
    user = database.get_user(email)
  File "database.py", line 18, in get_user
    raise ConnectionError("Database connection timeout")

ConnectionError: Database connection timeout""",
        "environment": "Production",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    # Validate processing timings
    assert "timings" in data
    assert "total" in data["timings"]
    assert data["timings"]["total"] >= 0

    assert data["status"] == "success"

    log_analysis = data["log_analysis"]

    assert log_analysis["exception_type"] == "ConnectionError"
    assert log_analysis["error_message"] == "Database connection timeout"
    assert log_analysis["file_name"] == "auth.py"
    assert log_analysis["method_name"] == "login"
    assert log_analysis["line_number"] == 42
    assert log_analysis["failure_point"] == "auth.py:42"
    assert log_analysis["code_path"] == "login -> get_user"


def test_log_analysis_api_with_java_stack_trace():
    payload = {
        "title": "Null pointer exception",
        "description": "Application crashes while processing the request.",
        "stack_trace": """java.lang.NullPointerException: Cannot invoke method
at com.example.AuthService.login(AuthService.java:42)
at com.example.LoginController.authenticate(LoginController.java:18)
at com.example.Main.main(Main.java:10)""",
        "environment": "Production",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    # Validate processing timings
    assert "timings" in data
    assert "total" in data["timings"]
    assert data["timings"]["total"] >= 0

    log_analysis = data["log_analysis"]

    assert log_analysis["exception_type"] == "NullPointerException"
    assert log_analysis["file_name"] == "AuthService.java"
    assert log_analysis["class_name"] == "AuthService"
    assert log_analysis["method_name"] == "login"
    assert log_analysis["line_number"] == 42
    assert log_analysis["failure_point"] == "AuthService.java:42"


def test_log_analysis_api_without_stack_trace():
    payload = {
        "title": "Database error",
        "description": "The application cannot connect to the database.",
        "logs": "ERROR: Database connection timeout",
        "environment": "Production",
    }

    response = client.post("/bugs/", json=payload)

    assert response.status_code == 200

    data = response.json()

    # Validate processing timings
    assert "timings" in data
    assert "total" in data["timings"]
    assert data["timings"]["total"] >= 0

    log_analysis = data["log_analysis"]

    assert log_analysis["exception_type"] is None
    assert log_analysis["error_message"] == "Database connection timeout"
    assert log_analysis["failure_point"] is None
    assert log_analysis["file_name"] is None
    assert log_analysis["method_name"] is None
    assert log_analysis["line_number"] is None
