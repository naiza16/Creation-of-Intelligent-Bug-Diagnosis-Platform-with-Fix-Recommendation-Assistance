# Final Demonstration Guide — Intelligent Bug Diagnosis Platform

## 1. Demonstration objective

Demonstrate at least five distinct bug submissions and show the full available analysis result for each. The aim is to show the workflow from report submission through triage, log analysis, historical retrieval, duplicate detection, root-cause analysis and remediation/AI diagnosis.

This guide specifies the procedure and evidence to capture. It does not claim that these five runs have already been performed.

## 2. Preconditions

Before recording evidence:

- Start PostgreSQL and confirm the configured database is reachable.
- Confirm the ChromaDB persistent data is available at `data/chroma`.
- Start Ollama and confirm the configured model is installed (default: `gemma3:4b`).
- Activate the Python 3.12 virtual environment and install `requirements.txt`.
- Start the backend from the repository root: `uvicorn app.main:app --reload`.
- Start the frontend in a second terminal: `cd frontend; npm run dev`.
- Open the frontend and verify that dashboard/history pages load.
- Open FastAPI Swagger at `http://127.0.0.1:8000/docs` as a backup API demonstration surface.

If Ollama is unavailable, the orchestrator may still return deterministic and retrieval stages, but the combined remediation/diagnosis portion may be absent and a quality warning may be recorded. Do not present a partial pipeline as a fully completed pipeline.

## 3. Five distinct scenarios

Use these scenarios as test inputs. Adjust the report text to the actual test environment, but retain unique issue types so the submissions are distinct. The expected findings below are targets for inspection, not guaranteed outputs.

### Demo 1 — Java null-pointer failure

**Title:** Checkout fails when discount details are missing

**Description:** During checkout, the service returns an internal error when a customer places an order without an optional discount object. The checkout request fails and the order is not completed.

**Stack trace:**
```text
java.lang.NullPointerException: Cannot invoke "Discount.getCode()" because "discount" is null
    at com.shop.checkout.DiscountService.applyDiscount(DiscountService.java:88)
    at com.shop.checkout.CheckoutService.completeOrder(CheckoutService.java:142)
```

**Environment:** Java service, test environment.

**Inspect:** Severity/priority/component from rule-based triage; exception type, method and file/line extraction; historical matches; duplicate result; root-cause hypothesis; generated fix and investigation steps.

### Demo 2 — Python database connection failure

**Title:** Nightly report job fails while opening a database connection

**Description:** The scheduled report job stops when the database connection cannot be established. The failure occurs before report rows are loaded.

**Stack trace:**
```text
Traceback (most recent call last):
  File "reports/queries.py", line 112, in load_report_rows
    connection = create_connection()
ConnectionError: database service is unavailable
```

**Environment:** Python batch worker, test environment.

**Inspect:** ConnectionError/error message, file/function/line, retrieved historical database issues and cautious remediation advice.

### Demo 3 — Node.js request timeout

**Title:** Order API times out while calling inventory service

**Description:** Requests to the order endpoint intermittently time out while waiting for the inventory service response. The issue is reproducible in the test environment during service latency.

**Stack trace:**
```text
Error: RequestTimeout: inventory service request timed out
    at InventoryClient.fetchAvailability (src/clients/inventory.js:64:15)
    at OrderService.createOrder (src/services/order.js:121:22)
```

**Environment:** Node.js API, test environment.

**Inspect:** Error/exception extraction, JS source location, triage classification, historical retrieval and LLM output. A timeout does not guarantee a particular root cause; verify service/network evidence.

### Demo 4 — C++ invalid memory access

**Title:** Media processing task crashes during seek operation

**Description:** The media-processing worker crashes while seeking within a media stream. The supplied symbolized trace points to the seek task.

**Stack trace:**
```text
#0  MediaSession::seek(long) at src/media/seek_task.cc:74
#1  PlaybackController::handleSeek(long) at src/media/controller.cc:203
std::runtime_error: invalid media session state
```

**Environment:** C++ media worker, test environment.

**Inspect:** C++ error extraction, method/file/line parsing, history matches and whether the model clearly distinguishes evidence from hypotheses.

### Demo 5 — Logs-only remote service failure

**Title:** Cache service is unreachable from the application

**Description:** The application cannot read cached session data because the remote cache service refuses the connection. No application stack trace is available.

**Logs:**
```text
2026-12-29 10:14:02 ERROR cache-client ConnectionError: connection refused
2026-12-29 10:14:02 WARN session lookup skipped; cache endpoint unavailable
```

**Environment:** Test deployment; cache service endpoint configured through local test settings.

