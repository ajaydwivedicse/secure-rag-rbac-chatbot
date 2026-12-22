
from types import SimpleNamespace

import pytest

from app import llm_service


def make_document(department, filename, content):
    return SimpleNamespace(
        metadata={
            "department": department,
            "filename": filename
        },
        page_content=content
    )


def test_empty_retrieval_returns_fallback(monkeypatch):
    def unexpected_llm_call():
        raise AssertionError("LLM should not be called")

    monkeypatch.setattr(
        llm_service,
        "get_llm",
        unexpected_llm_call
    )

    result = llm_service.generate_answer(
        "Unknown topic",
        []
    )

    assert result["answer"] == (
        "I could not find relevant information in the "
        "documents you are authorized to access."
    )
    assert result["sources"] == []


@pytest.mark.parametrize(
    "query",
    ["", "   ", "\t", "\n", None, 123]
)
def test_invalid_query_rejected(query):
    with pytest.raises(ValueError, match="Query cannot be empty"):
        llm_service.generate_answer(query, [])


def test_duplicate_sources_are_removed(monkeypatch):
    documents = [
        (
            make_document(
                "engineering",
                "engineering_master_doc.md",
                "Engineering content part one"
            ),
            0.5
        ),
        (
            make_document(
                "engineering",
                "engineering_master_doc.md",
                "Engineering content part two"
            ),
            0.7
        ),
        (
            make_document(
                "general",
                "employee_handbook.md",
                "General company information"
            ),
            0.8
        )
    ]

    captured_prompt = {}

    class FakeLLM:
        def invoke(self, prompt):
            captured_prompt["value"] = prompt
            return SimpleNamespace(
                content="Mocked generated answer"
            )

    monkeypatch.setattr(
        llm_service,
        "get_llm",
        lambda: FakeLLM()
    )

    result = llm_service.generate_answer(
        "Explain engineering responsibilities",
        documents
    )

    assert result["answer"] == "Mocked generated answer"

    assert result["sources"] == [
        {
            "department": "engineering",
            "filename": "engineering_master_doc.md"
        },
        {
            "department": "general",
            "filename": "employee_handbook.md"
        }
    ]

    assert "Engineering content part one" in captured_prompt["value"]
    assert "Engineering content part two" in captured_prompt["value"]
    assert "General company information" in captured_prompt["value"]
    assert "Explain engineering responsibilities" in captured_prompt["value"]


def test_llm_failure_propagates(monkeypatch):
    class FailingLLM:
        def invoke(self, prompt):
            raise RuntimeError("Simulated Groq API failure")

    monkeypatch.setattr(
        llm_service,
        "get_llm",
        lambda: FailingLLM()
    )

    document = make_document(
        "engineering",
        "engineering_master_doc.md",
        "Engineering content"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated Groq API failure"
    ):
        llm_service.generate_answer(
            "Explain engineering responsibilities",
            [(document, 0.5)]
        )

def test_html_line_breaks_are_converted_to_newlines(monkeypatch):
    class FakeLLM:
        def invoke(self, prompt):
            return SimpleNamespace(
                content="First line<br>Second line<br/>Third line<br />Fourth line"
            )

    monkeypatch.setattr(
        llm_service,
        "get_llm",
        lambda: FakeLLM()
    )

    document = make_document(
        "engineering",
        "engineering_master_doc.md",
        "Engineering content"
    )

    result = llm_service.generate_answer(
        "Explain engineering responsibilities",
        [(document, 0.5)]
    )

    assert result["answer"] == (
        "First line\n"
        "Second line\n"
        "Third line\n"
        "Fourth line"
    )

    assert "<br" not in result["answer"].lower()
