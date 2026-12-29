# Technical Documentation — Intelligent Bug Diagnosis Platform

**Project:** Intelligent Bug Diagnosis Platform with Fix Recommendation Assistance  
**Documentation phase:** M4.4 — Technical Documentation, Project Report and Final Demonstration  
**Repository:** https://github.com/naiza16/Creation-of-Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance  
**Baseline reviewed:** Repository default branch `main` (source reviewed on 29 December 2026)

## 1. Purpose and scope

This document describes the implemented system visible in the repository: its backend, frontend entry points, persistence, historical-defect retrieval, diagnosis agents, orchestration, API surface, configuration and validation utilities. It is implementation documentation, not a claim that every possible provider, deployment mode or external dataset has been independently verified.

The platform accepts a software bug report containing a title and description, with optional stack trace, logs and environment details. It returns structured triage and diagnostic findings, retrieved historical defects, duplicate-detection output, a root-cause hypothesis and a remediation/diagnosis generated through the configured local Ollama service.

## 2. High-level architecture

```text
React/Vite UI
    |
    | HTTP requests
    v
FastAPI application (app.main)
    |
    +--> Bug API (/bugs)
    |       |
    |       +--> input processing and persistence
    |       +--> BugOrchestrator
    |               |
    |               +--> TriageAgent
    |               +--> LogAnalysisAgent
    |               +--> RAGService -> HistoricalBugRetriever
    |               |                    |
    |               |                    +--> SentenceTransformer
    |               |                    +--> ChromaDB collection
    |               +--> DuplicateDetectionAgent
    |               +--> RootCauseAgent
    |               +--> Ollama combined diagnosis/remediation
    |
    +--> Analytics API (/analytics)
    |
    +--> PostgreSQL (submitted bugs and structured analysis)
```

The orchestrator executes stages with independent error handling and records per-stage timings. The historical vector retrieval path is read-only during diagnosis. Ingestion of newly resolved bugs is implemented separately.

## 3. Technology stack

| Area | Technology evidenced in source |
|---|---|
| Backend API | Python 3.12, FastAPI, Uvicorn, Pydantic |
| Persistence | SQLAlchemy and PostgreSQL |
| Vector retrieval | ChromaDB persistent client |
| Embeddings | Sentence Transformers, `all-MiniLM-L6-v2` |
| Local language model | Ollama HTTP API; default model `gemma3:4b` |
| Frontend | React 19, Vite, React Router, Tailwind CSS |
| Charts | Recharts |
| Tests | Pytest, HTTPX, FastAPI Test Client (listed in requirements/README) |

The frontend package manifest defines Vite development/build/lint/preview scripts. The backend dependency manifest includes FastAPI, SQLAlchemy, ChromaDB, Sentence Transformers, Requests, pytest and httpx.

## 4. Backend modules

### 4.1 Application entry point

`app/main.py` creates the FastAPI application, defines the root and health endpoints, configures CORS for `http://localhost:5173`, and registers the bug and analytics routers. The application metadata reports version `0.1.0`.

### 4.2 Bug submission schema and database model

`app/schemas/bugs.py` defines:

- `BugSubmission`: required title (3–200 characters) and description (minimum 10 characters), with optional stack trace, logs and environment.
- `ResolvedBugConfirmation`: required resolution, root cause, fix and explicit `confirmed_resolved` boolean.

`app/models/bug.py` defines the SQLAlchemy `bugs` table with an integer primary key, title, description, optional stack trace/logs/environment, severity, priority, component, detected language, JSON analysis result and creation timestamp.

`app/core/database.py` creates the SQLAlchemy engine with `pool_pre_ping=True` and a `SessionLocal` session factory. `app/core/config.py` loads `DATABASE_URL` using Pydantic Settings and an `.env` file. Configure credentials in the local environment; never publish a real database password.

### 4.3 Bug API

The router in `app/api/bugs.py` is mounted under `/bugs`. The repository README documents these routes:

