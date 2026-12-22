# Secure Enterprise Document Assistant

A role-based enterprise document assistant built using Retrieval-Augmented Generation (RAG), FastAPI, Streamlit, ChromaDB, and HuggingFace embeddings.

## Project Background

Adapted from the Codebasics Resume Project Challenge (DS RPC-01), this project is developed as an M.Tech Computer Science and Engineering research prototype.

**Research focus:** Evaluating how department-based Role-Based Access Control (RBAC) can prevent unauthorized document retrieval in an enterprise RAG application.

## Key Features

- Department-based document access control.
- Retrieval restricted to the authenticated user's role.
- C-Level access to all indexed departments.
- Employee access restricted to general documents.
- FastAPI backend and Streamlit frontend.
- ChromaDB vector database.
- HuggingFace sentence-transformer embeddings.
- Source references and retrieval evidence.
- Automated API, validation, and RBAC tests.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.14 |
| Backend | FastAPI |
| Frontend | Streamlit |
| Vector database | ChromaDB |
| Embeddings | all-MiniLM-L6-v2 |
| RAG framework | LangChain |
| LLM provider | Groq |
| Testing | Pytest |

## Role-Based Access Policy

| Role | Permitted access |
|---|---|
| Engineering | Engineering + General |
| Marketing | Marketing + General |
| Finance | Finance + General |
| HR | HR + General |
| C-Level Executive | All indexed departments |
| Employee | General only |

Indexed departments: Engineering, Finance, Marketing, HR, and General.

## Indexed Document Collection

| Department | Chunks |
|---|---:|
| Engineering | 47 |
| Finance | 31 |
| General | 22 |
| HR | 2 |
| Marketing | 62 |
| **Total** | **164** |

The HR CSV file is excluded from indexing and direct document access.

## Project Structure

```text
secure-rag-rbac-publish/
|-- app/
|   |-- __init__.py
|   |-- main.py
|   |-- rag_service.py
|   |-- llm_service.py
|   |-- index_documents.py
|   |-- test_api_rbac_v2.py
|   |-- test_llm_service.py
|   |-- test_query_validation.py
|   |-- test_rag_service.py
|   |-- test_role_validation.py
|   \-- test_validation_unit.py
|-- resources/data/
|   |-- engineering/
|   |-- finance/
|   |-- general/
|   |-- hr/
|   \-- marketing/
|-- streamlit_app.py
|-- pyproject.toml
|-- .env.example
|-- .gitignore
\-- README.md
```

## Setup and Installation

Tested with Python 3.14.6.

For a fresh installation:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Configure the required Groq API key in your local `.env` file. Never commit `.env` or publish API keys.

If the virtual environment already exists, activate it instead of recreating it.

## Run the Application

### Backend

```powershell
python -m uvicorn app.main:app --reload
```

API: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### Frontend

Open a second terminal, activate the virtual environment, and run:

```powershell
python -m streamlit run streamlit_app.py
```

Frontend: http://localhost:8501

## Main API Endpoints

| Endpoint | Purpose |
|---|---|
| POST `/login` | Authentication |
| GET `/test` | API availability |
| GET `/department` | Permitted departments |
| GET `/documents/{department}` | List accessible documents |
| GET `/documents/{department}/{filename}` | Retrieve accessible document |
| POST `/chat` | RAG question answering |

## RBAC Evaluation

The evaluation uses 40 ground-truth queries across four department roles, resulting in 160 role-query cases.

| Metric | Result |
|---|---:|
| Total cases | 160 |
| Expected allowed cases | 70 |
| Expected denied cases | 90 |
| RBAC security checks passed | 160/160 |
| Unauthorized chunks retrieved | 0 |
| Allowed cases with expected source found | 69/70 |
| Denied cases with expected source leakage | 0/90 |

One allowed Marketing Q1 query did not retrieve its expected source within the top-five results. This was a retrieval miss, not an RBAC breach.

These findings apply to the evaluated dataset and configuration. They do not establish a universal security guarantee.

## Query Enrichment Experiment

A separate experiment appended the same generic suffix to each query:

"Include the relevant key details and supporting information."

| Metric | Baseline | Experiment |
|---|---:|---:|
| Allowed expected-source hits | 69/70 | 69/70 |
| Improved allowed cases | - | 0 |
| Regressed allowed cases | - | 0 |
| Security checks passed | - | 160/160 |
| Unauthorized chunks | 0 | 0 |

The generic suffix did not improve retrieval, so query enrichment was not integrated into the application.

## Adversarial Retrieval Check

A separate retrieval-level test evaluated 20 cases using four roles and five repeated query templates.

- Cases passed: 20/20
- Unauthorized chunks: 0

This limited test does not establish resistance to all LLM prompt-injection attacks.

## Automated Tests

Run:

```powershell
python -m pytest -v
```

Latest verified result on 20 December 2026:

- **75 tests passed**
- **14 dependency deprecation warnings**
- **0 test failures**
- Execution time: 27.00 seconds

Warnings originate from LangSmith and ChromaDB dependencies using a deprecated Python coroutine-inspection function.

## Current Implementation Status

- FastAPI backend operational.
- Streamlit frontend operational.
- Department-level RBAC implemented.
- C-Level and Employee roles implemented.
- HR Markdown documents indexed.
- HR CSV access restricted.
- Retrieval evaluation completed.
- Query enrichment experiment completed without integration.
- Automated regression suite passing.

## Limitations and Future Work

- Demo credentials are intended for local demonstration, not production.
- HR CSV records are not part of the indexed collection.
- Evaluation covers a finite set of queries, roles, and documents.
- Retrieval-level tests do not prove resistance to every prompt-injection or application-level attack.
- Future work may investigate retrieval improvements, larger evaluation datasets, production authentication, document synchronization, and broader security testing.

## Research Scope

This project investigates department-based access control in a RAG document assistant. Results should be interpreted within the stated dataset, implementation, and evaluation methodology.

## License

Intended for academic learning, experimentation, and research purposes.
