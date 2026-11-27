# 🐞 Intelligent Bug Diagnosis Platform with Fix Recommendation Assistance

An intelligent software bug diagnosis platform designed to automate bug triage, log analysis, historical defect retrieval, and root-cause-oriented diagnosis using a multi-agent architecture.

The platform accepts bug reports, stack traces, application logs, and environment details, then analyzes them to extract useful diagnostic information and classify bugs based on severity, priority, and affected components.

---

## 🚀 Project Overview

Software development teams receive a large number of bug reports containing incomplete descriptions, stack traces, logs, and environment information. Manually analyzing these reports can be time-consuming and inconsistent.

This project aims to build an intelligent bug diagnosis system that can:

- Analyze submitted bug reports
- Automatically classify bug severity and priority
- Identify affected software components
- Parse stack traces and application logs
- Extract exception details and failure points
- Search historical defects using semantic similarity
- Maintain a historical defect knowledge base
- Orchestrate multiple specialized diagnosis agents
- Provide a foundation for automated root-cause analysis and fix recommendations

---

## 🏗️ System Architecture

```text
                    ┌──────────────────────┐
                    │      Bug Report      │
                    │ Title / Description  │
                    │ Logs / Stack Trace   │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │   Bug Submission     │
                    │       Module         │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │  Multi-Agent         │
                    │  Orchestrator        │
                    └───────┬───────┬──────┘
                            │       │
              ┌─────────────┘       └─────────────┐
              ▼                                   ▼
      ┌─────────────────┐               ┌─────────────────┐
      │  Triage Agent   │               │ Log Analysis    │
      │                 │               │ Agent           │
      ├─────────────────┤               ├─────────────────┤
      │ Severity        │               │ Exception       │
      │ Priority        │               │ Error Message   │
      │ Component       │               │ Failure Point   │
      │ Confidence      │               │ File / Method   │
      └────────┬────────┘               │ Line Number     │
               │                        │ Code Path       │
               │                        └────────┬────────┘
               │                                 │
               └──────────────┬──────────────────┘
                              ▼
                    ┌──────────────────────┐
                    │   Diagnosis Results  │
                    │ + Historical Search  │
                    └──────────────────────┘
```

---

## ✨ Features

### 1. Bug Submission

Users can submit:

- Bug title
- Bug description
- Stack trace
- Application logs
- Environment information

The backend validates and normalizes the submitted information before sending it through the analysis pipeline.

---

### 2. Bug Report File Upload

Bug reports can also be uploaded as text files.

Supported formats:

```text
.txt
.log
```

Uploaded reports are validated, processed, analyzed, and stored in PostgreSQL.

---

### 3. Triage Agent

The Triage Agent analyzes the bug report and determines:

- Severity
- Priority
- Affected component
- Confidence score
- Reasoning

Severity levels:

```text
Critical
High
Medium
Low
```

Priority levels:

```text
P0
P1
P2
P3
P4
```

---

### 4. Log Analysis Agent

The Log Analysis Agent extracts structured information from stack traces and application logs.

It identifies:

- Exception type
- Error message
- Failure point
- File name
- Class name
- Method name
- Line number
- Code path
- Confidence
- Reasoning

The current implementation supports different stack-trace formats, including Python and Java traces.

---

### 5. Multi-Agent Orchestration

The orchestration layer coordinates the diagnosis agents.

Current flow:

```text
Bug Submission
      │
      ├──► Triage Agent
      │
      └──► Log Analysis Agent
                  │
                  ▼
          Combined Analysis
```

Agent failures are handled independently so that failure of one analysis component does not unnecessarily terminate the complete pipeline.

---

### 6. PostgreSQL Bug Storage

Submitted bugs and their analysis results are stored in PostgreSQL.

Stored information includes:

- Bug ID
- Title
- Description
- Stack trace
- Logs
- Environment
- Severity
- Priority
- Component
- Creation timestamp

---

### 7. Bug History

Previously submitted bugs can be retrieved through the backend and displayed in the frontend.

The history module provides:

- Bug ID
- Bug title
- Description
- Severity
- Priority
- Component
- Environment
- Submission timestamp

---

### 8. Bug Statistics

The dashboard retrieves real-time statistics from PostgreSQL, including:

- Total bugs
- Critical bugs
- High-priority bugs
- Analyzed bugs

---

## 🧠 Historical Defect Knowledge Base

The project includes a historical software defect knowledge base based on the MSR 2013 Mozilla bug dataset.

The knowledge-base pipeline is:

