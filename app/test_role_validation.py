
from app.rag_service import get_department_filter

# Valid role: uppercase should also work
print("Valid role test:")
print(get_department_filter("ENGINEERING"))

# Invalid role: should raise ValueError
print("\nInvalid role test:")

try:
    get_department_filter("admin")
    print("FAIL: Invalid role was accepted")
except ValueError as error:
    print("PASS: Invalid role blocked")
    print("Message:", error)
