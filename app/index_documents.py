
from pathlib import Path
import hashlib

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings


# Project paths
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "resources" / "data"
VECTOR_DB_DIR = ROOT_DIR / "chroma_db"

# ChromaDB collection
COLLECTION_NAME = "department_documents"

# Embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Departments included in this experiment
ALLOWED_DEPARTMENTS = {
    "engineering",
    "finance",
    "general",
    "marketing",
    "hr",
}

# Text chunking configuration
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=120,
    separators=["\n\n", "\n", ". ", " ", ""]
)


def load_documents():
    documents = []
    ids = []

    print("Starting document loading...")

    for file_path in sorted(DATA_DIR.rglob("*.md")):

        department = file_path.parent.name.lower()

        if department not in ALLOWED_DEPARTMENTS:
            continue

        text = file_path.read_text(encoding="utf-8")
        chunks = text_splitter.split_text(text)

        source = file_path.relative_to(DATA_DIR).as_posix()

        for index, chunk in enumerate(chunks):

            document = Document(
                page_content=chunk,
                metadata={
                    "department": department,
                    "filename": file_path.name,
                    "source": source,
                    "chunk_index": index,
                }
            )

            documents.append(document)

            # Stable unique ID
            unique_text = f"{source}|{index}|{chunk}"

            chunk_id = hashlib.sha256(
                unique_text.encode("utf-8")
            ).hexdigest()

            ids.append(chunk_id)

        print(
            f"Loaded: {file_path.name} "
            f"({department}) - {len(chunks)} chunks"
        )

    if not documents:
        raise RuntimeError("No Markdown documents found. Indexing aborted.")

    if len(ids) != len(set(ids)):
        raise RuntimeError("Duplicate chunk IDs found. Indexing aborted.")

    return documents, ids


def main():

    # Step 1: Load all documents
    documents, ids = load_documents()

    print(f"\nTotal chunks to index: {len(documents)}")

    # Step 2: Load embedding model
    print("\nLoading embedding model...")

    embeddings = HuggingFaceEmbeddings(
        model_name=MODEL_NAME
    )

    # Step 3: Connect to ChromaDB
    print("\nConnecting to ChromaDB...")

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(VECTOR_DB_DIR),
    )

    # Step 4: Delete old collection
    print("\nDeleting old collection...")

    vector_store.delete_collection()

    # Step 5: Create fresh collection
    print("Creating fresh collection...")

    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(VECTOR_DB_DIR),
    )

    # Step 6: Add fresh documents
    print("Adding documents to vector database...")

    vector_store.add_documents(
        documents=documents,
        ids=ids
    )

    # Step 7: Verify indexing
    print("\nVerifying indexed documents...")

    stored_data = vector_store.get()

    stored_count = len(stored_data["ids"])
    expected_count = len(documents)

    if stored_count != expected_count:
        raise RuntimeError(
            f"Index verification failed! "
            f"Expected {expected_count}, found {stored_count}."
        )

    # Step 8: Department-wise chunk count
    department_counts = {}

    for metadata in stored_data["metadatas"]:
        department = metadata["department"]

        department_counts[department] = (
            department_counts.get(department, 0) + 1
        )

    print("\nIndexing completed successfully!")
    print("--------------------------------")

    print("Expected chunks:", expected_count)
    print("Stored chunks:", stored_count)

    print("\nDepartment-wise chunk count:")

    for department, count in sorted(department_counts.items()):
        print(f"{department}: {count}")

    print("\nVector database location:", VECTOR_DB_DIR)


if __name__ == "__main__":
    main()
