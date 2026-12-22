
from app.rag_service import retrieve_documents

def main():

    print("Empty query test:")

    try:
        retrieve_documents("engineering", "")
        print("FAIL: Empty query was accepted")

    except ValueError as e:
        print("PASS:", e)

    print("\nWhitespace query test:")

    try:
        retrieve_documents("engineering", "   ")
        print("FAIL: Whitespace query was accepted")

    except ValueError as e:
        print("PASS:", e)


if __name__ == "__main__":
    main()
