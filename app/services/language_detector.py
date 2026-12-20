
# File: app/services/language_detector.py

import re


LANGUAGE_PATTERNS = {
    "Python": [
         r"^\s*def\s+\w+\s*\(",
         r"^\s*class\s+\w+.*:",
         r"^\s*import\s+\w+",
         r"^\s*from\s+\w+\s+import\s+",
         r"^\s*if\s+__name__\s*==",
         r"\bprint\s*\(",

         # Python traceback detection
         r"Traceback \(most recent call last\):",
         r'File .+, line \d+',
    ],

    "Java": [
        r"\bpublic\s+static\s+void\s+main\s*\(",
        r"\bSystem\.out\.println\s*\(",
        r"\bpublic\s+class\s+\w+",
        r"\bimport\s+java\.",
        r"\bnew\s+\w+\s*\(",
        r"\b[A-Za-z_$][A-Za-z0-9_$]*(?:Exception|Error)\b",
        r"\bat\s+[\w.$]+\([\w$]+\.java:\d+\)",
    ],

    "JavaScript": [
        r"\bconsole\.log\s*\(",
        r"\b(?:const|let|var)\s+\w+\s*=",
        r"\bfunction\s+\w+\s*\(",
        r"=>",
        r"\brequire\s*\(",
    ],

    "TypeScript": [
        r"\binterface\s+\w+",
        r":\s*(?:string|number|boolean)\b",
        r"\bimport\s+type\b",
        r"\bexport\s+interface\b",
    ],

    "C++": [
        r"#include\s*<iostream>",
        r"\bstd::",
        r"\bcout\s*<<",
        r"\bint\s+main\s*\(",
        r"\busing\s+namespace\s+std",
    ],

    "C": [
        r"#include\s*<stdio\.h>",
        r"\bprintf\s*\(",
        r"\bscanf\s*\(",
        r"\bint\s+main\s*\(",
    ],

    "C#": [
        r"\busing\s+System;",
        r"\bConsole\.WriteLine\s*\(",
        r"\bnamespace\s+\w+",
        r"\bpublic\s+class\s+\w+",
    ],

    "Kotlin": [
        r"\bfun\s+main\s*\(",
        r"\bfun\s+\w+\s*\(",
        r"\bval\s+\w+\s*=",
        r"\bvar\s+\w+\s*:",
    ],

    "Go": [
        r"\bpackage\s+main\b",
        r"\bfunc\s+main\s*\(",
        r"\bfmt\.Print",
        r"\bimport\s+\(",
    ],

    "Rust": [
        r"\bfn\s+main\s*\(",
        r"\blet\s+mut\s+",
        r"\bprintln!\s*\(",
        r"\buse\s+std::",
    ],

    "PHP": [
        r"<\?php",
        r"\becho\s+",
        r"\$[a-zA-Z_]\w*",
    ],

    "Ruby": [
        r"^\s*def\s+\w+",
        r"^\s*puts\s+",
        r"\bend\s*$",
    ],

    "Swift": [
        r"\bfunc\s+main\s*\(",
        r"\bprint\s*\(",
        r"\blet\s+\w+\s*:",
        r"\bimport\s+Foundation\b",
    ],

    "SQL": [
        r"\bSELECT\s+.+\s+FROM\b",
        r"\bINSERT\s+INTO\b",
        r"\bUPDATE\s+\w+\s+SET\b",
        r"\bCREATE\s+TABLE\b",
    ],
}


def detect_language(content: str) -> str:
    """Detect programming language from recognizable syntax."""

    if not content or not content.strip():
        return "Unknown"

    scores = {}

    for language, patterns in LANGUAGE_PATTERNS.items():
        score = sum(
            1
            for pattern in patterns
            if re.search(
                pattern,
                content,
                re.IGNORECASE | re.MULTILINE,
            )
        )

        if score:
            scores[language] = score

    if not scores:
        return "Unknown"

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    best_language, best_score = ranked[0]

    if best_score < 2:
        return "Unknown"

    if len(ranked) > 1 and ranked[1][1] == best_score:
        return "Unknown"

    return best_language
