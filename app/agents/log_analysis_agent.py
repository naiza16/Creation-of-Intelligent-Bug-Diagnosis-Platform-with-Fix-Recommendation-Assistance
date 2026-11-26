import re

from app.schemas.bugs import BugSubmission
from app.schemas.log_analysis import LogAnalysisResult


class LogAnalysisAgent:
    """
    Rule-based baseline log analysis agent.

    Extracts:
    - exception type
    - error message
    - failure point
    - file name
    - class name
    - method name
    - line number
    - code path
    - confidence
    - reasoning
    """

    def analyze(self, bug: BugSubmission) -> LogAnalysisResult:
        log_text = self._build_log_text(bug)

        exception_type = self._extract_exception_type(log_text)
        error_message = self._extract_error_message(log_text)

        failure_point = None
        file_name = None
        class_name = None
        method_name = None
        line_number = None

        if exception_type:
            (
                failure_point,
                file_name,
                class_name,
                method_name,
                line_number,
            ) = self._extract_failure_point(log_text)

        code_path = self._extract_code_path(log_text)

        confidence = self._calculate_confidence(
            exception_type=exception_type,
            error_message=error_message,
            file_name=file_name,
            method_name=method_name,
            line_number=line_number,
        )

        reasoning = self._build_reasoning(
            exception_type=exception_type,
            error_message=error_message,
            failure_point=failure_point,
            code_path=code_path,
        )

        return LogAnalysisResult(
            exception_type=exception_type,
            error_message=error_message,
            failure_point=failure_point,
            file_name=file_name,
            class_name=class_name,
            method_name=method_name,
            line_number=line_number,
            code_path=code_path,
            confidence=confidence,
            reasoning=reasoning,
        )

    def _build_log_text(self, bug: BugSubmission) -> str:
        """
        Combine stack trace and logs into a single analysis input.
        """

        return "\n".join(
            value
            for value in [
                bug.stack_trace,
                bug.logs,
                bug.description,
            ]
            if value
        )

    def _extract_exception_type(self, text: str) -> str | None:
        """
        Extract exception/error type.

        Examples:
        ValueError
        NullPointerException
        ConnectionError
        RuntimeError
        """

        patterns = [
            r"\b([A-Za-z_][A-Za-z0-9_]*(?:Exception|Error))\b",
            r"\b([A-Za-z_][A-Za-z0-9_]*Error)\b",
        ]

        for pattern in patterns:
            match = re.search(pattern, text)

            if match:
                return match.group(1)

        return None

    def _extract_error_message(self, text: str) -> str | None:
        """
        Extract the message appearing after the exception type.

        Example:
        ConnectionError: Database connection timeout

        Returns:
        Database connection timeout
        """

        patterns = [
            r"\b[A-Za-z_][A-Za-z0-9_]*(?:Exception|Error)\s*:\s*(.+)",
            r"(?:ERROR|Error|Exception)\s*:\s*(.+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text)

            if match:
                message = match.group(1).strip()

                # Only keep the first line if the message contains
                # additional stack-trace lines.
                return message.splitlines()[0].strip()

        return None

    def _extract_failure_point(
        self,
        text: str,
    ) -> tuple[
        str | None,
        str | None,
        str | None,
        str | None,
        int | None,
    ]:
        """
        Extract the first stack-trace frame.

        Supported examples:

        File "auth.py", line 42, in login

        at com.example.AuthService.login(AuthService.java:42)
        """

        python_pattern = (
            r'File\s+"([^"]+)",\s*line\s+(\d+),\s*in\s+([A-Za-z_][A-Za-z0-9_]*)'
        )

        match = re.search(python_pattern, text)

        if match:
            file_name = match.group(1)
            line_number = int(match.group(2))
            method_name = match.group(3)

            failure_point = f"{file_name}:{line_number}"

            return (
                failure_point,
                file_name,
                None,
                method_name,
                line_number,
            )

        java_pattern = (
            r"at\s+([A-Za-z_][A-Za-z0-9_$.]*)"
            r"\.([A-Za-z_][A-Za-z0-9_]*)"
            r"\(([^:()]+):(\d+)\)"
        )

        match = re.search(java_pattern, text)

        if match:
            full_class_name = match.group(1)
            method_name = match.group(2)
            file_name = match.group(3)
            line_number = int(match.group(4))

            class_name = full_class_name.split(".")[-1]

            failure_point = f"{file_name}:{line_number}"

            return (
                failure_point,
                file_name,
                class_name,
                method_name,
                line_number,
            )

        return None, None, None, None, None

    def _extract_code_path(self, text: str) -> str | None:
        """
        Extract method/function calls from stack traces.
        """

        methods = []

        python_pattern = (
            r'File\s+"[^"]+",\s*line\s+\d+,\s*in\s+'
            r"([A-Za-z_][A-Za-z0-9_]*)"
        )

        for match in re.finditer(python_pattern, text):
            method = match.group(1)

            if method not in methods:
                methods.append(method)

        java_pattern = (
            r"at\s+[A-Za-z_][A-Za-z0-9_$.]*"
            r"\.([A-Za-z_][A-Za-z0-9_]*)\("
        )

        for match in re.finditer(java_pattern, text):
            method = match.group(1)

            if method not in methods:
                methods.append(method)

        if not methods:
            return None

        return " -> ".join(methods)

    def _calculate_confidence(
        self,
        exception_type: str | None,
        error_message: str | None,
        file_name: str | None,
        method_name: str | None,
        line_number: int | None,
    ) -> float:
        """
        Calculate a deterministic confidence score
        based on the information successfully extracted.
        """

        score = 0.30

        if exception_type:
            score += 0.20

        if error_message:
            score += 0.15

        if file_name:
            score += 0.10

        if method_name:
            score += 0.10

        if line_number:
            score += 0.10

        return min(score, 0.95)

    def _build_reasoning(
        self,
        exception_type: str | None,
        error_message: str | None,
        failure_point: str | None,
        code_path: str | None,
    ) -> str:
        """
        Generate a human-readable explanation of the extraction.
        """

        findings = []

        if exception_type:
            findings.append(
                f"Detected exception type: {exception_type}"
            )

        if error_message:
            findings.append(
                f"Detected error message: {error_message}"
            )

        if failure_point:
            findings.append(
                f"Failure point identified at {failure_point}"
            )

        if code_path:
            findings.append(
                f"Detected execution path: {code_path}"
            )

        if not findings:
            return (
                "Insufficient structured log information was found "
                "to identify the failure details."
            )

        return " ".join(findings)