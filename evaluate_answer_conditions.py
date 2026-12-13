import json
import re
from pathlib import Path
from html.parser import HTMLParser

from src.retrieval.tfidf_retriever import TfidfRetriever


BASE_DIR = Path(__file__).resolve().parent
QA_FILE = BASE_DIR / "data" / "qa_dataset.json"

# starting with clean reports 
CONDITIONS = {
    "Clean": (BASE_DIR / "extracted_clean", ""),
    "Character": (BASE_DIR / "data" / "corrupted", "_corrupted"),
    "Numeric": (BASE_DIR / "data" / "numeric_corrupted", "_numeric"),
    "Structural": (BASE_DIR / "data" / "structural_corrupted", "_structural"),
}

FIELDS = [
    "value",
    "unit",
    "reference_range",
    "abnormal_flag",
]


def normalize(value):
    return re.sub(r"\s+", " ", str(value)).strip().lower()


class TableParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.rows = []
        self.current_row = None
        self.current_cell = None
        self.in_cell = False

    def handle_starttag(self, tag, attrs):

        if tag == "tr":
            self.current_row = []

        elif tag in ("td", "th") and self.current_row is not None:
            self.current_cell = []
            self.in_cell = True

    def handle_data(self, data):

        if self.in_cell and self.current_cell is not None:
            self.current_cell.append(data)

    def handle_endtag(self, tag):

        if tag in ("td", "th") and self.in_cell:

            self.current_row.append(
                " ".join(self.current_cell).strip()
            )

            self.current_cell = None
            self.in_cell = False

        elif tag == "tr" and self.current_row is not None:

            if self.current_row:
                self.rows.append(self.current_row)

            self.current_row = None


def extract_rows(text):

    parser = TableParser()
    parser.feed(text)

    rows = []

    for row in parser.rows:

        if len(row) < 5:
            continue

        if normalize(row[0]) == "test name":
            continue

        rows.append({
            "test_name": row[0],
            "value": row[1],
            "unit": row[2],
            "reference_range": row[3],
            "abnormal_flag": row[4],
        })

    return rows


def original_report_id(retrieved_id, suffix):

    if suffix and retrieved_id.endswith(suffix):
        return retrieved_id[:-len(suffix)]

    return retrieved_id


def evaluate_condition(name, report_dir, suffix, questions):

    retriever = TfidfRetriever(report_dir=report_dir)
    retriever.load_documents()

    documents = dict(
        zip(retriever.document_ids, retriever.documents)
    )

    metrics = {
        field: {"correct": 0, "total": 0}
        for field in FIELDS
    }

    report_hits = 0
    exact_answers = 0
    strict_correct = 0
    missing_test_rows = 0
    details = []

    for item in questions:

        expected_report = item["report_id"]
        expected_test = normalize(item["test_name"])
        field = item["field"]
        ground_truth = item["ground_truth"]

        if field not in FIELDS:
            raise ValueError(f"Unknown QA field: {field}")

        metrics[field]["total"] += 1

        retrieved = retriever.retrieve(
            item["question"],
            top_k=1
        )

        if not retrieved:

            missing_test_rows += 1

            details.append({
                "question_id": item["question_id"],
                "status": "no_retrieval",
                "correct": False,
            })

            continue

        result = retrieved[0]
        retrieved_id = result["report_id"]

        retrieved_original_id = original_report_id(
            retrieved_id,
            suffix
        )

        report_correct = (
            retrieved_original_id == expected_report
        )

        if report_correct:
            report_hits += 1

        # Use the retrieved document, never the expected report directly.
        source_text = documents[retrieved_id]

        rows = extract_rows(source_text)

        matching_rows = [
            row for row in rows
            if normalize(row["test_name"]) == expected_test
        ]

        if not matching_rows:

            missing_test_rows += 1

            details.append({
                "question_id": item["question_id"],
                "expected_report": expected_report,
                "retrieved_report": retrieved_original_id,
                "report_correct": report_correct,
                "test_name": item["test_name"],
                "field": field,
                "ground_truth": ground_truth,
                "predicted": None,
                "correct": False,
                "status": "missing_test",
            })

            continue

        predicted = matching_rows[0][field]

        is_correct = (
            normalize(predicted) == normalize(ground_truth)
        )

        if is_correct:
            metrics[field]["correct"] += 1
            exact_answers += 1

        if report_correct and is_correct:
            strict_correct += 1

        details.append({
            "question_id": item["question_id"],
            "expected_report": expected_report,
            "retrieved_report": retrieved_original_id,
            "report_correct": report_correct,
            "test_name": item["test_name"],
            "field": field,
            "ground_truth": ground_truth,
            "predicted": predicted,
            "correct": is_correct,
            "status": "evaluated",
        })

    total = len(questions)

    field_results = {}

    for field, counts in metrics.items():

        field_results[field] = {
            "correct": counts["correct"],
            "total": counts["total"],
            "accuracy": round(
                counts["correct"] / counts["total"] * 100,
                2
            ) if counts["total"] else None,
        }

    return {
        "condition": name,
        "total_questions": total,

        "report_retrieval_recall_at_1": round(
            report_hits / total * 100,
            2
        ) if total else 0,

        "end_to_end_answer_accuracy": round(
            exact_answers / total * 100,
            2
        ) if total else 0,

        "right_report_and_answer": round(
            strict_correct / total * 100,
            2
        ) if total else 0,

        "wrong_answer_despite_right_report":
            f"{report_hits - strict_correct} of {report_hits}",

        "missing_test_rows": missing_test_rows,

        "field_results": field_results,

        "details": details,
    }


def main():

    with open(QA_FILE, "r", encoding="utf-8") as file:
        questions = json.load(file)

    if not questions:
        raise ValueError("QA dataset is empty.")

    all_results = []

    print("=" * 65)
    print("END-TO-END EVALUATION")
    print("=" * 65)

    for name, (report_dir, suffix) in CONDITIONS.items():

        print(f"\nEvaluating: {name}")

        result = evaluate_condition(
            name,
            report_dir,
            suffix,
            questions
        )

        all_results.append(result)

        print(
            f"Report Recall@1: "
            f"{result['report_retrieval_recall_at_1']}%"
        )

        print(
            f"End-to-end answer accuracy: "
            f"{result['end_to_end_answer_accuracy']}%"
        )

        print(
            f"Right report AND right answer: "
            f"{result['right_report_and_answer']}%"
        )

        print(
            f"Wrong answer despite right report: "
            f"{result['wrong_answer_despite_right_report']}"
        )

        print(
            f"Missing test rows: "
            f"{result['missing_test_rows']}"
        )

        for field, values in result["field_results"].items():

            print(
                f"{field}: "
                f"{values['accuracy']}% "
                f"({values['correct']}/{values['total']})"
            )

    output_file = BASE_DIR / "end_to_end_results.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(all_results, file, indent=4)

    print("\n" + "=" * 65)
    print("Results saved to:", output_file)
    print("=" * 65)


if __name__ == "__main__":
    main()
