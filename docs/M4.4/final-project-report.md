# Final Project Report — Intelligent Bug Diagnosis Platform with Fix Recommendation Assistance

**Report date:** 29 December 2026  
**Project repository:** https://github.com/naiza16/Creation-of-Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance  
**Documentation phase:** M4.4

## 1. Executive summary

The Intelligent Bug Diagnosis Platform is a web-based software defect analysis system. It accepts a bug report with optional logs, stack trace and environment information, then combines rule-based triage, regex-based log parsing, semantic retrieval from a historical defect knowledge base, duplicate detection, root-cause hypothesis generation and Ollama-based remediation/diagnosis.

The implementation is organized as a FastAPI backend, React/Vite frontend, PostgreSQL persistence layer and ChromaDB vector store. The repository contains separate agent, orchestration, schema, API, data-processing and evaluation modules.

This report describes the repository implementation and the validation assets visible at preparation time. It does not claim an independently re-run test count, a measured accuracy percentage, a production deployment or a developer-rated remediation score unless a dated evidence artifact is attached.

## 2. Problem statement

Bug reports often arrive with partial descriptions, stack traces and application logs. Developers must classify impact, locate the failure, search earlier reports and infer a likely cause before deciding how to investigate or fix the issue. Relevant historical resolutions may be difficult to find manually.

The project addresses this workflow by structuring the submitted report, extracting diagnostic details, retrieving similar historical defects and presenting evidence-based findings in one analysis response.

## 3. Project objectives

1. Provide a structured bug-submission interface and accept report files.
2. Store submitted reports and their analysis output.
3. Estimate severity, priority and affected component.
4. Extract exception details and source locations from supported stack traces.
5. Retrieve semantically similar historical defects.
6. Identify likely duplicate candidates and formulate a root-cause hypothesis.
7. Generate actionable remediation and investigation suggestions using the configured local language model.
8. Provide a frontend for reports, history, knowledge-base information, analytics and testing views.
9. Maintain a controlled workflow for adding human-confirmed resolved bugs to the knowledge base.

## 4. Implementation summary

| Area | Implemented capability |
|---|---|
| Submission | Required title and description; optional stack trace, logs and environment |
| File upload | UTF-8 `.txt` and `.log` report upload validation |
| Persistence | SQLAlchemy `Bug` model and PostgreSQL storage |
| Triage | Rule-based severity, priority and component classification |
| Log analysis | Regex extraction for Python, Java, Node.js and symbolized C/C++ traces |
| Historical search | Sentence Transformer embeddings and persistent ChromaDB retrieval |
| Duplicate detection | Closest-match evaluation using configured Chroma distance cutoff |
| Root cause | Evidence-backed hypothesis using current log findings and historical context |
| Remediation | Combined Ollama-generated fix, alternatives, investigation steps, evidence and reasoning |
| Orchestration | Isolated stages, error/warning capture and timing metadata |
| Analytics | Defect aggregation with date and classification filters |
| Knowledge-base growth | Human-confirmed resolved-bug ingestion with duplicate review |
| Frontend | Dashboard, submission, report, history, agents, knowledge, analytics, testing, settings and profile routes |

## 5. System workflow

1. A user submits a bug through the UI or uploads a supported text/log file.
2. The API validates and processes the report, then invokes the orchestrator.
3. Triage and log analysis produce structured findings.
4. The orchestrator builds a retrieval query from the current report and available log fields.
5. RAG retrieves up to five similar historical bugs from ChromaDB by default.
6. Duplicate detection evaluates the closest retrieved candidate.
7. Root-cause analysis combines current diagnostic signals with historical evidence.
8. The orchestrator formats the historical context and sends a combined prompt to the local Ollama runtime.
9. The output is parsed and validated; the API stores the analysis with the submitted bug and returns the structured result.
10. After a developer confirms a bug is resolved and supplies resolution/root-cause/fix details, the separate ingestion workflow can add it to the knowledge base, unless a similar item needs manual review.

## 6. Technical design

### Backend and persistence

FastAPI exposes bug and analytics routes. Pydantic schemas validate incoming report and result structures. SQLAlchemy persists reports in the `bugs` table, including an overall JSON analysis result.