```text
Raw Historical Dataset
        │
        ▼
Data Cleaning & Standardization
        │
        ▼
Processed Bug Records
        │
        ▼
Embedding Preparation
        │
        ▼
Sentence Embeddings
        │
        ▼
ChromaDB Vector Store
        │
        ▼
Semantic Similarity Search
```

Historical records contain information such as:

- Bug descriptions
- Short descriptions
- Severity
- Priority
- Components
- Resolutions

---

## 🔎 Semantic Bug Retrieval

The platform uses semantic embeddings to search for historically similar bugs.

The current embedding model is:

```text
all-MiniLM-L6-v2
```

The vector store is:

```text
ChromaDB
```

General retrieval flow:

```text
New Bug Report
      │
      ▼
Generate Embedding
      │
      ▼
Vector Similarity Search
      │
      ▼
Retrieve Similar Historical Bugs
      │
      ▼
Use Retrieved Context for Diagnosis
```

This provides the foundation for future root-cause analysis and fix recommendation capabilities.

---

## 🛠️ Technology Stack

### Backend

- Python 3.12
- FastAPI
- Pydantic
- SQLAlchemy
- PostgreSQL

### AI / Data Processing

- Sentence Transformers
- `all-MiniLM-L6-v2`
- ChromaDB
- Semantic Similarity Search
- Rule-based Agent Logic

### Frontend

- React
- Vite
- Tailwind CSS
- React Router

### Testing

- Pytest
- HTTPX
- FastAPI Test Client

### Development Tools

- Git
- GitHub
- Postman

---

## 📁 Project Structure

```text
bug-diagnosis/
│
├── app/
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── log_analysis_agent.py
│   │   └── triage_agent.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   └── bugs.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── init_db.py
│   │   └── logging.py
│   │
│   ├── models/
│   │   └── bug.py
│   │
│   ├── orchestration/
│   │   ├── __init__.py
│   │   └── bug_orchestrator.py
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── bugs.py
│   │   ├── log_analysis.py
│   │   └── triage.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── accuracy_validator.py
│   │   ├── bug_processor.py
│   │   ├── build_vector_store.py
│   │   ├── data_quality_check.py
│   │   ├── duplicate_check.py
│   │   ├── historical_dataset_processor.py
│   │   ├── prepare_embedding_data.py
│   │   ├── search_similar_bugs.py
│   │   └── test_embeddings.py
│   │
│   └── main.py
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       │   ├── Sidebar.jsx
│       │   └── StatCard.jsx
│       │
│       ├── pages/
│       │   ├── BugHistory.jsx
│       │   └── SubmitBug.jsx
│       │
│       ├── App.css
│       ├── App.jsx
│       ├── index.css
│       └── main.jsx
│
├── tests/
│   ├── __init__.py
│   ├── test_bug_orchestrator.py
│   ├── test_bug_submission.py
│   ├── test_health.py
│   ├── test_log_analysis_agent.py
│   ├── test_log_analysis_api.py
│   ├── test_triage_agent.py
│   └── test_triage_api.py
│
├── docs/
│   ├── M1.1_Research_and_Technical_Understanding.md
│   └── M1.2_System_Architecture.md
│
├── requirements.txt
├── .env.example
├── .gitignore
├── test_bug.txt
└── test_bug_2.txt
```

---

## ⚙️ Installation

### 1. Clone the Repository

```bash
git clone https://github.com/naiza16/Creation-of-Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance.git
cd Creation-of-Intelligent-Bug-Diagnosis-Platform-with-Fix-Recommendation-Assistance
```

---

### 2. Create Python Virtual Environment

Python 3.12 is recommended.

Windows:

```powershell
py -3.12 -m venv env
```

Activate:

```powershell
.\env\Scripts\Activate.ps1
```

---

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4. Configure Environment Variables

Create your local `.env` file from `.env.example`.

Windows:

```powershell
Copy-Item .env.example .env
```

Update the PostgreSQL configuration according to your local setup.

> `.env` is intentionally excluded from Git.

---

## 🗄️ PostgreSQL Setup

Create the project database:

```sql
CREATE DATABASE bug_diagnosis;
```

Initialize the database tables:

```bash
python -m app.core.init_db
```

---

## ▶️ Running the Backend

From the project root:

```bash
uvicorn app.main:app --reload
```

Backend:

```text
http://127.0.0.1:8000
```

FastAPI Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

---

## ▶️ Running the Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend will normally be available at:

```text
http://localhost:5173
```