**Inspect:** Log-derived error information, missing source-location handling, database persistence and the quality of the investigation steps.

## 4. Optional sixth scenario — duplicate candidate

Submit a second report describing the same underlying symptoms as one of the earlier demo reports, but phrase it differently. Record the duplicate detector's actual nearest bug ID, Chroma distance, configured cutoff and decision.

Do not manually label a run as a confirmed duplicate based only on the derived normalized score. The implementation uses a distance cutoff of 1.05; the detector result is a likely-duplicate signal for developer review.

## 5. Capture checklist

Save screenshots and, where possible, sanitized API response JSON under `docs/M4.4/demo-evidence/`.

For each of the five required submissions, capture:

1. Submission form showing title and input type.
2. Confirmation or report screen showing the generated bug ID.
3. Triage result (severity, priority, component, confidence and reasoning).
4. Log analysis result (exception, message, file, method, line and code path, as available).
5. Historical retrieval list (IDs, distances and metadata).
6. Duplicate detection result and evidence.
7. Root-cause hypothesis, confidence and supporting evidence.
8. Remediation recommendation, alternatives, investigation steps and reasoning.
9. Any errors, quality warnings and stage timings.
10. Bug-history record showing that the report was persisted.

Use filenames such as:

- `demo-01-java-submission.png`
- `demo-01-java-full-analysis.json`
- `demo-02-python-submission.png`
- `demo-02-python-full-analysis.json`

Continue the numbering through Demo 05. Remove access tokens, passwords, session cookies, private URLs and personal data from screenshots/JSON before committing evidence.

## 6. Suggested run record

Complete one record after each actual run:

| Field | Value |
|---|---|
| Demo ID | |
| Date/time | |
| Input scenario | |
| Created bug ID | |
| API response status | |
| Triage present | |
| Log analysis present | |
| Historical results count | |
| Duplicate result | |
| Root-cause result | |
| Remediation result | |
| Errors/quality warnings | |
| Evidence filenames | |

## 7. Demonstration acceptance checklist

- [ ] Five distinct bug reports submitted successfully.
- [ ] Each report has a unique saved bug ID.
- [ ] Full available pipeline output captured for each report.
- [ ] Partial/failed stages are explicitly identified.
- [ ] At least one stack-trace scenario demonstrates parsed file/method/line information.
- [ ] At least one logs-only or description-only scenario demonstrates missing-field handling.
- [ ] Optional duplicate scenario records the actual measured distance and threshold.
- [ ] Evidence is sanitized and stored under this folder.
- [ ] Demonstration outcomes are summarized with observed values, not expected values.

## 8. Presenter closing

Explain that the system is a developer-assistance tool. It organizes evidence and recommends where to investigate; it does not prove root cause, edit code, or apply a production fix. Historical matches are analogies that must be checked against the current application.


## 9. Recorded final demonstration outcomes

The final project summary supplied on 29 December 2026 records six demonstration runs. These are the reported outcomes; keep the corresponding screenshots and full API outputs in `demo-evidence` when available.

| Demo | Input type | Recorded result |
|---|---|---|
| 1. Java checkout failure after release | Java stack trace | Critical; missing null check in `DiscountService.java:88` |
| 2. Python nightly report stops | Python traceback | High; database connections not released in `queries.py:112` |
| 3. Cache server unreachable | Logs only | Medium; remote service connection refused |
| 4. Eclipse debugger issue | Description only | Medium; missing null check; `JavaDebugHover.java` surfaced as first file to inspect |
| 5. Media player crash | C++ trace | Critical; use-after-free in `seek_task.cc:74` |
| 6. Reworded report of the same crash | Duplicate follow-up | Recognized as a duplicate with a reported 95% score and returned the historical fix |

The 95% value is the score reported by the demonstration summary; it is not necessarily a calibrated probability. Preserve the actual duplicate result fields and distance in the evidence JSON.

## 10. Final presentation narrative

The demonstration can be presented in this order:

1. Explain the incoming bug report and the optional stack-trace/log fields.
2. Show triage output and its severity/priority/component reasoning.
3. Show parsed exception and source-location fields when present.
4. Show the top-five historical matches and their metadata.
5. Explain the duplicate detector's candidate and configured distance rule.
6. Show root-cause hypothesis with evidence.
7. Show remediation, alternatives and investigation steps from the combined Ollama response.
8. Show that the report is saved in bug history.
9. For the duplicate follow-up, compare the differently worded report with the earlier issue and show the returned precedent.
10. Close by explaining that the tool recommends investigation and fixes; it does not patch source code or independently verify a production repair.
