import json
import re
import time
from typing import Any

from app.agents.log_analysis_agent import LogAnalysisAgent
from app.agents.triage_agent import TriageAgent
from app.agents.duplicate_detection_agent import DuplicateDetectionAgent
from app.agents.root_cause_agent import RootCauseAgent
from app.ai.ollama_client import OllamaClient
from app.schemas.bugs import BugSubmission
from app.services.rag_service import RAGService


class BugOrchestrator:
    """Run the end-to-end bug diagnosis workflow with isolated stages.

    Flow:
        submission -> triage -> log analysis -> RAG retrieval ->
        duplicate detection -> root-cause analysis -> remediation/diagnosis.

    The orchestrator does not ingest or modify the vector database. RAG
    retrieval is read-only; historical corpus ingestion remains a separate
    pipeline. Every stage records its duration and can fail independently.
    """

    def __init__(self, top_k: int = 5):
        self.triage_agent = TriageAgent()
        self.log_analysis_agent = LogAnalysisAgent()
        self.duplicate_detection_agent = DuplicateDetectionAgent()
        self.root_cause_agent = RootCauseAgent()
        self.rag_service = RAGService(top_k=top_k)
        self.ollama_client = OllamaClient()
        self.top_k = top_k

    def analyze_bug(self, bug: BugSubmission) -> dict:
        analysis_start = time.perf_counter()
        timings: dict[str, float] = {}
        errors: list[dict[str, str]] = []
        warnings: list[str] = []
        detected_language = self.detect_natural_language(
            f"{getattr(bug, 'title', '')}\n{getattr(bug, 'description', '')}"
        )

        result: dict[str, Any] = {
            "triage": None,
            "log_analysis": None,
            "historical_bugs": [],
            "duplicate_detection": None,
            "root_cause": None,
            "remediation": None,
            "ai_diagnosis": None,
            "errors": errors,
            "quality_warnings": warnings,
            "analysis_metadata": {
                "natural_language": detected_language,
                "retrieval_top_k": self.top_k,
                "llm_generation_calls": 1,
                "retrieved_bug_count": 0,
                "retrieval_query_characters": 0,
                "workflow": [
                    "triage", "log_analysis", "historical_retrieval",
                    "duplicate_detection", "root_cause",
                    "remediation_and_ai_diagnosis",
                ],
            },
        }

        # 1. Triage: severity, priority and component classification.
        started = time.perf_counter()
        try:
            triage_result = self.triage_agent.analyze(bug)
            result["triage"] = self._dump_model(triage_result)
        except Exception as exc:
            self._record_error(errors, "triage", exc)
        finally:
            timings["triage"] = self._elapsed(started)

        # 2. Log analysis: exception, message, source location and method.
        started = time.perf_counter()
        try:
            log_result = self.log_analysis_agent.analyze(bug)
            result["log_analysis"] = self._dump_model(log_result)
        except Exception as exc:
            self._record_error(errors, "log_analysis", exc)
        finally:
            timings["log_analysis"] = self._elapsed(started)

        # 3. Historical retrieval. Retrieval failure must not stop diagnosis.
        retrieval_query = self.build_retrieval_query(
            bug=bug, log_analysis=result["log_analysis"]
        )
        result["analysis_metadata"]["retrieval_query_characters"] = len(
            retrieval_query
        )
        started = time.perf_counter()
        try:
            retrieved = self.rag_service.retrieve_similar_bugs(
                query=retrieval_query
            )
            result["historical_bugs"] = retrieved or []
            result["analysis_metadata"]["retrieved_bug_count"] = len(
                result["historical_bugs"]
            )
        except Exception as exc:
            self._record_error(errors, "historical_bug_retrieval", exc)
        finally:
            timings["historical_retrieval"] = self._elapsed(started)

        # 4. Duplicate detection receives the retrieved historical candidates.
        started = time.perf_counter()
        try:
            duplicate_result = self.duplicate_detection_agent.analyze(
                similar_bugs=result["historical_bugs"]
            )
            result["duplicate_detection"] = self._dump_model(
                duplicate_result
            )
        except Exception as exc:
            self._record_error(errors, "duplicate_detection", exc)
        finally:
            timings["duplicate_detection"] = self._elapsed(started)

        # 5. Root-cause analysis receives current evidence and historical bugs.
        started = time.perf_counter()
        try:
            root_result = self.root_cause_agent.analyze(
                bug_title=bug.title,
                bug_description=bug.description,
                log_analysis=result["log_analysis"],
                historical_bugs=result["historical_bugs"],
            )
            result["root_cause"] = self._dump_model(root_result)
        except Exception as exc:
            self._record_error(errors, "root_cause", exc)
        finally:
            timings["root_cause"] = self._elapsed(started)

        # 6a. Build historical context separately so a context-formatting
        # failure does not prevent the LLM from using the current bug evidence.
        started = time.perf_counter()
        historical_context = "No historical context available."
        try:
            historical_context = self.rag_service.build_historical_context(
                similar_bugs=result["historical_bugs"]
            ) or "No relevant historical bugs found."
        except Exception as exc:
            self._record_error(errors, "historical_context", exc)
        timings["historical_context"] = self._elapsed(started)

        # 6b. Combined structured remediation and human-readable diagnosis.
        started = time.perf_counter()
        try:
            prompt = self.build_combined_diagnosis_prompt(
                bug=bug,
                triage=result["triage"],
                log_analysis=result["log_analysis"],
                duplicate_detection=result["duplicate_detection"],
                root_cause=result["root_cause"],
                historical_context=historical_context,
            )
            raw_response = self.ollama_client.generate(
                prompt=prompt, timeout=300
            )
            combined = self.parse_combined_response(raw_response)

            # Enforce the remediation schema before returning any AI output.
            remediation_data = self._sanitize_remediation(
                combined["remediation"], warnings
            )
            remediation_data = self._normalize_remediation(remediation_data)

            # Keep schema validation strict. In particular, do not silently
            # clamp invalid confidence values such as 1.5 into the valid range.
            try:
                result["remediation"] = self._validate_remediation_payload(
                    remediation_data
                )
            except (TypeError, ValueError) as validation_exc:
                result["remediation"] = None
                warnings.append(
                    "Remediation output failed schema validation: "
                    f"{str(validation_exc)}"
                )

            diagnosis = self._sanitize_sensitive_logging(
                self._as_safe_text(combined.get("ai_diagnosis"))
            )
            diagnosis = self._enforce_triage_classification(
                diagnosis, result["triage"], detected_language
            )
            result["ai_diagnosis"] = {
                "model": getattr(self.ollama_client, "model", "unknown"),
                "response": diagnosis,
            }
        except Exception as exc:
            # Keep agent-stage errors distinct from LLM formatting/response
            # problems. The latter are exposed as quality warnings.
            warnings.append(
                "Combined diagnosis generation/processing failed: "
                f"{type(exc).__name__}: {str(exc)}"
            )
        finally:
            timings["combined_remediation_ai_diagnosis"] = self._elapsed(
                started
            )

        # 7. Total time includes all orchestration stages and optional repair.
        timings["total"] = self._elapsed(analysis_start)
        result["timings"] = timings

        print("\n========== BUG ANALYSIS TIMINGS ==========")
        for stage, duration in timings.items():
            print(f"{stage}: {duration} seconds")
        print("==========================================\n")
        return result

    @staticmethod
    def _dump_model(value: Any) -> dict:
        """Support Pydantic v2 and simple dict-returning test doubles."""
        if isinstance(value, dict):
            return value
        if hasattr(value, "model_dump"):
            return value.model_dump()
        if hasattr(value, "dict"):
            return value.dict()
        raise TypeError(
            f"Agent returned unsupported result type: {type(value).__name__}"
        )

    @staticmethod
    def _elapsed(started: float) -> float:
        return round(time.perf_counter() - started, 2)

    @staticmethod
    def _record_error(
        errors: list[dict[str, str]], agent: str, exc: Exception
    ) -> None:
        errors.append({"agent": agent, "message": str(exc)})

    # ------------------------------------------------------------------
    # Natural-language detection (separate from programming-language
    # detection performed by app.services.language_detector).
    # ------------------------------------------------------------------
    @staticmethod
    def detect_natural_language(text: str) -> str:
        if not text or not text.strip():
            return "English"

        script_languages = [
            ("Devanagari", "Hindi"),
            ("Bengali", "Bengali"),
            ("Tamil", "Tamil"),
            ("Telugu", "Telugu"),
            ("Gujarati", "Gujarati"),
            ("Gurmukhi", "Punjabi"),
            ("Kannada", "Kannada"),
            ("Malayalam", "Malayalam"),
            ("Arabic", "Arabic"),
            ("Cyrillic", "Russian"),
            ("CJK", "Chinese"),
            ("Hiragana", "Japanese"),
            ("Katakana", "Japanese"),
            ("Hangul", "Korean"),
            ("Thai", "Thai"),
        ]
        ranges = {
            "Devanagari": (0x0900, 0x097F),
            "Bengali": (0x0980, 0x09FF),
            "Tamil": (0x0B80, 0x0BFF),
            "Telugu": (0x0C00, 0x0C7F),
            "Gujarati": (0x0A80, 0x0AFF),
            "Gurmukhi": (0x0A00, 0x0A7F),
            "Kannada": (0x0C80, 0x0CFF),
            "Malayalam": (0x0D00, 0x0D7F),
            "Arabic": (0x0600, 0x06FF),
            "Cyrillic": (0x0400, 0x04FF),
            "CJK": (0x4E00, 0x9FFF),
            "Hiragana": (0x3040, 0x309F),
            "Katakana": (0x30A0, 0x30FF),
            "Hangul": (0xAC00, 0xD7AF),
            "Thai": (0x0E00, 0x0E7F),
        }
        counts = {
            script: sum(1 for char in text if low <= ord(char) <= high)
            for script, (low, high) in ranges.items()
        }
        best_script = max(counts, key=counts.get)
        if counts[best_script] >= 2:
            return dict(script_languages)[best_script]

        # Lightweight Latin-script heuristics. This is intentionally
        # conservative; language-specific deployments can plug in a
        # dedicated language-identification package without changing flow.
        lowered = f" {text.lower()} "
        vocab = {
            "Spanish": (" el ", " la ", " los ", " las ", " que ", " error ", " usuario "),
            "French": (" le ", " la ", " les ", " des ", " une ", " erreur ", " utilisateur "),
            "German": (" der ", " die ", " das ", " und ", " ist ", " fehler ", " benutzer "),
            "Portuguese": (" o ", " os ", " uma ", " que ", " erro ", " usuário ", " utilizador "),
            "Italian": (" il ", " lo ", " gli ", " che ", " errore ", " utente "),
        }
        scores = {
            language: sum(lowered.count(token) for token in tokens)
            for language, tokens in vocab.items()
        }
        if scores and max(scores.values()) >= 2:
            return max(scores, key=scores.get)
        return "English"

    @staticmethod
    def _needs_script_language_repair(
        expected_language: str, generated_text: str
    ) -> bool:
        script_ranges = {
            "Hindi": (0x0900, 0x097F),
            "Bengali": (0x0980, 0x09FF),
            "Tamil": (0x0B80, 0x0BFF),
            "Telugu": (0x0C00, 0x0C7F),
            "Gujarati": (0x0A80, 0x0AFF),
            "Punjabi": (0x0A00, 0x0A7F),
            "Kannada": (0x0C80, 0x0CFF),
            "Malayalam": (0x0D00, 0x0D7F),
            "Arabic": (0x0600, 0x06FF),
            "Russian": (0x0400, 0x04FF),
            "Chinese": (0x4E00, 0x9FFF),
            "Japanese": (0x3040, 0x30FF),
            "Korean": (0xAC00, 0xD7AF),
            "Thai": (0x0E00, 0x0E7F),
        }
        if expected_language not in script_ranges:
            return False
        low, high = script_ranges[expected_language]
        count = sum(1 for char in generated_text if low <= ord(char) <= high)
        letters = sum(1 for char in generated_text if char.isalpha())
        return count < 2 or (letters > 30 and count / letters < 0.12)

    # ------------------------------------------------------------------
    # Retrieval query: include all available current-bug evidence and
    # structured log findings. The vector store is only queried, not changed.
    # ------------------------------------------------------------------
    @staticmethod
    def build_retrieval_query(
        bug: BugSubmission,
        log_analysis: dict | None,
    ) -> str:
        query_parts = [
            getattr(bug, "title", "") or "",
            getattr(bug, "description", "") or "",
        ]
        for field in ("stack_trace", "logs", "environment"):
            value = getattr(bug, field, None)
            if value:
                query_parts.append(str(value))
        if log_analysis:
            for key, label in (
                ("exception_type", "Exception"),
                ("error_message", "Error"),
                ("failure_point", "Failure point"),
                ("method_name", "Method"),
            ):
                value = log_analysis.get(key)
                if value:
                    query_parts.append(f"{label}: {value}")
        return "\n".join(part for part in query_parts if part)

    # ------------------------------------------------------------------
    # Single combined LLM prompt. The language is inferred dynamically;
    # there is no hard-coded Hindi/English test-specific instruction.
    # ------------------------------------------------------------------
    @staticmethod
    def build_combined_diagnosis_prompt(
        bug: BugSubmission,
        triage: dict | None,
        log_analysis: dict | None,
        duplicate_detection: dict | None,
        root_cause: dict | None,
        historical_context: str,
    ) -> str:
        report_text = (
            f"{getattr(bug, 'title', '')}\n"
            f"{getattr(bug, 'description', '')}"
        )
        language = BugOrchestrator.detect_natural_language(report_text)
        return f"""
You are an expert software debugging, diagnosis and remediation assistant.
Produce evidence-based findings for the CURRENT bug report.

MANDATORY RESPONSE LANGUAGE: {language}
Write every explanatory sentence in {language}. This includes ai_diagnosis,
recommended_fix, alternative_fixes, investigation_steps, supporting_evidence,
and reasoning. Preserve source-code identifiers, file paths, exception names,
API names, stack traces, log messages, and quoted technical errors verbatim.
Do not confuse the programming language with the report's natural language.

CURRENT BUG (PRIMARY EVIDENCE)
Title: {getattr(bug, 'title', '')}
Description: {getattr(bug, 'description', '')}
Stack trace: {getattr(bug, 'stack_trace', None) or 'Not provided'}
Logs: {getattr(bug, 'logs', None) or 'Not provided'}
Environment: {getattr(bug, 'environment', None) or 'Not provided'}

TRIAGE RESULT:
{json.dumps(triage or {{}}, ensure_ascii=False)}

LOG ANALYSIS RESULT:
{json.dumps(log_analysis or {{}}, ensure_ascii=False)}

DUPLICATE DETECTION RESULT:
{json.dumps(duplicate_detection or {{}}, ensure_ascii=False)}

ROOT CAUSE RESULT:
{json.dumps(root_cause or {{}}, ensure_ascii=False)}

HISTORICAL BUG CONTEXT (SUPPORTING EVIDENCE ONLY):
{historical_context}

EVIDENCE AND REASONING RULES
1. Current report, stack trace and logs are the primary evidence.
2. Historical records are supporting context, never proof.
3. A vector distance/similarity score alone does not prove a duplicate.
4. State duplicate status only in line with the duplicate detector's
   classification; qualify uncertain matches as possible similarities.
5. Treat root cause as a hypothesis unless current evidence proves it.
6. Never invent source files, functions, configurations, code or events.
7. Preserve exact occurrence frequency and reproducibility from the report.
8. Do not invent severity or priority. Use the triage result exactly when
   present. If absent, state that evidence is insufficient to determine it.
9. Do not infer current severity/priority from a historical bug.
10. Do not copy a historical fix as confirmed for the current issue.
11. If evidence is missing or agents failed, explicitly state the limitation.
12. Do not claim a test, fix, deployment or verification occurred unless
    the supplied evidence says it did.

SECURITY RULES - ABSOLUTE
1. NEVER recommend logging, printing, storing or exposing raw passwords,
   OTPs, access tokens, refresh tokens, API keys, session cookies or secrets.
2. NEVER ask to capture the raw token value or include credentials in logs.
3. For authentication debugging, recommend only safe metadata such as
   token-present boolean, format-valid boolean, expiry status, signature
   verification result, sanitized error code and correlation/request ID.
4. Recommend redaction before logs are stored or shared.
5. Never recommend disabling authentication, authorization, signature
   verification or other security checks as a permanent workaround.
6. If an upstream suggestion requests secret logging, reject it and replace
   it with safe, redacted diagnostic logging.

REMEDIATION QUALITY
1. Give a practical, technically relevant fix tied to observed evidence.
2. Separate confirmed facts, hypotheses and steps that still need checking.
3. Do not prescribe a code change to an implementation that was not shown.
4. Alternatives must be relevant and must not weaken security.
5. Confidence is a number from 0.0 to 1.0 and reflects evidence quality,
   not model certainty or vector similarity alone.
6. If there is insufficient evidence, recommend the next diagnostic step
   rather than pretending to know the exact fix.

OUTPUT CONTRACT
Return one valid JSON object with exactly these top-level keys:
{{
  "remediation": {{
    "recommended_fix": "string",
    "alternative_fixes": ["string"],
    "investigation_steps": ["string"],
    "confidence": 0.0,
    "supporting_evidence": ["string"],
    "reasoning": "string"
  }},
  "ai_diagnosis": "string"
}}

The ai_diagnosis must cover: Bug Summary; Severity and Priority; Log
Analysis; Likely Root Cause; Duplicate Assessment; Recommended Fix;
Alternative Fixes; Investigation Steps; Relevant Historical Evidence.

Return JSON only. No Markdown fences and no text outside the JSON object.
"""

    # ------------------------------------------------------------------
    # Deterministic security post-processing. This protects the output even
    # when the small local model ignores prompt instructions.
    # ------------------------------------------------------------------
    @staticmethod
    def _sanitize_sensitive_logging(text: str) -> str:
        if not isinstance(text, str) or not text.strip():
            return text
        unsafe_sentence = re.compile(
            r"(?is)(?:log|logging|print|capture|record|store|dump|expose|"
            r"include|write|display|output).{0,100}(?:raw\s+)?(?:access\s+|"
            r"refresh\s+)?(?:auth(?:entication)?\s+)?(?:token|password|"
            r"otp|api\s*key|secret|session\s*cookie)|"
            r"(?:raw\s+)?(?:access\s+|refresh\s+)?(?:auth(?:entication)?\s+)?"
            r"(?:token|password|otp|api\s*key|secret|session\s*cookie)"
            r".{0,100}(?:log|logging|print|capture|record|store|dump|expose)",
        )
        parts = re.split(r"(?<=[.!?à¥¤])\s+|\n+", text)
        safe_parts = [
            part.strip() for part in parts
            if part.strip() and not unsafe_sentence.search(part)
        ]
        cleaned = " ".join(safe_parts)
        if len(cleaned) < max(20, int(len(text.strip()) * 0.25)):
            cleaned = ""
        if not cleaned:
            cleaned = (
                "Use secure diagnostic logging with redacted values only. "
                "Record token presence, validation outcome, expiry status, "
                "sanitized error codes and a correlation ID; never record "
                "the token or credential value."
            )
        elif re.search(r"(?i)\b(logging|log|logs)\b", cleaned) and not re.search(
            r"(?i)redact|saniti[sz]|without.*(?:token|secret|credential)",
            cleaned,
        ):
            cleaned += (
                " Ensure all credentials and token values are redacted; "
                "log safe metadata only."
            )
        return cleaned

    @staticmethod
    def _as_safe_text(value: Any) -> str:
        """Convert arbitrary model output to text without unsafe hash checks."""
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        if isinstance(value, (dict, list, tuple)):
            return json.dumps(value, ensure_ascii=False, default=str)
        return str(value)

    @classmethod
    def _normalize_remediation(cls, remediation: dict) -> dict:
        """Coerce LLM output into the stable remediation schema."""
        if not isinstance(remediation, dict):
            remediation = {}

        def text_field(name: str, default: str) -> str:
            return cls._as_safe_text(remediation.get(name)) or default

        def list_field(name: str) -> list[str]:
            value = remediation.get(name, [])
            if value is None:
                return []
            if not isinstance(value, list):
                value = [value]
            return [cls._as_safe_text(item) for item in value if item is not None]

        confidence = remediation.get("confidence", 0.0)
        if isinstance(confidence, bool) or not isinstance(
            confidence, (int, float)
        ):
            raise TypeError("confidence must be a number")
        # Do not clamp: schema validation must reject out-of-range values.
        return {
            "recommended_fix": text_field(
                "recommended_fix",
                "Insufficient evidence for a confirmed fix. Collect the missing diagnostic information and reproduce the issue.",
            ),
            "alternative_fixes": list_field("alternative_fixes"),
            "investigation_steps": list_field("investigation_steps"),
            "confidence": confidence,
            "supporting_evidence": list_field("supporting_evidence"),
            "reasoning": text_field(
                "reasoning",
                "The available report does not establish a definitive root cause; further investigation is required.",
            ),
        }

    @staticmethod
    def _validate_remediation_payload(data: dict) -> dict:
        """Validate the public remediation contract without fragile set checks."""
        if not isinstance(data, dict):
            raise TypeError("remediation must be an object")

        required_text = ("recommended_fix", "reasoning")
        required_lists = (
            "alternative_fixes",
            "investigation_steps",
            "supporting_evidence",
        )

        for field in required_text:
            value = data.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")

        for field in required_lists:
            value = data.get(field)
            if not isinstance(value, list):
                raise TypeError(f"{field} must be a list")
            if any(not isinstance(item, str) for item in value):
                raise TypeError(f"{field} must contain only strings")

        confidence = data.get("confidence")
        if isinstance(confidence, bool) or not isinstance(
            confidence, (int, float)
        ):
            raise TypeError("confidence must be a number")
        if not 0.0 <= float(confidence) <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")

        return {
            "recommended_fix": data["recommended_fix"].strip(),
            "alternative_fixes": [item.strip() for item in data["alternative_fixes"]],
            "investigation_steps": [item.strip() for item in data["investigation_steps"]],
            "confidence": float(confidence),
            "supporting_evidence": [item.strip() for item in data["supporting_evidence"]],
            "reasoning": data["reasoning"].strip(),
        }

    @classmethod
    def _sanitize_remediation(
        cls, remediation: dict, warnings: list[str]
    ) -> dict:
        cleaned = dict(remediation) if isinstance(remediation, dict) else {}
        text_fields = ("recommended_fix", "reasoning")
        list_fields = ("alternative_fixes", "investigation_steps", "supporting_evidence")
        for field in text_fields:
            value = cleaned.get(field)
            if isinstance(value, str):
                safe = cls._sanitize_sensitive_logging(value)
                if safe != value:
                    warnings.append(
                        f"Unsafe secret-logging recommendation sanitized in {field}."
                    )
                cleaned[field] = safe
        for field in list_fields:
            values = cleaned.get(field, [])
            if isinstance(values, list):
                safe_values = []
                for value in values:
                    if isinstance(value, str):
                        safe = cls._sanitize_sensitive_logging(value)
                        if safe != value:
                            warnings.append(
                                f"Unsafe secret-logging recommendation sanitized in {field}."
                            )
                        safe_values.append(safe)
                    else:
                        safe_values.append(value)
                cleaned[field] = safe_values
        return cleaned

    @staticmethod
    def _enforce_triage_classification(
        diagnosis: str,
        triage: dict | None,
        language: str,
    ) -> str:
        """Add the authoritative triage classification to avoid LLM guessing."""
        if not triage:
            return diagnosis
        severity = triage.get("severity")
        priority = triage.get("priority")
        if severity is None and priority is None:
            return diagnosis
        if language == "Hindi":
            label = "गंभीरता और प्राथमिकता (Triage)"
        else:
            label = "Severity and Priority (authoritative triage)"
        values = []
        if severity:
            values.append(f"Severity: {severity}")
        if priority:
            values.append(f"Priority: {priority}")
        authoritative = f"{label}: " + ", ".join(values)
        # Keep the model's explanation, but make the source-of-truth values
        # explicit. A consumer can always read the structured triage object.
        if authoritative not in diagnosis:
            return diagnosis.rstrip() + "\n\n" + authoritative
        return diagnosis

    # ------------------------------------------------------------------
    # Parse and validate the combined Ollama JSON response.
    # ------------------------------------------------------------------
    @staticmethod
    def parse_combined_response(response: Any) -> dict:
        """Parse direct JSON, fenced JSON, or common Ollama response wrappers."""
        if isinstance(response, dict):
            data = response
        else:
            raw = response if isinstance(response, str) else getattr(response, "response", None)
            if not isinstance(raw, str) or not raw.strip():
                raise ValueError("Ollama returned an empty or unsupported response.")
            cleaned = raw.strip().lstrip("\ufeff")
            cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
            cleaned = re.sub(r"\s*```$", "", cleaned)
            try:
                data = json.loads(cleaned)
            except json.JSONDecodeError:
                start = cleaned.find("{")
                if start < 0:
                    raise ValueError("Ollama did not return a valid JSON object.")
                try:
                    data, _ = json.JSONDecoder().raw_decode(cleaned[start:])
                except json.JSONDecodeError as exc:
                    raise ValueError("Unable to parse combined diagnosis JSON.") from exc

        if not isinstance(data, dict):
            raise ValueError("Combined response must be a JSON object.")
        remediation = data.get("remediation")
        diagnosis = data.get("ai_diagnosis")
        if not isinstance(remediation, dict):
            raise ValueError("Remediation object missing from response.")
        if isinstance(diagnosis, (dict, list)):
            diagnosis = json.dumps(diagnosis, ensure_ascii=False, default=str)
        if not isinstance(diagnosis, str) or not diagnosis.strip():
            raise ValueError("AI diagnosis missing or empty from response.")
        return {"remediation": remediation, "ai_diagnosis": diagnosis}