| Method | Route | Purpose |
|---|---|---|
| POST | `/bugs/` | Submit and analyze a bug report |
| POST | `/bugs/upload` | Upload a text/log report; source validates `.txt` and `.log` UTF-8 files |
| GET | `/bugs/stats` | Return bug summary statistics |
| GET | `/bugs/history` | Return saved reports and their analysis |
| GET | `/bugs/knowledge-base/search?q=...` | Search historical vector records |
| GET | `/bugs/knowledge-base/stats` | Return historical/vector/team-ingestion counts |

The bug submission route processes the report, calls the orchestrator, detects the report language, persists the report and analysis JSON, then returns the bug ID and structured analysis sections. The upload route rejects unsupported extensions, empty files and non-UTF-8 content.

Resolved-bug ingestion requires human confirmation and non-empty resolution, root cause and fix fields. It checks for a similar vector before upserting a new team-submitted record; a similar record is returned for manual review rather than automatically inserted.

### 4.4 Analytics API

`app/api/analytics.py` exposes `GET /analytics/defects`. It accepts a month window and optional filters for component, severity, priority, exception type, start date and end date. It rejects a start date later than the end date and delegates aggregation to `app.services.analytics_service`.

## 5. Diagnosis agents

### 5.1 TriageAgent

`app/agents/triage_agent.py` is a deterministic keyword/rule-based baseline. It examines title, description, stack trace and logs. It assigns one of four severity values (Critical, High, Medium, Low), one of five priority values (P0–P4), a component label, confidence and a reasoning string. Critical, high and medium classifications are selected by keyword groups; otherwise the default is Low/P4. Component detection has rules for Authentication, Database, API and User Interface, with Unknown as fallback.

The confidence values are rule outputs, not statistically calibrated probabilities. Triage is an initial routing aid and should be reviewed by a developer.

### 5.2 LogAnalysisAgent

`app/agents/log_analysis_agent.py` uses regular expressions to extract exception/error type, message, failure point, file, class, method, line number and code path. The implementation contains parsing patterns for Python, Java, Node.js and symbolized C/C++ stack traces. It produces a confidence score from the extracted fields and a textual explanation. These are supported formats in the parser; not every dialect or unsymbolized trace is guaranteed to parse.

### 5.3 Historical retrieval and RAG

`app/services/historical_bug_retriever.py` loads the Sentence Transformer model `all-MiniLM-L6-v2`, opens the persistent ChromaDB directory `data/chroma`, collection `historical_bugs`, encodes the current query and requests the top five results by default. Each result contains a bug ID, text, distance and metadata.

`app/services/rag_service.py` wraps retrieval and formats returned records (including severity, priority, component, resolution and status metadata) into readable historical context. Vector distance is a retrieval distance; it must not be presented as a calibrated percentage of semantic similarity.

### 5.4 DuplicateDetectionAgent

`app/agents/duplicate_detection_agent.py` selects the closest retrieved historical record (smallest distance). Its default cutoff is `1.05`; a result at or below the cutoff is classified as a likely duplicate. The displayed score is calculated as `1 / (1 + distance)` and is explicitly a simple normalized ranking score, not a calibrated probability or cosine-similarity percentage. The output includes the nearest bug ID, confidence, reasoning and evidence.

### 5.5 RootCauseAgent

`app/agents/root_cause_agent.py` uses the current log-analysis findings and the best retrieved historical bug. It prioritizes current evidence for recognized exception classes (including NullPointerException and ConnectionError), and otherwise may use the error message or a confirmed historical root-cause field to formulate a hypothesis. It returns a root-cause statement, confidence, supporting evidence and reasoning. Historical similarity is supporting context, not proof of the current issue's cause.

### 5.6 Remediation and combined diagnosis

The orchestrator builds one combined prompt containing the current bug, triage output, log analysis, duplicate result, root-cause hypothesis and formatted historical context. It sends the prompt to `OllamaClient`, parses the JSON response, sanitizes output, validates the remediation fields and exposes an AI diagnosis response.

`app/agents/remediation_agent.py` also contains a standalone remediation prompt/client path. The orchestrator's inspected main path uses its own combined prompt and Ollama client for the combined remediation/diagnosis stage.