### Agents and retrieval

Triage and log analysis are deterministic implementations. Retrieval uses `all-MiniLM-L6-v2` and the persistent Chroma collection `historical_bugs`. Duplicate detection's default threshold is a Chroma distance of 1.05; because lower distance means a closer vector in this implementation, values at or below the threshold are flagged as likely duplicates. The derived score is a ranking aid and is not a calibrated probability.

Root-cause analysis treats historical matches as evidence rather than proof. Remediation and the explanatory diagnosis are generated by a combined Ollama prompt, with structured JSON validation and explicit security/evidence constraints.

### Frontend

The React application routes users to dashboard, submission, report, bug history, agent, knowledge, analytics, testing, settings and profile views. The interface is intended to expose the analysis pipeline and its stored outputs.

## 7. Data and knowledge base

The repository contains a raw/processed historical-data pipeline. The dataset processor joins separate reports, short-description, severity, priority, component and resolution histories using bug ID, selects the latest non-empty history value and writes processed JSON.

The persistent vector database is stored under `data/chroma`. The inspected repository source establishes the model, collection and retrieval flow, but a reliable total record count should be taken from the running collection during the final demonstration and captured as evidence rather than assumed from a previous machine/session.

## 8. Evaluation approach

The project includes dedicated evaluator utilities for triage, log analysis, duplicate detection, root-cause analysis, remediation and retrieval. Retrieval evaluation supports measures such as Precision@K, Recall@K, MRR and nDCG when relevance judgments are available. JSON validation cases and results are kept under `data/validation`.

The validation report should state separate categories:
- automated unit/API/integration checks,
- evaluator case checks and their scoring method,
- browser/UI checks,
- end-to-end demonstration runs.

A successful schema check is not the same as diagnostic accuracy. A deterministic agent benchmark is not equivalent to evaluation on unseen real-world bugs. The current report therefore avoids presenting unverified aggregate numbers.

## 9. Demonstration scenarios

The final demonstration should include at least five distinct report types and capture the complete output for each:

1. A Java exception with a source file and line number.
2. A Python traceback with a failing function and line.
3. A Node.js stack trace.
4. A C/C++ symbolized trace.
5. A report containing logs but no stack trace, or a description-only issue.

Use distinct inputs and preserve the actual returned results. Do not copy expected outputs from synthetic examples into the evidence folder as if they were observed results. The companion `final-demo-guide.md` provides the capture checklist.

## 10. Limitations

- Rule-based triage uses keyword heuristics and must be reviewed by a person.
- Stack-trace parsing is pattern-based and can miss unsupported formats or incomplete traces.
- Semantic retrieval identifies similar records, not guaranteed duplicates.
- Root-cause findings are hypotheses and can be wrong if the report or historical context is incomplete.
- Ollama-based diagnosis depends on a locally available model and may produce imperfect or incomplete recommendations.
- The platform does not modify source code or apply fixes.
- Knowledge-base additions require human confirmation and may be routed to manual duplicate review.
- Performance and accuracy depend on local hardware, database state, data quality and runtime configuration.

## 11. Future improvements

1. Collect developer feedback on suggested fixes and measure acceptance/usefulness.
2. Expand and quality-check historical datasets with clear provenance and held-out evaluation.
3. Calibrate triage and duplicate thresholds against labeled real-world cases.
4. Improve parser coverage for additional stack-trace formats.
5. Add authentication, role-based access and production-grade deployment configuration if the product is to be used by multiple teams.
6. Add regression tests for knowledge-base ingestion and API/UI performance.

## 12. Conclusion

The repository implements an end-to-end bug-analysis workflow combining structured submission, deterministic triage and log analysis, historical semantic retrieval, duplicate screening, root-cause hypothesis generation and local-LLM remediation/diagnosis. The M4.4 package documents that implementation and defines a repeatable demonstration. Final claims about pass counts, measured accuracy, runtime and five completed demonstrations must be backed by current dated evidence.


## 13. Final project results and evidence

The final project summary dated 29 December 2026 records the following completed implementation and evaluation outcomes.

### 13.1 Historical defect corpus

