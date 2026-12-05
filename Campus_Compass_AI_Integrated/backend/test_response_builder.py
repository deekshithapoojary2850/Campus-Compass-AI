
from response_builder import build_response


def run_test(name, question, snippet, expected_status, expected_text=None):

    result = build_response({
        "status": "found",
        "question": question,
        "sources": [{
            "document": "Student_Handbook.pdf",
            "page": 2,
            "snippet": snippet,
            "score": 0.85
        }]
    })

    passed = result["status"] == expected_status

    if expected_text:
        passed = passed and expected_text.lower() in result["answer"].lower()

    print(f"\nTest: {name}")
    print("Status:", result["status"])
    print("Answer:", result["answer"])
    print("Result:", "PASS" if passed else "FAIL")

    return passed


tests = []

tests.append(run_test(
    "Attendance answer",
    "What is the minimum attendance requirement?",
    "Students must maintain a minimum attendance of 75 percent in each course.",
    "found",
    "75 percent"
))

tests.append(run_test(
    "Bus fee answer",
    "What is the college bus fee?",
    "This sample handbook does not specify a bus fee. Students should consult the official transport office for current fee information.",
    "found",
    "does not specify a bus fee"
))

tests.append(run_test(
    "Missing evidence",
    "What is the college library membership fee?",
    "Students must maintain a minimum attendance of 75 percent in each course.",
    "not_found"
))

print("\n----------------------------")
print(f"Passed: {sum(tests)}/{len(tests)}")
print("----------------------------")

if not all(tests):
    raise SystemExit("Some tests failed.")
