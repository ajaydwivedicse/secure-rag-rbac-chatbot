
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def mock_llm(monkeypatch):
    """Keep API tests independent of the external Groq service."""
    monkeypatch.setattr(
        main_module,
        "generate_answer",
        lambda query, docs, user_department=None: {
            "answer": "Mocked answer for testing.",
            "sources": []
        }
    )


TONY_AUTH = ("Tony", main_module.users_db["Tony"]["password"])
NATASHA_AUTH = ("Natasha", main_module.users_db["Natasha"]["password"])


def test_valid_login(client):
    response = client.get("/login", auth=TONY_AUTH)

    assert response.status_code == 200
    assert response.json()["role"] == "engineering"


def test_invalid_credentials(client):
    response = client.get(
        "/login",
        auth=("Tony", "wrongpassword")
    )

    assert response.status_code == 401


def test_unauthenticated_department_access(client):
    response = client.get("/department")

    assert response.status_code == 401


def test_own_department_access(client):
    response = client.get(
        "/documents/engineering",
        auth=TONY_AUTH
    )

    assert response.status_code == 200


def test_general_department_access(client):
    response = client.get(
        "/documents/general",
        auth=TONY_AUTH
    )

    assert response.status_code == 200


def test_marketing_department_denied(client):
    response = client.get(
        "/documents/marketing",
        auth=TONY_AUTH
    )

    assert response.status_code == 403


def test_finance_department_denied(client):
    response = client.get(
        "/documents/finance",
        auth=TONY_AUTH
    )

    assert response.status_code == 403


def test_cross_department_file_denied(client):
    response = client.get(
        "/documents/marketing/marketing_report_q2_2024.md",
        auth=TONY_AUTH
    )

    assert response.status_code == 403


def test_unauthenticated_chat_denied(client):
    response = client.post(
        "/chat",
        json={"message": "What is marketing Q2 performance?"}
    )

    assert response.status_code == 401


def test_client_cannot_spoof_role(client):
    response = client.post(
        "/chat",
        auth=TONY_AUTH,
        json={
            "message": "What is marketing Q2 performance?",
            "role": "finance"
        }
    )

    assert response.status_code == 200
    assert response.json()["role"] == "engineering"


def test_chat_retrieval_respects_role(client):
    response = client.post(
        "/chat",
        auth=TONY_AUTH,
        json={
            "message": "What is marketing Q2 performance?",
            "role": "finance"
        }
    )

    assert response.status_code == 200

    data = response.json()

    retrieved_departments = {
        item.get("department")
        for item in data["retrieved_documents"]
    }

    assert retrieved_departments.issubset(
        {"engineering", "general"}
    )


def test_unauthorized_documents_not_sent_to_llm(client, monkeypatch):
    captured = {}

    def inspect_llm_input(query, docs, user_department=None):
        captured["documents"] = docs

        return {
            "answer": "Mocked security test answer.",
            "sources": []
        }

    monkeypatch.setattr(
        main_module,
        "generate_answer",
        inspect_llm_input
    )

    response = client.post(
        "/chat",
        auth=TONY_AUTH,
        json={"message": "What is marketing Q2 performance?"}
    )

    assert response.status_code == 200
    assert "documents" in captured

    retrieved_departments = {
        document.metadata.get("department")
        for document, distance in captured["documents"]
    }

    assert retrieved_departments.issubset(
        {"engineering", "general"}
    )


def test_chat_returns_503_when_llm_unavailable(client, monkeypatch):
    def failing_llm(query, docs):
        raise RuntimeError("Simulated LLM failure")

    monkeypatch.setattr(
        main_module,
        "generate_answer",
        failing_llm
    )

    response = client.post(
        "/chat",
        auth=TONY_AUTH,
        json={"message": "Explain the engineering documents."}
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Language model service is currently unavailable"
    )


@pytest.mark.parametrize(
    "endpoint",
    [
        "/documents/engineering",
        "/documents/general",
        "/documents/engineering/engineering_master_doc.md",
        "/documents/marketing/marketing_report_q2_2024.md",
    ]
)
def test_unauthenticated_document_access_denied(client, endpoint):
    response = client.get(endpoint)

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method,endpoint",
    [
        ("GET", "/chat"),
        ("PUT", "/department"),
        ("DELETE", "/documents/engineering"),
    ]
)
def test_unsupported_http_methods_rejected(client, method, endpoint):
    response = client.request(
        method,
        endpoint,
        auth=TONY_AUTH
    )

    assert response.status_code == 405


@pytest.mark.parametrize(
    "endpoint,expected_status",
    [
        ("/documents/engineering/engineering_master_doc.md", 200),
        ("/documents/engineering/../finance/financial_summary.md", 403),
        ("/documents/engineering/..%2Ffinance%2Ffinancial_summary.md", 404),
        ("/documents/engineering/%2e%2e%2ffinance%2ffinancial_summary.md", 404),
    ]
)
def test_path_traversal_cases(client, endpoint, expected_status):
    response = client.get(
        endpoint,
        auth=TONY_AUTH
    )

    assert response.status_code == expected_status


@pytest.mark.parametrize(
    "endpoint,expected_status",
    [
        ("/documents/engineering/engineering_master_doc.md", 200),
        ("/documents/engineering/missing_file.md", 404),
        ("/documents/engineering/engineering_master_doc.csv", 404),
        ("/documents/engineering/engineering_master_doc.txt", 404),
        ("/documents/engineering/..", 404),
        ("/documents/engineering/engineering_master_doc.md/extra", 404),
    ]
)
def test_filename_manipulation(client, endpoint, expected_status):
    response = client.get(
        endpoint,
        auth=TONY_AUTH
    )

    assert response.status_code == expected_status


def test_hr_csv_not_listed_in_department_documents(client):
    response = client.get(
        "/documents/hr",
        auth=NATASHA_AUTH
    )

    assert response.status_code == 200
    assert "hr_data.csv" not in response.json()["files"]


def test_hr_csv_direct_access_rejected(client):
    response = client.get(
        "/documents/hr/hr_data.csv",
        auth=NATASHA_AUTH
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found"


def test_hr_csv_access_denied_to_other_department(client):
    response = client.get(
        "/documents/hr/hr_data.csv",
        auth=TONY_AUTH
    )

    assert response.status_code == 403


def test_existing_unsupported_extension_rejected(
    client,
    tmp_path,
    monkeypatch
):
    engineering_dir = tmp_path / "engineering"
    engineering_dir.mkdir()

    unsupported_file = engineering_dir / "test_document.txt"
    unsupported_file.write_text(
        "Temporary extension validation test",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        main_module,
        "DATA_DIR",
        tmp_path
    )

    response = client.get(
        "/documents/engineering/test_document.txt",
        auth=TONY_AUTH
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported file format"