The final curated corpus contains **22,735 resolved defects** from Mozilla, Eclipse and Apache-related projects. Apache defect examples were derived from fixing commits in Spark, Kafka and Pulsar. The evaluation split withheld Mozilla/Eclipse defects filed from 1 July 2010 onward and the newest tenth of Apache defects from the knowledge-base/training data, reserving them for testing.

A separate earlier processing run in the project history reported **394,878 processed bug records** in `data/processed/bugs.json`. This count refers to the broader historical processing output and is not the same as the final curated 22,735-defect corpus used in the reported evaluation. The two counts should not be added together or described as the same collection.

### 13.2 Agent benchmark results

| Evaluation | Test population | Result |
|---|---:|---|
| Severity classification | 3,000 later reports | 67% exact; 92% within one severity level |
| Urgency classification | 124 later reports | 81% correct |
| Component classification | 2,797 later reports | 63% top-1; 83% top-3 |
| Log parsing | 87 readable traces | All evaluated error types and failure points correct |
| Root-cause kind | 264 later defects | 60% matched the kind of the real fix |
| Root-cause file localization | 500 later defects | 38% included a file changed by the fix; 58% when a trace was available |
| Duplicate retrieval | 1,000 known duplicates | 51% found in the top five |
| Fix precedent retrieval | 500 later defects | 73% received a real historical precedent |

Severity and urgency remain areas requiring cautious interpretation. Public issue trackers can contain inconsistent labels, and the triage baseline tends to over-predict severity; it found 79% of critical cases in the reported evaluation. Severity should therefore be treated as an initial recommendation, not a replacement for engineering review.

The remediation result indicates that a historical precedent was available; it is not a developer quality/acceptance score. The final report identifies developer rating of recommendations as follow-up work.

### 13.3 Automated and browser testing

The final summary records **96 automated checks passing**:
- **85** unit, agent and interface checks.
- **11** real-browser checks.

The reported test coverage includes agent failure and slow-agent handling, restart during an analysis, malicious input and 40 simultaneous submissions. These are recorded project results; retain the corresponding test logs and browser evidence with the release package.

### 13.4 Performance

Performance was measured with corpus sizes of 1,000, 5,000, 10,000 and 22,735 defects. The final summary reports a typical analysis time of approximately **0.1 seconds** on a two-core CPU-only computer. This is a reported benchmark observation, not a universal service-level guarantee. LLM generation latency and local hardware/runtime conditions can affect end-to-end response time.

### 13.5 Defect tracker status

The defect tracker recorded **27 defects**, of which **24 were closed and 3 remained open** at the time of the final summary. The platform's four milestone implementation is considered delivered, while these three tracked issues and the follow-up evaluation activities remain transparently recorded.

### 13.6 Demonstration outcomes

The final summary records six demonstration submissions:

| Demonstration | Recorded finding |
|---|---|
| Java checkout failure after a release | Critical; missing null check in `DiscountService.java`, line 88 |
| Python nightly report failure | High; database connections not released in `queries.py`, line 112 |
| Logs-only cache service failure | Medium; remote service failure / connection refused |
| Description-only Eclipse debugger issue | Medium; missing null check; `JavaDebugHover.java` identified as the first file to inspect |
| C++ media player crash | Critical; use-after-free in `seek_task.cc`, line 74 |
| Second report of the same crash, worded differently | Recognized as a duplicate at a reported 95% score and returned the historical fix |

The sixth result is the application's reported duplicate score. It should not be described as a statistically calibrated probability unless calibration evidence exists.

### 13.7 Limitations and follow-up

- The platform does not inspect the full source repository or write/apply patches; it recommends changes and locations to investigate.
- Historical examples are drawn from desktop, browser and data software; they are analogies when applied to unrelated web/mobile systems.
- The final summary describes English-language bug-report handling as the supported product scope.
- The application runs as a single server with shared access rather than separate user accounts.
- A real external language-model provider run and developer ratings of fix recommendations remain follow-up items in the final project summary.

## 14. Completion statement

Milestones 1–4 are reported as implemented and tested. M4.4 documents the completed implementation, its benchmark results, limitations and demonstration evidence. The three open tracker items and the two follow-up evaluation activities are not hidden or reclassified as completed; they are recorded as post-delivery work.
