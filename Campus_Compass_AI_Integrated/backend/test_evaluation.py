"""Run with: python test_evaluation.py"""
from retrieval import CampusRetriever
from evaluation import evaluate_retrieval

chunks = [
    {"chunk_id": 1, "document": "Student_Handbook.pdf", "page": 12,
     "text": "Students must maintain a minimum attendance of 75 percent."},
    {"chunk_id": 2, "document": "Exam_Guidelines.pdf", "page": 5,
     "text": "Students must complete examination registration before the deadline."},
    {"chunk_id": 3, "document": "Placement_Guidelines.pdf", "page": 8,
     "text": "Students must submit their resume before placement interviews."},
    {"chunk_id": 4, "document": "Academic_Calendar.pdf", "page": 3,
     "text": "The academic calendar contains semester dates and examination schedules."},
]
retriever = CampusRetriever(threshold=0.12)
retriever.index_documents(chunks)

cases = [
    {"question": "What is the minimum attendance?", "expected_status": "found",
     "relevant_chunk_ids": [1]},
    {"question": "When should students register for exams?", "expected_status": "found",
     "relevant_chunk_ids": [2]},
    {"question": "What should I submit before placement interviews?", "expected_status": "found",
     "relevant_chunk_ids": [3]},
    {"question": "Where can I find semester dates?", "expected_status": "found",
     "relevant_chunk_ids": [4]},
    {"question": "What is the college bus fee?", "expected_status": "not_found",
     "relevant_chunk_ids": []},
]
evaluate_retrieval(retriever, cases, top_k=3)
