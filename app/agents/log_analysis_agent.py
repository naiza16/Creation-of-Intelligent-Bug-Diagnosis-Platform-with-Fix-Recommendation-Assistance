
import re

from app.schemas.bugs import BugSubmission
from app.schemas.log_analysis import LogAnalysisResult


class LogAnalysisAgent:
    """
    Rule-based log analysis agent.

    Supports:
    - Python stack traces
    - Java stack traces
    - Node.js stack traces
    - C/C++ symbolized stack traces
    """

    def analyze(self, bug: BugSubmission) -> LogAnalysisResult:
        log_text = self._build_log_text(bug)

        exception_type = self._extract_exception_type(log_text)
        error_message = self._extract_error_message(log_text)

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
        cpp_match = re.search(
            r"\bstd::(runtime_error|logic_error|invalid_argument|"
            r"out_of_range|overflow_error|underflow_error|"
            r"domain_error|bad_alloc)\b",
            text,
        )

        if cpp_match:
            return cpp_match.group(1)

        pattern = (
            r"\b([A-Za-z_][A-Za-z0-9_]*(?:Exception|Error))\b"
        )

        match = re.search(pattern, text)

        if match:
            return match.group(1)

        return None

    def _extract_error_message(self, text: str) -> str | None:
        patterns = [
            r"\b(?:std::)?[A-Za-z_][A-Za-z0-9_]*(?:Exception|Error)\s*:\s*([^\r\n]+)",
            r"(?:ERROR|Error|Exception)\s*:\s*([^\r\n]+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text)

            if match:
                return match.group(1).strip()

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

        # Python stack trace
        python_pattern = (
            r'File\s+"([^"]+)",\s*line\s+(\d+),\s*in\s+'
            r"([A-Za-z_][A-Za-z0-9_]*)"
        )

        match = re.search(python_pattern, text)

        if match:
            file_name = match.group(1)
            line_number = int(match.group(2))
            method_name = match.group(3)

            return (
                f"{file_name}:{line_number}",
                file_name,
                None,
                method_name,
                line_number,
            )

        # Java stack trace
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

            return (
                f"{file_name}:{line_number}",
                file_name,
                class_name,
                method_name,
                line_number,
            )

        # Node.js named and anonymous stack frames
        node_pattern = (
            r"^\s*at\s+(?:(.*?)\s+\()?(.+?\.[cm]?[jt]sx?):"
            r"(\d+):(\d+)\)?\s*$"
        )

        for match in re.finditer(node_pattern, text, re.MULTILINE):
            method_name = match.group(1)
            file_name = match.group(2)
            line_number = int(match.group(3))

            if method_name:
                method_name = method_name.strip()

            return (
                f"{file_name}:{line_number}",
                file_name,
                None,
                method_name,
                line_number,
            )

        # C/C++ symbolized stack trace
        cpp_pattern = (
            r"#\d+\s+.*?\bin\s+([A-Za-z_~][A-Za-z0-9_:~]*)"
            r"\s*\([^)]*\)\s+at\s+(.+?\.(?:cpp|cc|cxx|c)):(\d+)"
        )

        match = re.search(cpp_pattern, text)

        if match:
            full_method = match.group(1)
            file_name = match.group(2)
            line_number = int(match.group(3))

            parts = full_method.split("::")
            method_name = parts[-1]
            class_name = parts[-2] if len(parts) > 1 else None

            return (
                f"{file_name}:{line_number}",
                file_name,
                class_name,
                method_name,
                line_number,
            )

        return None, None, None, None, None

    def _extract_code_path(self, text: str) -> str | None:
        methods = []

        # Python stack trace
        python_pattern = (
            r'File\s+"[^"]+",\s*line\s+\d+,\s*in\s+'
            r"([A-Za-z_][A-Za-z0-9_]*)"
        )

        for match in re.finditer(python_pattern, text):
            method = match.group(1)

            if method not in methods:
                methods.append(method)

        # Java stack trace
        java_pattern = (
            r"at\s+[A-Za-z_][A-Za-z0-9_$.]*"
            r"\.([A-Za-z_][A-Za-z0-9_]*)\("
        )

        for match in re.finditer(java_pattern, text):
            method = match.group(1)

            if method not in methods:
                methods.append(method)

        # Node.js stack trace
        node_pattern = (
            r"^\s*at\s+(?:(.*?)\s+\()?(.+?\.[cm]?[jt]sx?):"
            r"\d+:\d+\)?\s*$"
        )

        for match in re.finditer(node_pattern, text, re.MULTILINE):
            method = match.group(1)

            if method:
                method = method.strip()

                if method not in methods:
                    methods.append(method)

        # C/C++ stack trace: extract only method name
        cpp_pattern = (
            r"#\d+\s+.*?\bin\s+"
            r"(?:[A-Za-z_~][A-Za-z0-9_~]*::)*"
            r"([A-Za-z_~][A-Za-z0-9_~]*)\s*\("
        )

        for match in re.finditer(cpp_pattern, text):
            method = match.group(1)

            if method not in methods:
                methods.append(method)

        return " -> ".join(methods) if methods else None

    def _calculate_confidence(
        self,
        exception_type: str | None,
        error_message: str | None,
        file_name: str | None,
        method_name: str | None,
        line_number: int | None,
    ) -> float:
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
