
import logging
import hmac
import os
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.rag_service import retrieve_documents
from app.llm_service import generate_answer


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Secure Enterprise Document Assistant",
    description="RAG application with Role-Based Access Control",
    version="2.0.0"
)

security = HTTPBasic()


# --------------------------------------------------
# REQUEST MODEL
# --------------------------------------------------

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)


# --------------------------------------------------
# USER DATABASE
# DEMO ACCOUNTS - PASSWORDS FROM ENVIRONMENT
# --------------------------------------------------

users_db: Dict[str, Dict[str, str]] = {

    # Engineering Team
    "Tony": {
        "password": os.getenv("DEMO_TONY_PASSWORD", ""),
        "role": "engineering"
    },

    "Peter": {
        "password": os.getenv("DEMO_PETER_PASSWORD", ""),
        "role": "engineering"
    },

    # Marketing Team
    "Bruce": {
        "password": os.getenv("DEMO_BRUCE_PASSWORD", ""),
        "role": "marketing"
    },

    "Sid": {
        "password": os.getenv("DEMO_SID_PASSWORD", ""),
        "role": "marketing"
    },

    # Finance Team
    "Sam": {
        "password": os.getenv("DEMO_SAM_PASSWORD", ""),
        "role": "finance"
    },

    # HR Team
    "Natasha": {
        "password": os.getenv("DEMO_NATASHA_PASSWORD", ""),
        "role": "hr"
    },

    # C-Level Executives
    "CEO": {
        "password": os.getenv("DEMO_CEO_PASSWORD", ""),
        "role": "c_level"
    },

    # Employee Level
    "Employee": {
        "password": os.getenv("DEMO_EMPLOYEE_PASSWORD", ""),
        "role": "employee"
    }
}


# --------------------------------------------------
# DEPARTMENT CONFIGURATION
# --------------------------------------------------

DATA_DIR = (
    Path(__file__).resolve().parent.parent
    / "resources"
    / "data"
)

ALLOWED_DEPARTMENTS = {
    "engineering",
    "finance",
    "marketing",
    "hr",
    "general"
}

DEPARTMENT_ROLES = {
    "engineering",
    "finance",
    "marketing",
    "hr"
}

ALL_ROLES = DEPARTMENT_ROLES | {
    "c_level",
    "employee"
}


# --------------------------------------------------
# ROLE-BASED ACCESS CONTROL
# --------------------------------------------------