The prompt includes evidence rules, language handling and security rules: do not expose secrets, do not recommend logging credentials, do not weaken authentication, do not invent file names or claim unverified fixes/tests. Generated output remains a recommendation for human review; the system does not apply source-code patches.

### 5.7 Ollama client

`app/ai/ollama_client.py` sends a POST request to `http://localhost:11434/api/generate` by default, with model `gemma3:4b`, `stream: false`, JSON response format, temperature 0.1 and `num_predict: 1200`. The timeout is configurable per call. The Ollama service and model must be running locally for this stage to succeed. If the call fails, the orchestrator records a quality warning rather than silently claiming a generated result.

## 6. Orchestration and failure handling

`app/orchestration/bug_orchestrator.py` carries out the following sequence:

1. Detects a natural-language label from title and description.
2. Runs triage.
3. Runs log analysis.
4. Builds a retrieval query from the report and available parsed log fields.
5. Retrieves historical defects.
6. Runs duplicate detection on retrieved candidates.
7. Runs root-cause analysis using current findings and retrieved history.
8. Formats historical context.
9. Generates combined remediation and human-readable diagnosis through Ollama.
10. Records stage timings and returns results, errors and quality warnings.

Each deterministic/retrieval stage has its own exception handling. A failed stage is recorded in the `errors` list and later stages receive whatever evidence remains available. The combined LLM stage records generation/processing problems as quality warnings. The returned structure includes `triage`, `log_analysis`, `historical_bugs`, `duplicate_detection`, `root_cause`, `remediation`, `ai_diagnosis`, `errors`, `quality_warnings`, `analysis_metadata` and `timings`.

## 7. Historical dataset and knowledge-base growth

The repository contains raw JSON files under `data/raw`, processed JSON under `data/processed`, and a persistent vector-store directory under `data/chroma`. `app/services/historical_dataset_processor.py` joins reports, short descriptions, severity, priority, component and resolution histories by bug ID and extracts the latest non-empty value. The resulting list is written to `data/processed/bugs.json`.

The ingestion and embedding preparation scripts are separate from live retrieval. `app/services/resolved_bug_ingestion.py` uses the same `all-MiniLM-L6-v2` model, collection `historical_bugs`, top-five duplicate candidate search and L2 distance cutoff 1.05. Only a human-confirmed resolved bug with non-empty title, description, component, resolution, root cause and fix is eligible. A semantically similar existing record triggers manual review. Otherwise the record is upserted with stable ID `submitted-{database_bug_id}`.

## 8. Frontend

The frontend uses React and React Router. The current `frontend/src/App.jsx` registers routes for Dashboard, SubmitBug, Report, BugHistory, Agents, Knowledge, Analytics, Testing, Settings and Profile. The navigation state stores the current analysis and opens a report view after submission or selection from history. The package manifest includes Recharts for charts and Tailwind/Vite integration.

## 9. Validation and evaluation assets

The repository tree includes tests and evaluator utilities. The current local tree provided for this documentation includes backend test modules at the root and under `app/ai`, plus evaluator scripts under `app/services`. It also includes JSON validation inputs and outputs under `data/validation`, including retrieval, triage, log analysis, duplicate detection, root-cause and remediation evaluation artifacts.

These files show that evaluation utilities and result artifacts exist. They do not, by themselves, prove a fresh full-suite pass on the current machine. Record the date, command, environment and final pass/fail counts from a new test run in the M4.3 validation report before making a current pass-rate claim.

## 10. Local setup

Use Python 3.12 as indicated by the repository README.

```powershell
py -3.12 -m venv env
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure a local PostgreSQL database and set `DATABASE_URL` in `.env`. Initialize tables:

```powershell
python -m app.core.init_db
```

Start the API from the repository root:

```powershell
uvicorn app.main:app --reload
```

Start the frontend in a separate terminal:

```powershell
cd frontend
npm install
npm run dev
```

The API is expected at `http://127.0.0.1:8000`; Swagger UI is at `http://127.0.0.1:8000/docs`; Vite normally serves at `http://localhost:5173`.

## 11. Operational limitations and safe interpretation

