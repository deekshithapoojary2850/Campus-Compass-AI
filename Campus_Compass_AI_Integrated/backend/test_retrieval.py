"""Run with: python test_retrieval.py"""
from retrieval import CampusRetriever

chunks = [
    {"chunk_id": 1, "document": "Student_Handbook.pdf", "page": 12,
     "text": "Students must maintain a minimum attendance of 75 percent to be eligible for examinations."},
    {"chunk_id": 2, "document": "Exam_Guidelines.pdf", "page": 5,
     "text": "Students must complete examination registration before the announced deadline."},
    {"chunk_id": 3, "document": "Placement_Guidelines.pdf", "page": 8,
     "text": "Students must submit their updated resume before attending placement interviews."},
    {"chunk_id": 4, "document": "Academic_Calendar.pdf", "page": 3,
     "text": "The academic calendar contains semester start dates, examination schedules and holidays."},
]

retriever = CampusRetriever(threshold=0.12)
print("Indexed chunks:", retriever.index_documents(chunks))

tests = [
    ("What is the minimum attendance?", "found"),
    ("When should students register for exams?", "found"),
    ("What should I submit before placement interviews?", "found"),
    ("Where can I find semester dates?", "found"),
    ("What is the college bus fee?", "not_found"),
    ("", "not_found"),
]

passed = 0
for question, expected in tests:
    result = retriever.answer_question(question)
    ok = result["status"] == expected
    passed += int(ok)
    print("\nQuestion:", question or "[empty]")
    print("Expected:", expected, "| Actual:", result["status"])
    print("PASS" if ok else "FAIL")
    for source in result["sources"]:
        print(f'  {source["document"]}, page {source["page"]}, score {source["score"]}')
        print(" ", source["snippet"])

print(f"\nSummary: {passed}/{len(tests)} tests passed.")
