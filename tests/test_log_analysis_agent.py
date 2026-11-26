from app.agents.log_analysis_agent import LogAnalysisAgent
from app.schemas.bugs import BugSubmission


def test_python_stack_trace():
    bug = BugSubmission(
        title="Database connection failure",
        description="Login fails when connecting to the database.",
        stack_trace="""Traceback (most recent call last):
  File "auth.py", line 42, in login
    user = database.get_user(email)
  File "database.py", line 18, in get_user
    raise ConnectionError("Database connection timeout")

ConnectionError: Database connection timeout""",
        environment="Production",
    )

    agent = LogAnalysisAgent()
    result = agent.analyze(bug)

    assert result.exception_type == "ConnectionError"
    assert result.error_message == "Database connection timeout"
    assert result.file_name == "auth.py"
    assert result.method_name == "login"
    assert result.line_number == 42
    assert result.failure_point == "auth.py:42"
    assert result.code_path == "login -> get_user"
    assert result.confidence >= 0.8


def test_java_stack_trace():
    bug = BugSubmission(
        title="Null pointer exception",
        description="Application crashes while processing user request.",
        stack_trace="""java.lang.NullPointerException: Cannot invoke method
at com.example.AuthService.login(AuthService.java:42)
at com.example.LoginController.authenticate(LoginController.java:18)
at com.example.Main.main(Main.java:10)""",
        environment="Production",
    )

    agent = LogAnalysisAgent()
    result = agent.analyze(bug)

    assert result.exception_type == "NullPointerException"
    assert result.file_name == "AuthService.java"
    assert result.class_name == "AuthService"
    assert result.method_name == "login"
    assert result.line_number == 42
    assert result.failure_point == "AuthService.java:42"
    assert result.code_path == "login -> authenticate -> main"
    assert result.confidence >= 0.8


def test_error_log_without_stack_trace():
    bug = BugSubmission(
        title="Database error",
        description="The application cannot connect to the database.",
        logs="ERROR: Database connection timeout",
        environment="Production",
    )

    agent = LogAnalysisAgent()
    result = agent.analyze(bug)

    assert result.exception_type is None
    assert result.error_message == "Database connection timeout"
    assert result.failure_point is None
    assert result.file_name is None
    assert result.method_name is None
    assert result.line_number is None


def test_missing_log_information():
    bug = BugSubmission(
        title="Something went wrong",
        description="The application is not working correctly.",
        environment="Development",
    )

    agent = LogAnalysisAgent()
    result = agent.analyze(bug)

    assert result.exception_type is None
    assert result.error_message is None
    assert result.failure_point is None
    assert result.file_name is None
    assert result.method_name is None
    assert result.line_number is None
    assert result.confidence == 0.3


def test_runtime_error():
    bug = BugSubmission(
        title="Runtime failure",
        description="Application encountered a runtime failure.",
        logs="RuntimeError: Invalid configuration value",
        environment="Production",
    )

    agent = LogAnalysisAgent()
    result = agent.analyze(bug)

    assert result.exception_type == "RuntimeError"
    assert result.error_message == "Invalid configuration value"
    assert result.confidence >= 0.6