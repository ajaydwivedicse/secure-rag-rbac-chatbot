
from app.rag_service import retrieve_documents

def main():

    test_users = [
        ("Tony", "engineering"),
        ("Bruce", "marketing"),
        ("Sam", "finance")
    ]

    query = "What was the customer acquisition performance in Q2 2024?"

    for username, role in test_users:

        print("\n" + "=" * 55)
        print(f"User: {username}")
        print(f"Role: {role}")

        results = retrieve_documents(role, query, k=5)

        for rank, (document, distance) in enumerate(results, start=1):
            print("-" * 45)
            print(f"Rank: {rank}")
            print(f"Department: {document.metadata.get('department')}")
            print(f"Filename: {document.metadata.get('filename')}")
            print(f"Distance: {distance:.4f}")


if __name__ == "__main__":
    main()
