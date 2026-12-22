
import pytest

from app.rag_service import (
    get_department_filter,
    retrieve_documents,
)


@pytest.mark.parametrize(
    "role, expected",
    [
        ("engineering", "engineering"),
        ("ENGINEERING", "engineering"),
        ("Engineering", "engineering"),
        (" engineering ", "engineering"),
        ("marketing", "marketing"),
        ("finance", "finance"),
        ("hr", "hr"),
    ],
)
def test_valid_roles(role, expected):
    result = get_department_filter(role)

    assert result == {
        "$or": [
            {"department": expected},
            {"department": "general"},
        ]
    }


@pytest.mark.parametrize(
    "role",
    ["admin", "", "   ", None, 123],
)
def test_invalid_roles_rejected(role):
    with pytest.raises(ValueError):
        get_department_filter(role)


@pytest.mark.parametrize(
    "query",
    ["", "   ", "\t", "\n", None, 123],
)
def test_invalid_queries_rejected(query, monkeypatch):

    def unexpected_store_call():
        pytest.fail("Vector store should not be initialized")

    monkeypatch.setattr(
        "app.rag_service.get_vector_store",
        unexpected_store_call,
    )

    with pytest.raises(ValueError, match="Query cannot be empty"):
        retrieve_documents("engineering", query)


@pytest.mark.parametrize(
    "role",
    ["admin", "", "   ", None, 123],
)
def test_invalid_retrieval_roles_rejected_before_store_init(
    role, monkeypatch
):
    def unexpected_store_call():
        pytest.fail("Vector store should not be initialized")

    monkeypatch.setattr(
        "app.rag_service.get_vector_store",
        unexpected_store_call,
    )

    with pytest.raises(ValueError):
        retrieve_documents(role, "test query")


@pytest.mark.parametrize(
    "k",
    [0, -1, -5, 1.5, "5", None, True, False],
)
def test_invalid_retrieval_count_rejected(k, monkeypatch):

    def unexpected_store_call():
        pytest.fail("Vector store should not be initialized")

    monkeypatch.setattr(
        "app.rag_service.get_vector_store",
        unexpected_store_call,
    )

    with pytest.raises(ValueError, match="k must be a positive integer"):
        retrieve_documents("engineering", "test query", k=k)