def can_access_department(user_role, department):

    if not isinstance(user_role, str):
        return False

    if not isinstance(department, str):
        return False

    role = user_role.strip().lower()
    department = department.strip().lower()

    if role not in ALL_ROLES:
        return False

    if department not in ALLOWED_DEPARTMENTS:
        return False

    # C-Level: Access to all indexed departments
    if role == "c_level":
        return True

    # Employee: General information only
    if role == "employee":
        return department == "general"

    # Department users: Own department + General
    return department in (role, "general")


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def authenticate(
    credentials: HTTPBasicCredentials = Depends(security)
):

    username = credentials.username
    password = credentials.password

    user = users_db.get(username)

    if (
        not user
        or not user["password"]
        or not hmac.compare_digest(
            password,
            user["password"]
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Basic"}
        )

    return {
        "username": username,
        "role": user["role"]
    }


# --------------------------------------------------
# LOGIN ENDPOINT
# --------------------------------------------------

@app.get("/login")
def login(user=Depends(authenticate)):

    return {
        "message": f"Welcome {user['username']}!",
        "username": user["username"],
        "role": user["role"]
    }


# --------------------------------------------------
# PROTECTED TEST ENDPOINT
# --------------------------------------------------

@app.get("/test")
def test(user=Depends(authenticate)):

    return {
        "message": (
            f"Hello {user['username']}! "
            "You can now chat."
        ),
        "username": user["username"],
        "role": user["role"]
    }


# --------------------------------------------------
# DEPARTMENT ACCESS ENDPOINT
# --------------------------------------------------

@app.get("/department")
def department_data(user=Depends(authenticate)):

    role = user["role"]

    if role == "c_level":

        accessible_departments = sorted(
            ALLOWED_DEPARTMENTS
        )

    elif role == "employee":

        accessible_departments = ["general"]

    else:

        accessible_departments = [
            role,
            "general"
        ]

    return {
        "username": user["username"],
        "role": role,
        "accessible_departments": accessible_departments,
        "message": "Your department access permissions."
    }


# --------------------------------------------------
# LIST DEPARTMENT DOCUMENTS
# --------------------------------------------------

@app.get("/documents/{department}")
def get_department_documents(
    department: str,
    user=Depends(authenticate)
):

    department = department.strip().lower()

    if department not in ALLOWED_DEPARTMENTS:

        raise HTTPException(
            status_code=404,
            detail="Department not found"
        )

    if not can_access_department(
        user["role"],
        department
    ):

        raise HTTPException(
            status_code=403,
            detail="Access denied to this department"
        )

    department_path = DATA_DIR / department

    if not department_path.is_dir():

        raise HTTPException(
            status_code=404,
            detail="Department directory not found"
        )

    files = [
        file.name
        for file in department_path.iterdir()
        if (
            file.is_file()
            and not file.is_symlink()
            and file.suffix.lower() == ".md"
        )
    ]

    return {
        "username": user["username"],
        "role": user["role"],
        "department": department,
        "files": sorted(files)
    }


# --------------------------------------------------
# READ DEPARTMENT DOCUMENT
# --------------------------------------------------

@app.get("/documents/{department}/{filename}")
def read_department_document(
    department: str,
    filename: str,
    user=Depends(authenticate)
):

    department = department.strip().lower()

    if department not in ALLOWED_DEPARTMENTS:

        raise HTTPException(
            status_code=404,
            detail="Department not found"
        )

    if not can_access_department(
        user["role"],
        department
    ):

        raise HTTPException(
            status_code=403,
            detail="Access denied to this department"
        )

    department_path = (
        DATA_DIR / department
    ).resolve()

    requested_file = department_path / filename

    # Reject symbolic links
    if requested_file.is_symlink():

        raise HTTPException(
            status_code=400,
            detail="Invalid file path"
        )

    file_path = requested_file.resolve()

    # Prevent path traversal
    if file_path.parent != department_path:

        raise HTTPException(
            status_code=400,
            detail="Invalid file path"
        )

    if not file_path.is_file():

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    if file_path.suffix.lower() != ".md":

        raise HTTPException(
            status_code=400,
            detail="Unsupported file format"
        )

    content = file_path.read_text(
        encoding="utf-8"
    )

    return {
        "username": user["username"],
        "role": user["role"],
        "department": department,
        "filename": filename,
        "content": content
    }


# --------------------------------------------------
# CHAT ENDPOINT WITH RBAC + RAG + LLM
# --------------------------------------------------

@app.post("/chat")
def query(
    request: ChatRequest,
    user=Depends(authenticate)
):

    message = request.message.strip()

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    role = user["role"]

    # --------------------------------------------------
    # STEP 1: PREPARE RETRIEVAL QUERY
    # --------------------------------------------------

    relative_terms = (
        "my department",
        "our department",
        "my team",
        "our team"
    )

    retrieval_query = message

    if any(
        term in message.lower()
        for term in relative_terms
    ):

        if role in DEPARTMENT_ROLES:

            retrieval_query = (
                f"{role} department {message}"
            )

        elif role == "employee":

            retrieval_query = (
                f"general company information {message}"
            )

        elif role == "c_level":

            retrieval_query = (
                f"company-wide information {message}"
            )

    # --------------------------------------------------
    # STEP 2: RETRIEVE AUTHORIZED DOCUMENTS
    # --------------------------------------------------

    try:

        results = retrieve_documents(
            user_role=role,
            query=retrieval_query,
            k=5
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception:

        logger.exception(
            "Document retrieval failed"
        )

        raise HTTPException(
            status_code=503,
            detail="Document retrieval service is unavailable"
        )

    # --------------------------------------------------
    # STEP 3: PREPARE RETRIEVAL EVIDENCE
    # --------------------------------------------------

    retrieved_documents = []

    for rank, (document, distance) in enumerate(
        results,
        start=1
    ):

        retrieved_documents.append({

            "rank": rank,

            "department": document.metadata.get(
                "department"
            ),

            "filename": document.metadata.get(
                "filename"
            ),

            "distance": round(
                float(distance),
                4
            ),

            "content": document.page_content

        })

    # --------------------------------------------------
    # STEP 4: GENERATE ANSWER
    # --------------------------------------------------

    try:

        llm_result = generate_answer(
            message,
            results,
            user_department=role
        )

    except Exception:

        logger.exception(
            "LLM answer generation failed"
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Language model service is currently unavailable"
            )
        )

    # --------------------------------------------------
    # STEP 5: RETURN RESPONSE
    # --------------------------------------------------

    return {

        "username": user["username"],

        "role": role,

        "query": message,

        "answer": llm_result["answer"],

        "sources": llm_result["sources"],

        "retrieved_count": len(
            retrieved_documents
        ),

        "retrieved_documents": retrieved_documents

    }