If port `5173` is already occupied, Vite may automatically use another available port.

---

## 🔌 API Endpoints

### Health Check

```http
GET /health
```

### Submit Bug

```http
POST /bugs/
```

### Upload Bug Report

```http
POST /bugs/upload
```

### Bug Statistics

```http
GET /bugs/stats
```

### Bug History

```http
GET /bugs/history
```

---

## 🧪 Testing

Run the complete test suite:

```bash
pytest
```

The test suite covers:

- Health API
- Bug submission
- Bug orchestration
- Triage Agent
- Triage API
- Log Analysis Agent
- Log Analysis API

Example:

```bash
pytest -v
```

---

## 📊 Development Status

| Module | Status |
|---|---|
| Research & Technical Understanding | ✅ Completed |
| System Architecture | ✅ Completed |
| Bug Submission Module | ✅ Completed |
| File Upload | ✅ Completed |
| PostgreSQL Integration | ✅ Completed |
| Bug History | ✅ Completed |
| Dashboard Statistics | ✅ Completed |
| Triage Agent | ✅ Completed |
| Log Analysis Agent | ✅ Completed |
| Multi-Agent Orchestration | ✅ Completed |
| Accuracy Validation | ✅ Completed |
| Historical Defect Dataset | ✅ Completed |
| Data Processing | ✅ Completed |
| Semantic Embeddings | ✅ Completed |
| ChromaDB Vector Store | ✅ Completed |
| Semantic Bug Retrieval | ✅ Completed |
| Root Cause Analysis Agent | 🔄 Planned |
| Duplicate Detection Agent | 🔄 Planned |
| Remediation Agent | 🔄 Planned |
| LLM Integration | 🔄 Planned |
| End-to-End RAG Diagnosis | 🔄 Planned |

---

## 🔮 Future Enhancements

The next development phase will focus on integrating the currently prepared historical defect retrieval pipeline with an LLM-based diagnosis workflow.

Planned components include:

### Root Cause Analysis Agent

Analyze:

- Bug description
- Stack trace
- Log analysis
- Similar historical defects

to identify the most probable root cause.

### Duplicate Detection Agent

Compare a newly submitted bug against historical defects to identify potentially duplicate reports.

### Remediation Agent

Generate actionable fix recommendations based on:

- Root cause
- Error context
- Historical resolutions
- Retrieved similar bugs

### LLM Integration

The planned architecture includes a local LLM runtime such as Ollama with a suitable model for intelligent reasoning.

Target architecture:

```text
                    Bug Report
                        │
                        ▼
                 Triage Agent
                        │
                        ▼
              Log Analysis Agent
                        │
                        ▼
             Semantic Retrieval
                        │
                        ▼
              Historical Bugs
                        │
                        ▼
             Root Cause Agent
                        │
                        ▼
             Remediation Agent
                        │
                        ▼
              Fix Recommendation
```

---

## 🎯 Project Objective

The ultimate goal of this project is to assist software development teams in reducing the manual effort required for bug investigation.

### Traditional Workflow

```text
Bug Report
    ↓
Manual Log Investigation
    ↓
Search Historical Bugs
    ↓
Identify Root Cause
    ↓
Research Possible Fix
    ↓
Implement Fix
```

### Proposed Intelligent Workflow

```text
Bug Report
    ↓
Automated Triage
    ↓
Automated Log Analysis
    ↓
Historical Defect Retrieval
    ↓
Root Cause Analysis
    ↓
Fix Recommendation
```

---

## 🧪 Example Bug Analysis

Example input:

```text
Payment API is returning a 500 Internal Server Error.

Users are unable to complete payments during checkout.

java.lang.NullPointerException:
Cannot invoke "User.getId()" because "user" is null

at PaymentService.processPayment(PaymentService.java:128)
```

Expected analysis:

```text
Exception Type : NullPointerException
Failure Point : PaymentService.java
Method        : processPayment
Line Number   : 128
Component     : Payment/API
Environment   : Production
```

The extracted information can then be used by downstream diagnosis and retrieval components.

---

## 🔐 Data & Security

Sensitive configuration files are excluded from version control.

Ignored files include:

```text
.env
env/
.venv/
__pycache__/
data/raw/
data/processed/
data/chroma/
```

The historical dataset and generated vector database are maintained locally and are not included in the Git repository.

---

## 👩‍💻 Author

**Naiza Fatma**

GitHub: [@naiza16](https://github.com/naiza16)

---

## 📄 License

This project is currently developed as an academic/internship project.
