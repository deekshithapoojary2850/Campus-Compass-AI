"""Small labelled-set evaluator for retrieval tests."""


def evaluate_retrieval(retriever, test_cases, top_k=3):
    total = len(test_cases)
    passed = 0
    rows = []

    for case in test_cases:
        question = case.get("question", "")
        expected_status = case.get("expected_status", "not_found")
        expected_ids = case.get("relevant_chunk_ids", [])

        result = retriever.answer_question(question, top_k=top_k)
        retrieved = retriever.retrieve_chunks(question, top_k=top_k)
        retrieved_ids = [item.get("chunk_id") for item in retrieved]

        status_ok = result["status"] == expected_status
        source_ok = (
            not expected_ids
            or any(chunk_id in retrieved_ids for chunk_id in expected_ids)
        )
        ok = status_ok and source_ok
        passed += int(ok)

        rows.append({
            "question": question,
            "expected_status": expected_status,
            "actual_status": result["status"],
            "retrieved_chunk_ids": retrieved_ids,
            "passed": ok
        })

    accuracy = (passed / total * 100) if total else 0.0
    report = {
        "total": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy": round(accuracy, 2),
        "details": rows
    }

    print("\n===== CAMPUS COMPASS RETRIEVAL EVALUATION =====")
    for row in rows:
        print(f'\nQuestion: {row["question"] or "[empty]"}')
        print(f'Expected: {row["expected_status"]} | Actual: {row["actual_status"]}')
        print(f'Retrieved chunk IDs: {row["retrieved_chunk_ids"]}')
        print("PASS" if row["passed"] else "FAIL")
    print(f'\nPassed: {passed}/{total} | Accuracy: {accuracy:.2f}%')
    return report
