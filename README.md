# 🐞 Intelligent Bug Diagnosis Platform with Fix Recommendation Assistance

An AI-powered software defect analysis platform that combines a **multi-agent diagnosis workflow**, **Retrieval-Augmented Generation (RAG)**, semantic search over historical defects, fix recommendations, defect analytics, and continuous knowledge-base growth.

The platform accepts bug reports and available diagnostic information, analyzes them through specialized agents, retrieves relevant historical defects, and produces a structured diagnosis with potential root causes and remediation suggestions.

> **Project status:** Core modules for bug submission, triage, log analysis, historical retrieval, multi-agent orchestration, root-cause analysis, duplicate detection, remediation, defect analytics, and resolved-bug ingestion are represented in the current codebase. Testing, evaluation, and final demonstration should be reported according to the latest verified test results—not assumed complete from the presence of evaluation modules.

---

## Table of Contents

- [Project Overview](#-project-overview)
- [Objectives](#-objectives)
- [Key Features](#-key-features)
- [System Architecture](#-system-architecture)
- [Multi-Agent Workflow](#-multi-agent-workflow)
- [RAG and Historical Defect Knowledge Base](#-rag-and-historical-defect-knowledge-base)
- [Defect Analytics](#-defect-analytics)
- [Knowledge-Base Growth](#-knowledge-base-growth)
- [Technology Stack and Tools](#-technology-stack-and-tools)
- [Project Structure](#-project-structure)
- [Prerequisites](#-prerequisites)
- [Installation and Setup](#-installation-and-setup)
- [Running the Application](#-running-the-application)
- [API Endpoints](#-api-endpoints)
- [Testing and Evaluation](#-testing-and-evaluation)
- [Milestone Coverage](#-milestone-coverage)
- [Configuration and Data](#-configuration-and-data)
- [Limitations and Future Scope](#-limitations-and-future-scope)
- [Author](#-author)

---

## 🚀 Project Overview

Software teams handle bug reports containing descriptions, error messages, stack traces, application logs, and environment details. Manually investigating these reports, searching historical issues, identifying root causes, and finding possible fixes can be time-consuming.

This project aims to reduce that effort by combining:

1. **Automated bug triage** to classify severity, priority, and affected component.
2. **Log and exception analysis** to extract useful diagnostic information.
3. **Historical defect retrieval** using semantic embeddings and vector similarity search.
4. **Multi-agent diagnosis** for root-cause analysis, duplicate detection, and remediation.
5. **Defect analytics** to identify recurring patterns and trends.
6. **Knowledge-base growth** by adding eligible, confirmed resolved bugs to the vector store.

The system is designed to assist developers and testers. Its root-cause findings and fix recommendations are potential suggestions and should be reviewed before being treated as verified fixes.

## 🎯 Objectives

- Accept bug reports through text submission and supported file uploads.
- Process and analyze bug descriptions, logs, and stack traces.
- Classify bugs by severity, priority, and component.
- Build and query a historical defect knowledge base.
- Retrieve semantically similar historical bugs and their available resolution details.
- Coordinate specialized agents through a central orchestrator.
- Generate structured root-cause findings and potential fix recommendations.
- Detect possible duplicate defects.
- Analyze defect distributions, clusters, and trends.
- Expand the knowledge base using confirmed resolved defects.
- Validate the system through unit, API, integration, and end-to-end tests.

---

## ✨ Key Features

### 1. Bug Submission and File Upload

- Submit bug reports through the application interface/API.
- Upload supported text-based bug report files.
- Capture available fields such as title, description, component, severity, priority, logs, stack trace, and environment details.
- Validate and store submitted bug information.
- Retrieve previously submitted bugs through the bug-history functionality.

The current README/project setup documents `.txt` and `.log` as the intended upload formats. Confirm the accepted extensions and size limits against the current upload endpoint before relying on additional formats.

### 2. Triage Agent

The Triage Agent analyzes the submitted bug and produces classification information, including:

- Severity
- Priority
- Affected component
- Confidence information
- Explanation/reasoning

The severity and priority labels follow the categories configured by the application.

### 3. Log Analysis Agent

The Log Analysis Agent examines available logs and stack traces to extract information such as:

- Exception type
- Error message
- Failure point
- File, class, and method information
- Line number and code-path details, when available
- Confidence and explanation

The agent should handle missing or incomplete diagnostic information without assuming that every submission contains a stack trace.

### 4. Root Cause Analysis Agent

The Root Cause Analysis Agent uses the submitted bug details, available log-analysis output, and retrieved historical defect context to identify potential causes.

It can:
- Analyze bug descriptions and diagnostic context.
- Use semantically similar historical defects as supporting evidence.
- Produce a potential root-cause explanation.
- Include relevant historical resolution information where available.

A retrieved historical match is supporting context, not proof that the current bug has the same root cause.

### 5. Duplicate Detection Agent

The Duplicate Detection Agent compares a submitted bug with historical defect records.

It can:
- Retrieve semantically similar bug reports.
- Identify potential duplicate or related defects.
- Return similarity information and available metadata.
- Surface historical resolution details where available.

Similarity is an indicator for review, not an automatic confirmation that two reports are duplicates.

### 6. Remediation Agent

The Remediation Agent generates potential fixes using available bug details and diagnostic context.

It can:
- Consider bug descriptions and log-analysis findings.
- Use root-cause findings and retrieved historical resolutions as context.
- Generate a possible remediation and its explanation.
- Return structured remediation output.

Recommendations are not automatically applied to source code and must be reviewed and tested by a developer.

### 7. Structured Diagnosis Results

The backend uses Pydantic schemas for structured agent results, including triage, log analysis, root cause, duplicate detection, and remediation.

The final diagnosis can combine the available outputs from the analysis pipeline. If an agent fails or evidence is unavailable, the result should be interpreted in that context.

### 8. Bug History and Dashboard Statistics

The application includes bug storage/history functionality and dashboard statistics for submitted and analyzed bugs. The exact statistics displayed depend on the current frontend and analytics implementation.

---

## 🏗️ System Architecture

```text
                         ┌────────────────────────┐
                         │      User / Tester     │
                         └────────────┬───────────┘
                                      │
                                      ▼
                         ┌────────────────────────┐
                         │     Bug Submission     │
                         │   Text / File Upload   │
                         └────────────┬───────────┘
                                      │
                                      ▼
                         ┌────────────────────────┐
                         │    FastAPI Backend     │
                         │     Bugs API           │
                         └────────────┬───────────┘
                                      │
                                      ▼
                         ┌────────────────────────┐
                         │   Bug Orchestrator     │
                         └────────────┬───────────┘
                                      │
                  ┌───────────────────┴───────────────────┐
                  │                                       │
                  ▼                                       ▼
        ┌────────────────────┐                 ┌────────────────────┐
        │    Triage Agent    │                 │  Log Analysis Agent│
        │ Severity / Priority│                 │ Exceptions / Logs │
        │ Component          │                 │ Stack Trace Details│
        └──────────┬─────────┘                 └──────────┬─────────┘
                   └───────────────────┬─────────────────┘
                                       │
                                       ▼
                         ┌────────────────────────┐
                         │ Historical Bug Retrieval│
                         │ Sentence Transformers  │
                         │       ChromaDB         │
                         └────────────┬───────────┘
                                      │
                  ┌───────────────────┼───────────────────┐
                  │                   │                   │
                  ▼                   ▼                   ▼
        ┌────────────────┐  ┌────────────────┐  ┌────────────────┐
        │ Root Cause     │  │ Duplicate      │  │ Remediation    │
        │ Agent          │  │ Detection Agent │  │ Agent          │
        └────────────────┘  └────────────────┘  └────────────────┘
                  │                   │                   │
                  └───────────────────┼───────────────────┘
                                      │
                                      ▼
                         ┌────────────────────────┐
                         │ Structured Diagnosis   │
                         │ and Fix Suggestions    │
                         └────────────┬───────────┘
                                      │
                                      ▼
                         ┌────────────────────────┐
                         │ Frontend / API Results │
                         └────────────────────────┘


       Supporting modules:
       ┌──────────────────────┐    ┌────────────────────────┐
       │ Defect Analytics     │    │ Confirmed Resolution   │
       │ Trends / Clustering  │    │ Knowledge-Base Ingest │
       └──────────────────────┘    └────────────┬───────────┘
                                                │
                                                ▼
                                     ┌──────────────────────┐
                                     │ ChromaDB Vector Store│
                                     └──────────────────────┘
```

---

## 🤖 Multi-Agent Workflow

The platform contains five specialized agents coordinated by the `BugOrchestrator`.

| Agent | Responsibility | Main output |
|---|---|---|
| Triage Agent | Classifies the submitted bug | Severity, priority, component, confidence/reasoning |
| Log Analysis Agent | Analyzes logs and stack traces | Exception and failure details |
| Root Cause Agent | Identifies potential causes using diagnostic and historical context | Root-cause findings |
| Duplicate Detection Agent | Finds semantically similar defects | Similar bugs and similarity information |
| Remediation Agent | Suggests possible fixes using available context | Remediation recommendations |

### Orchestration responsibilities

- Coordinate agent execution.
- Pass relevant structured outputs between dependent agents.
- Provide historical context to diagnosis components.
- Combine available results into a consolidated response.
- Handle individual agent failures and unavailable information.

The exact execution order and conditional branches are defined by the current implementation in `app/orchestration/bug_orchestrator.py`.

---

## 🧠 RAG and Historical Defect Knowledge Base

The platform uses a Retrieval-Augmented Generation approach to provide historical defect context to diagnosis components.

### Historical dataset

The project has used the **MSR 2013 Mozilla bug dataset** as its historical defect source. The processed historical corpus previously contained approximately **394,878 records** before the resolved-bug ingestion work. Dataset counts can change after preprocessing, filtering, or new ingestion.

Historical records can contain fields such as:

- Bug title and description
- Short description
- Severity and priority
- Component
- Resolution and other available metadata

### RAG pipeline

```text
Historical Bug Dataset
          │
          ▼
Data Cleaning and Preprocessing
          │
          ▼
Processed Bug Records
          │
          ▼
Text / Embedding Preparation
          │
          ▼
Sentence Transformer Embeddings
          │
          ▼
ChromaDB Vector Collection
          │
          ▼
Semantic Similarity Retrieval
          │
          ▼
Historical Context Construction
          │
          ▼
Diagnosis and Remediation
```

### Embedding model

`sentence-transformers/all-MiniLM-L6-v2`

This model converts bug text into dense vector representations so that semantically related bug reports can be retrieved even when their wording differs.

### Vector database

**ChromaDB** stores embeddings together with metadata used to identify and describe historical defect records.

### Retrieval configuration

The implementation discussed and tested uses:
- ChromaDB collection: `historical_bugs`
- Embedding model: `all-MiniLM-L6-v2`
- Retrieval top-K: 5 in the tested retrieval workflow
- Semantic duplicate threshold: 1.05 in the resolved-bug ingestion workflow

Thresholds and retrieval settings are implementation parameters and may be adjusted as evaluation results become available. A distance threshold should not be interpreted as a probability or percentage.

### Historical context in diagnosis

Retrieved records may provide:
- Similar bug descriptions
- Affected component
- Historical resolution
- Root-cause information
- Suggested fix information

The system uses this information as context for diagnosis; historical similarity does not guarantee an identical cause or fix.

---

## 📊 Defect Analytics

The analytics module analyzes available defect records and exposes aggregated information through the analytics API.

Analytics capabilities implemented or represented in the service layer include:

- Severity distribution
- Priority distribution
- Component-wise defect distribution
- Recurring error and exception patterns
- Root-cause and resolution patterns
- Duplicate-related patterns
- Semantic clustering of similar bug reports
- Time-based defect trends
- Filtering by supported attributes such as component, severity, priority, and date range

### Semantic clustering

The clustering service uses:
- Sentence-transformer embeddings
- `MiniBatchKMeans` from scikit-learn

The previously tested clustering workflow used five clusters and a sample of 5,000 records. These are configuration choices, not universal limits.

---

## 🌱 Knowledge-Base Growth

The platform supports adding eligible, confirmed resolved bugs to the historical vector knowledge base.

### Resolved-bug ingestion flow

```text
Submitted Bug
     │
     ▼
Explicit Resolution Confirmation
     │
     ▼
Validate Required Information
     │
     ▼
Check for Similar / Duplicate Record
     │
     ▼
Generate Embedding
     │
     ▼
Insert or Synchronize in ChromaDB
     │
     ▼
Update Ingestion Status
     │
     ▼
Available for Future Retrieval
```

### Ingestion requirements

- The bug must be explicitly confirmed as resolved.
- Resolution, root cause, fix, and required bug information must be provided.
- Potential duplicate records are checked before ingestion.
- A vector embedding and associated metadata are stored in ChromaDB.
- Ingestion/synchronization status is maintained.
- Failed synchronization can be retried through the supported API operation.
- Newly ingested records can be used in later semantic retrieval.

Stack traces and logs can add useful context but are optional for the resolved-bug ingestion function.

### Ingestion API operations

The current API implementation includes:
- `POST /bugs/{bug_id}/knowledge-base`
- `POST /bugs/{bug_id}/knowledge-base/retry`

A previously tested example successfully ingested a confirmed resolved submitted bug and retrieved it from the vector store afterward.

---

## 🧰 Technology Stack and Tools

### Backend and API

| Technology | Usage |
|---|---|
| Python 3.12 | Main backend programming language / recommended development version |
| FastAPI | REST API and backend application |
| Uvicorn | ASGI server |
| Pydantic | Request validation and structured response schemas |
| Pydantic Settings | Application configuration |
| SQLAlchemy | Relational database ORM and database access |
| PostgreSQL | Storage for submitted bug records and application data |
| python-multipart | Multipart form and file-upload support |

### AI, LLM, and RAG

| Technology | Usage |
|---|---|
| Ollama | Local language-model runtime |
| `requests` | HTTP communication with the configured Ollama service |
| Sentence Transformers | Text embedding generation |
| `all-MiniLM-L6-v2` | Sentence embedding model |
| ChromaDB | Vector storage and similarity retrieval |
| RAG | Supplying retrieved historical defect context to diagnosis |

### Data Processing and Analytics

| Technology | Usage |
|---|---|
| NumPy | Numerical operations |
| scikit-learn | `MiniBatchKMeans` clustering and related ML utilities |
| Python standard library | JSON processing, regular expressions, dates, paths, counters, and utilities |

### Frontend

The existing project README identifies the frontend stack as:

- React
- Vite
- Tailwind CSS
- React Router
- JavaScript / JSX
- CSS

### Testing and API Verification

| Tool | Usage |
|---|---|
| Pytest | Unit and integration test execution |
| HTTPX | HTTP requests and API testing |
| FastAPI TestClient | API endpoint testing |
| Postman | Manual API testing and endpoint verification |

### Development Tools

- Visual Studio Code
- PowerShell (Windows development environment)
- Git
- GitHub
- Python virtual environments (`venv`)
- PostgreSQL
- Ollama

---

## 📁 Project Structure

The following structure reflects the backend files and frontend layout identified during project development. Some folders may contain additional files not listed here.

```text
bug-diagnosis/
│
├── app/
│   ├── agents/
│   │   ├── triage_agent.py
│   │   ├── log_analysis_agent.py
│   │   ├── root_cause_agent.py
│   │   ├── duplicate_detection_agent.py
│   │   └── remediation_agent.py
│   │
│   ├── ai/
│   │   ├── ollama_client.py
│   │   └── test_ai_client.py
│   │
│   ├── api/
│   │   ├── bugs.py
│   │   └── analytics.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── init_db.py
│   │   └── logging.py
│   │
│   ├── models/
│   │   └── bug.py
│   │
│   ├── orchestration/
│   │   ├── bug_orchestrator.py
│   │   └── bug_orchestrator_backup.py
│   │
│   ├── schemas/
│   │   ├── bugs.py
│   │   ├── triage.py
│   │   ├── log_analysis.py
│   │   ├── root_cause.py
│   │   ├── duplicate_detection.py
│   │   └── remediation.py
│   │
│   ├── services/
│   │   ├── accuracy_validator.py
│   │   ├── actual_remediation_evaluator.py
│   │   ├── analytics_service.py
│   │   ├── bug_clustering_service.py
│   │   ├── bug_processor.py
│   │   ├── build_vector_store.py
│   │   ├── data_quality_check.py
│   │   ├── duplicate_check.py
│   │   ├── duplicate_detection_evaluator.py
│   │   ├── historical_bug_retriever.py
│   │   ├── historical_dataset_processor.py
│   │   ├── language_detector.py
│   │   ├── log_analysis_evaluator.py
│   │   ├── ollama_remediation_evaluator.py
│   │   ├── prepare_embedding_data.py
│   │   ├── rag_service.py
│   │   ├── remediation_evaluator.py
│   │   ├── resolved_bug_ingestion.py
│   │   ├── retrieval_evaluator.py
│   │   ├── root_cause_evaluator.py
│   │   ├── search_similar_bugs.py
│   │   ├── test_embeddings.py
│   │   ├── test_historical_retriever.py
│   │   ├── test_rag_service.py
│   │   └── triage_evaluator.py
│   │
│   └── main.py
│
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── Sidebar.jsx
│       │   └── StatCard.jsx
│       ├── pages/
│       │   ├── Analytics.jsx
│       │   ├── BugHistory.jsx
│       │   └── SubmitBug.jsx
│       ├── App.jsx
│       ├── App.css
│       ├── index.css
│       └── main.jsx
│
├── tests/
│   ├── test_bug_orchestrator.py
│   ├── test_bug_submission.py
│   ├── test_health.py
│   ├── test_log_analysis_agent.py
│   ├── test_log_analysis_api.py
│   ├── test_triage_agent.py
│   └── test_triage_api.py
│
├── docs/
├── data/
│   ├── raw/
│   ├── processed/
│   └── chroma/
│
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 💻 Prerequisites

Install the following before running the application:

- Python 3.12 (recommended)
- Node.js and npm
- PostgreSQL
- Ollama, with the language model configured for the project
- Git

The backend, frontend, database, and Ollama service must be configured to use the appropriate local ports and connection settings.

---

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/naiza16/Creation-of-Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance.git

cd Creation-of-Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
py -3.12 -m venv env
.\env\Scripts\Activate.ps1
```

### 3. Install backend dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The dependency file should include the packages used by the current source code, including FastAPI, Uvicorn, Pydantic, Pydantic Settings, SQLAlchemy, ChromaDB, Sentence Transformers, NumPy, scikit-learn, Requests, python-multipart, Pytest, and HTTPX.

### 4. Configure environment variables

Create a local `.env` file from the example:

```powershell
Copy-Item .env.example .env
```

Set the database connection and other required configuration values in `.env`, according to `app/core/config.py`.

Do not commit `.env` or expose database passwords, API keys, or other secrets.

### 5. Configure PostgreSQL

Create the database configured by the project. The earlier project setup used:

```sql
CREATE DATABASE bug_diagnosis;
```

Initialize the database tables:

```powershell
python -m app.core.init_db
```

If your `.env` uses a different database name, use that configured database instead.

### 6. Configure Ollama

Install and start Ollama, then ensure the model configured by the project is available locally.

The application communicates with Ollama through the client in:

```text
app/ai/ollama_client.py
```

Check `app/core/config.py` and the Ollama client for the expected host, model name, and request configuration. Do not assume a model name or port that differs from your local configuration.

### 7. Install frontend dependencies

```powershell
cd frontend
npm install
```

---

## ▶️ Running the Application

Run each service in its own terminal.

### Terminal 1 — PostgreSQL

Ensure the PostgreSQL service is running and the configured database is accessible.

### Terminal 2 — Ollama

Start the Ollama service using your local installation. Confirm that the configured model is available.

### Terminal 3 — Backend

From the project root, with the Python virtual environment activated:

```powershell
uvicorn app.main:app --reload
```

The backend is typically available at:

```text
http://127.0.0.1:8000
```

FastAPI Swagger UI:

```text
http://127.0.0.1:8000/docs
```

### Terminal 4 — Frontend

```powershell
cd frontend
npm run dev
```

Vite displays the frontend URL in the terminal, commonly:

```text
http://localhost:5173
```

Use the exact URL printed by Vite if it selects another port.

---

## 🔌 API Endpoints

The backend exposes bug-management and analytics APIs through FastAPI.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/bugs/` | Submit a bug |
| POST | `/bugs/upload` | Upload a bug report |
| GET | `/bugs/stats` | Retrieve bug statistics |
| GET | `/bugs/history` | Retrieve bug history |
| POST | `/bugs/{bug_id}/knowledge-base` | Ingest an eligible resolved bug into the knowledge base |
| POST | `/bugs/{bug_id}/knowledge-base/retry` | Retry knowledge-base synchronization |
| GET | `/analytics/defects` | Retrieve defect analytics |

> The exact HTTP methods, route prefixes, request fields, query parameters, and response schemas should be checked in `app/api/bugs.py`, `app/api/analytics.py`, and the registered routers in `app/main.py`. Use `/docs` for the live API contract.

---

## 🧪 Testing and Evaluation

### Run the test suite

```powershell
pytest
```

Verbose execution:

```powershell
pytest -v
```

Run a focused test file:

```powershell
pytest -v tests/test_bug_orchestrator.py
```

Run the resolved-bug ingestion tests:

```powershell
pytest -q tests/test_resolved_bug_ingestion.py
```

### Evaluation modules

The service layer contains evaluation utilities for several system components:

- Triage classification accuracy
- Log-analysis evaluation
- Root-cause evaluation
- Duplicate-detection evaluation
- Remediation evaluation
- Actual remediation assessment
- Retrieval evaluation
- RAG and historical retrieval checks
- Data-quality validation

### Validation areas

The complete validation plan should cover:

1. Bug submission and file upload.
2. Different bug categories and incomplete reports.
3. Triage classification against available reference labels.
4. Exception and stack-trace extraction.
5. Historical retrieval relevance.
6. Duplicate detection quality, including precision and recall where labelled data is available.
7. Root-cause and remediation output quality.
8. Insufficient-evidence behaviour.
9. Knowledge-base ingestion, retry, and post-ingestion retrieval.
10. Analytics filters and aggregation correctness.
11. Agent context propagation and failure handling.
12. Response time, retrieval latency, and knowledge-base scaling.

The existence of an evaluator module does not by itself establish that an evaluation has been completed. Record the dataset, test conditions, metrics, and actual results when reporting performance.

---

## 🧭 Milestone Coverage

### Milestone 1 — Research, Architecture, and Historical Knowledge Base

- Research into defect analysis, RAG, embeddings, and semantic retrieval.
- System architecture and workflow design.
- Bug submission and file-upload foundation.
- Historical Mozilla defect dataset processing.
- Embedding preparation and ChromaDB vector indexing.
- Semantic retrieval of similar historical bugs.

### Milestone 2 — Intelligent Bug Analysis and Orchestration

- Triage Agent for severity, priority, and component classification.
- Log Analysis Agent for exceptions, stack traces, and failure details.
- Structured Pydantic schemas.
- Central bug orchestration.
- Backend APIs and persistence of submitted bug information.

### Milestone 3 — Root Cause, Duplicate Detection, and Fix Recommendation

- Root Cause Analysis Agent.
- Duplicate Detection Agent.
- Remediation Agent.
- Historical context retrieval for diagnosis.
- Context sharing between agents.
- Consolidated diagnosis and remediation output.

### Milestone 4 — Analytics, Knowledge Growth, Validation, and Documentation

**M4.1 — Defect Pattern Analytics**
- Severity, priority, and component analysis.
- Recurring patterns and defect trends.
- Semantic clustering and analytics filters.

**M4.2 — Knowledge-Base Growth**
- Explicit confirmation of resolved bugs.
- Required-field validation and duplicate checks.
- Embedding generation and ChromaDB ingestion.
- Synchronization status and retry support.

**M4.3 — End-to-End Testing and Validation**
- Functional, API, integration, and end-to-end testing.
- Agent and retrieval evaluation.
- Remediation assessment.
- Insufficient-evidence and failure-path validation.
- Latency and scaling measurements.

**M4.4 — Documentation and Final Demonstration**
- Architecture and technical documentation.
- Agent, RAG, data-model, and API documentation.
- Final project report.
- Demonstration of at least five distinct bug scenarios.
- Demonstration of diagnosis, historical evidence, knowledge-base growth, and analytics.

---

## ⚠️ Limitations and Future Scope

Potential areas for further improvement include:

- More extensive labelled datasets for objective accuracy measurement.
- Broader testing across programming languages and stack-trace formats.
- Improved duplicate-detection thresholds based on precision/recall evaluation.
- More rigorous evaluation of root-cause and fix recommendation quality.
- Explicit handling and presentation of insufficient historical evidence.
- Performance benchmarking with larger vector collections.
- Authentication, authorization, and role-based access where required.
- More detailed audit history for diagnosis and knowledge-base updates.
- Deployment configuration and production monitoring.

---

## 👩‍💻 Author

**Naiza Fatma**

GitHub: [@naiza16](https://github.com/naiza16)

**Repository:** [Intelligent Bug Diagnosis Platform with Fix Recommendation Assistance](https://github.com/naiza16/Creation-of-Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance)


## Deployment target (reference architecture)

For the final project design, the intended deployment topology is **Vercel (React/Vite frontend) + Render (FastAPI backend) + managed PostgreSQL (Neon) + a persistent ChromaDB volume + a separately hosted Ollama-compatible model runtime**. This is a documented deployment target, not a claim that a live instance has already been provisioned or smoke-tested. No public deployment URL is currently recorded.

Before release, replace the local API URL in `frontend/src/api.js` with the deployed backend HTTPS URL, configure FastAPI CORS for the exact Vercel frontend origin, set `DATABASE_URL` through the hosting provider's secret/environment settings, and ensure the backend can reach the model runtime. ChromaDB must use durable storage; ephemeral filesystem storage is not suitable for a persistent knowledge base. Keep database, vector-store and model-service ports private. Verify `/health`, bug submission and persistence, historical retrieval, LLM diagnosis, analytics, knowledge-base sync, and restart persistence after deployment.

Because the current code has local-development API/CORS defaults and an Ollama dependency, a public deployment is **not verified by this repository alone**. Treat this topology as the selected deployment plan until a real URL and dated smoke-test evidence are added.

---

## 📄 License

This project is developed as an academic project. Add a separate `LICENSE` file if the repository is to be distributed under a specific open-source license.
