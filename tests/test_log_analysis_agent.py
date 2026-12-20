from app.agents.log_analysis_agent import LogAnalysisAgent
from app.schemas.bugs import BugSubmission


def make_bug(**kwargs):
    defaults = dict(title="Test bug", description="Application failed.", environment="Production")
    defaults.update(kwargs)
    return BugSubmission(**defaults)


def test_python_stack_trace():
    bug = make_bug(stack_trace='''Traceback (most recent call last):
  File "auth.py", line 42, in login
  File "database.py", line 18, in get_user
ConnectionError: Database connection timeout''')
    result = LogAnalysisAgent().analyze(bug)
    assert result.exception_type == "ConnectionError"
    assert result.error_message == "Database connection timeout"
    assert result.file_name == "auth.py"
    assert result.method_name == "login"
    assert result.line_number == 42
    assert result.failure_point == "auth.py:42"
    assert result.code_path == "login -> get_user"
    assert result.confidence >= 0.8


def test_java_stack_trace():
    bug = make_bug(stack_trace='''java.lang.NullPointerException: Cannot invoke method
at com.example.AuthService.login(AuthService.java:42)
at com.example.LoginController.authenticate(LoginController.java:18)
at com.example.Main.main(Main.java:10)''')
    result = LogAnalysisAgent().analyze(bug)
    assert result.exception_type == "NullPointerException"
    assert result.file_name == "AuthService.java"
    assert result.class_name == "AuthService"
    assert result.method_name == "login"
    assert result.line_number == 42
    assert result.failure_point == "AuthService.java:42"
    assert result.code_path == "login -> authenticate -> main"


def test_error_log_without_stack_trace():
    result = LogAnalysisAgent().analyze(
        make_bug(logs="ERROR: Database connection timeout")
    )
    assert result.exception_type is None
    assert result.error_message == "Database connection timeout"
    assert result.failure_point is None
    assert result.file_name is None


def test_missing_log_information():
    result = LogAnalysisAgent().analyze(
        make_bug(description="The application is not working correctly.")
    )
    assert result.exception_type is None
    assert result.error_message is None
    assert result.failure_point is None
    assert result.confidence == 0.3


def test_runtime_error():
    result = LogAnalysisAgent().analyze(
        make_bug(logs="RuntimeError: Invalid configuration value")
    )
    assert result.exception_type == "RuntimeError"
    assert result.error_message == "Invalid configuration value"
    assert result.confidence >= 0.6


def test_node_named_stack_trace():
    bug = make_bug(stack_trace=r'''TypeError: Cannot read properties of undefined
    at login (C:\app\auth.js:42:10)
    at processRequest (C:\app\server.js:18:5)''')
    result = LogAnalysisAgent().analyze(bug)
    assert result.exception_type == "TypeError"
    assert result.error_message == "Cannot read properties of undefined"
    assert result.file_name == r"C:\app\auth.js"
    assert result.method_name == "login"
    assert result.line_number == 42
    assert result.code_path == "login -> processRequest"


def test_node_anonymous_stack_trace():
    bug = make_bug(stack_trace=r'''ReferenceError: user is not defined
    at C:\app\handlers\user.js:27:13''')
    result = LogAnalysisAgent().analyze(bug)
    assert result.exception_type == "ReferenceError"
    assert result.file_name == r"C:\app\handlers\user.js"
    assert result.line_number == 27


def test_cpp_symbolized_stack_trace():
    bug = make_bug(stack_trace='''#0 0x00007fff in AuthService::login() at /src/auth.cpp:42
#1 0x00008000 in Server::handle() at /src/server.cpp:18
std::runtime_error: authentication failed''')
    result = LogAnalysisAgent().analyze(bug)
    assert result.exception_type == "runtime_error"
    assert result.file_name == "/src/auth.cpp"
    assert result.method_name == "login"
    assert result.line_number == 42
    assert result.code_path == "login -> handle"


def test_non_english_description_does_not_break_log_extraction():
    bug = make_bug(
        title="डेटाबेस कनेक्शन समस्या",
        description="उपयोगकर्ता लॉगिन नहीं कर पा रहे हैं।",
        stack_trace='''ConnectionError: Database connection timeout
  File "auth.py", line 42, in login''',
    )
    result = LogAnalysisAgent().analyze(bug)
    assert result.exception_type == "ConnectionError"
    assert result.error_message == "Database connection timeout"
    assert result.file_name == "auth.py"
    assert result.line_number == 42


def test_unknown_non_english_logs_report_insufficient_evidence():
    bug = make_bug(
        title="त्रुटि",
        description="एप्लिकेशन काम नहीं कर रहा है।",
        logs="कृपया बाद में पुनः प्रयास करें।",
    )
    result = LogAnalysisAgent().analyze(bug)
    assert result.exception_type is None
    assert result.error_message is None
    assert result.failure_point is None
    assert result.confidence == 0.3
    assert "Insufficient structured log information" in result.reasoning