- Triage is keyword/rule-based; confidence values are heuristic.
- Log analysis depends on supported stack-trace patterns and may return partial fields.
- A nearest historical defect is not necessarily the same defect.
- Chroma distance and the normalized score should not be described as a calibrated probability.
- Root-cause output is a hypothesis unless independently confirmed.
- Ollama is a local dependency for generated remediation/diagnosis. Its availability and output quality depend on the local model/runtime.
- The application recommends investigation/fixes; it does not edit source code, apply patches or prove the issue is resolved.
- Validate all recommendations in the affected application and test environment before adoption.

## 12. Source-of-truth note

Repository content changes over time. This document reflects the inspected source modules on the repository's `main` branch at the time it was prepared. When implementation changes, update the relevant sections and rerun validation before reporting new outcomes.


## 13. Project-wide dataset, evaluation and completion record

The final project summary supplied on 29 December 2026 records a curated historical defect corpus of **22,735 resolved defects** from Mozilla, Eclipse and Apache-related projects. The Apache records were collected from commits that fixed defects in Apache Spark, Kafka and Pulsar. The Mozilla and Eclipse source collections were filtered by filing date, and the newest tenth of the Apache records was held out. Mozilla/Eclipse defects filed from 1 July 2010 onward and the newest tenth of Apache defects were excluded from training/knowledge-base use and reserved for evaluation. This separation is intended to reduce leakage between retrieval/training records and evaluation records.

An earlier processing run in the project history reported **394,878 processed bug records** in `data/processed/bugs.json`. This is a distinct upstream processing count and must not be confused with the curated 22,735-record resolved-defect corpus reported in the final evaluation summary. The live Chroma collection count is a runtime value and should be read from the running system rather than inferred from either dataset count.

### Recorded benchmark results

| Component | Evaluation set | Recorded result |
|---|---:|---|
| Triage — severity | 3,000 later reports | 67% exact; 92% within one severity level |
| Triage — urgent/not urgent | 124 later reports | 81% correct |
| Triage — component | 2,797 later reports | 63% top-1; 83% top-3 |
| Log analysis | 87 readable traces | All evaluated error types and failure points correct |
| Root cause — cause kind | 264 later defects | 60% match to real fix kind |
| Root cause — affected files | 500 later defects | 38% include a file changed by the fix; 58% when a trace was supplied |
| Duplicate detection | 1,000 known duplicates among 22,735 defects | 51% retrieved in top five |
| Fix recommendation | 500 later defects | 73% received a real historical precedent; human quality rating not yet completed |

The log-analysis result is specific to the 87 evaluated readable traces and should not be generalized to every possible trace format. The duplicate result is top-five retrieval of known duplicates, not a claim that every duplicate is automatically identified. The fix result measures availability of a real precedent, not developer acceptance or successful application of a generated patch.

### Performance evaluation

The final project summary records performance measurements at corpus sizes of **1,000, 5,000, 10,000 and 22,735 defects**. The summary describes a typical analysis as approximately one tenth of a second on a two-core CPU-only computer. Preserve the raw benchmark outputs and measurement conditions with the release evidence; do not interpret this as a guaranteed latency for all machines, database states or LLM-enabled requests. In particular, local Ollama generation time can differ from the deterministic retrieval/agent processing time.

### Automated testing

The final project summary records **96 automated checks passing**: 85 unit/agent/interface checks and 11 real-browser checks. Coverage described includes agent failure/slowdown handling, restart during analysis, malicious input and 40 concurrent submissions. The exact execution logs and test command output should be retained as evidence alongside the summary.

### Defect tracking

The project defect tracker records **27 defects found**, with **24 closed and 3 open** at the time of the final report. The open items should remain visible in the defect tracker and be described accurately; a complete implementation milestone does not mean every enhancement or follow-up issue has been closed.

### Remaining follow-up work

The final project summary identifies two follow-up items: a run with a real external language-model provider (the local Ollama path was exercised with a stand-in server in that report) and developer ratings of fix recommendations. The current implementation's Ollama client is configured for a local Ollama endpoint; do not claim an external provider integration has been validated unless separate evidence is added.
