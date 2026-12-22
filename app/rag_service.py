
from pathlib import Path

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

ROOT_DIR = Path(__file__).resolve().parent.parent
VECTOR_DB_DIR = ROOT_DIR / "chroma_db"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

ALLOWED_USER_ROLES = {
    "engineering",
    "marketing",
    "finance",
    "hr",
    "c_level",
    "employee",
}

ALL_DEPARTMENTS = [
    "engineering",
    "marketing",
    "finance",
    "hr",
    "general",
]

_embeddings = None
_vector_store = None


def get_vector_store():
    global _embeddings, _vector_store

    if _vector_store is None:
        _embeddings = HuggingFaceEmbeddings(
            model_name=MODEL_NAME
        )

        _vector_store = Chroma(
            collection_name="department_documents",
            embedding_function=_embeddings,
            persist_directory=str(VECTOR_DB_DIR)
        )

    return _vector_store


def get_department_filter(user_role):

    if not isinstance(user_role, str):
        raise ValueError("User department must be a string")

    role = user_role.strip().lower()

    if role not in ALLOWED_USER_ROLES:
        raise ValueError("Invalid user department")

    # C-Level: Full access to all indexed departments
    if role == "c_level":
        return {
            "$in": ALL_DEPARTMENTS
        } if False else {
            "$or": [
                {"department": "engineering"},
                {"department": "marketing"},
                {"department": "finance"},
                {"department": "hr"},
                {"department": "general"},
            ]
        }

    # Employee: General documents only
    if role == "employee":
        return {
            "department": "general"
        }

    # Department users: Own department + General
    return {
        "$or": [
            {"department": role},
            {"department": "general"}
        ]
    }


def retrieve_documents(user_role, query, k=5):

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty")

    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer")

    department_filter = get_department_filter(user_role)
    vector_store = get_vector_store()

    results = vector_store.similarity_search_with_score(
        query.strip(),
        k=k,
        filter=department_filter
    )

    return results
