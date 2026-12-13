
import json
import re
from pathlib import Path
from html.parser import HTMLParser

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLEAN_DIR = PROJECT_ROOT / "extracted_clean"
CORRUPTED_DIR = PROJECT_ROOT / "data" / "structural_corrupted"
OUTPUT_FILE = PROJECT_ROOT / "range_validation_results.json"

GROUND_TRUTH_FILES = [
    PROJECT_ROOT / "reports.json",
    PROJECT_ROOT / "reports_50_additional.json",
]


class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.current_row = []
        self.current_cell = None
        self.in_cell = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.current_row = []
        elif tag in ("td", "th"):
            self.current_cell = []
            self.in_cell = True

    def handle_data(self, data):
        if self.in_cell:
            self.current_cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.in_cell:
            self.current_row.append("".join(self.current_cell).strip())
            self.current_cell = None
            self.in_cell = False
        elif tag == "tr" and self.current_row:
            self.rows.append(self.current_row)


def load_ground_truth():
    reports = {}

    for file_path in GROUND_TRUTH_FILES:
        with open(file_path, encoding="utf-8") as f:
            data = json.load(f)

        for report in data:
            reports[report["report_id"]] = {
                test["test_name"]: test
                for test in report["tests"]
            }

    return reports


def parse_markdown_table(file_path):
    parser = TableParser()
    parser.feed(file_path.read_text(encoding="utf-8"))

    results = {}

    for row in parser.rows:
        if len(row) != 5:
            continue

        test_name, value, unit, reference_range, flag = row

        if test_name.lower() == "test name":
            continue

        results[test_name] = {
            "value": value,
            "unit": unit,
            "reference_range": reference_range,
            "abnormal_flag": flag,
        }

    return results


def numeric_value(value):
    match = re.search(
        r"-?\d+(?:\.\d+)?",
        str(value).replace(",", "")
    )

    if not match:
        return None

    return float(match.group())


def is_within_reference_range(value, reference_range):
    """
    Supports numeric ranges and common threshold formats.
    Returns None when the range cannot be interpreted.
    """
    number = numeric_value(value)

    if number is None:
        return None

    text = str(reference_range).strip().lower()
    text = text.replace(",", "")

    # Less than or equal
    match = re.search(
        r"(?:less than or equal to|at most|<=)\s*(-?\d+(?:\.\d+)?)",
        text
    )
    if match:
        return number <= float(match.group(1))

    # Greater than or equal
    match = re.search(
        r"(?:greater than or equal to|at least|>=)\s*(-?\d+(?:\.\d+)?)",
        text
    )
    if match:
        return number >= float(match.group(1))

    # Less than
    match = re.search(
        r"(?:less than|below|under)\s*(-?\d+(?:\.\d+)?)",
        text
    )
    if match:
        return number < float(match.group(1))

    # Greater than
    match = re.search(
        r"(?:greater than|above|over)\s*(-?\d+(?:\.\d+)?)",
        text
    )
    if match:
        return number > float(match.group(1))

    # Numeric range, e.g. 12.0-16.0
    match = re.search(
        r"(-?\d+(?:\.\d+)?)\s*[-–]\s*(-?\d+(?:\.\d+)?)",
        text
    )
    if match:
        lower = float(match.group(1))
        upper = float(match.group(2))
        return lower <= number <= upper

    return None


def evaluate_clean_baseline(ground_truth):
    """
    Clean documents contain no injected corruption.
    Every out-of-range value is therefore counted as a false positive
    relative to the injected-corruption detection task.
    """
    false_positives = 0
    true_negatives = 0
    skipped = 0

    for file_path in sorted(CLEAN_DIR.glob("*.md")):
        report_id = file_path.stem
        rows = parse_markdown_table(file_path)

        for test_name, row in rows.items():
            original = ground_truth.get(report_id, {}).get(test_name)

            if original is None:
                continue

            within_range = is_within_reference_range(
                row["value"],
                row["reference_range"]
            )

            if within_range is None:
                skipped += 1
            elif within_range:
                true_negatives += 1
            else:
                false_positives += 1

    total = true_negatives + false_positives

    print("\nCLEAN BASELINE")
    print("--------------")
    print(f"False positives: {false_positives}")
    print(f"True negatives:  {true_negatives}")
    print(f"Skipped:         {skipped}")
    print(f"Evaluated:       {total}")

    return {
        "false_positives": false_positives,
        "true_negatives": true_negatives,
        "skipped": skipped,
        "evaluated": total,
    }


def evaluate_structural_corruption(ground_truth):
    tp = 0
    fp = 0
    fn = 0
    tn = 0
    skipped = 0

    details = []

    for corrupted_file in sorted(
        CORRUPTED_DIR.glob("*_structural.md")
    ):
        report_id = corrupted_file.stem.replace("_structural", "")

        if report_id not in ground_truth:
            print(f"WARNING: No ground truth for {report_id}")
            continue

        corrupted_rows = parse_markdown_table(corrupted_file)

        for test_name, corrupted in corrupted_rows.items():
            original = ground_truth[report_id].get(test_name)

            if original is None:
                continue

            original_value = numeric_value(original["value"])
            corrupted_value = numeric_value(corrupted["value"])

            if original_value is None or corrupted_value is None:
                skipped += 1
                continue

            # Ground truth: was this value actually changed?
            actual_corruption = corrupted_value != original_value

            # Detector: is the value outside its reference range?
            within_range = is_within_reference_range(
                corrupted["value"],
                corrupted["reference_range"]
            )

            if within_range is None:
                skipped += 1
                continue

            predicted_corruption = not within_range

            if actual_corruption and predicted_corruption:
                tp += 1
                outcome = "TRUE POSITIVE"

            elif not actual_corruption and predicted_corruption:
                fp += 1
                outcome = "FALSE POSITIVE"

            elif actual_corruption and not predicted_corruption:
                fn += 1
                outcome = "FALSE NEGATIVE"

            else:
                tn += 1
                outcome = "TRUE NEGATIVE"

            if actual_corruption or predicted_corruption:
                details.append({
                    "report_id": report_id,
                    "test_name": test_name,
                    "original_value": original["value"],
                    "corrupted_value": corrupted["value"],
                    "reference_range": corrupted["reference_range"],
                    "actual_corruption": actual_corruption,
                    "predicted_corruption": predicted_corruption,
                    "outcome": outcome,
                })

    total = tp + fp + fn + tn

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    accuracy = (tp + tn) / total if total else 0

    print("\nSTRUCTURAL CORRUPTION RESULTS")
    print("----------------------------")
    print(f"True positives:  {tp}")
    print(f"False positives: {fp}")
    print(f"False negatives: {fn}")
    print(f"True negatives:  {tn}")
    print(f"Skipped:         {skipped}")
    print(f"Evaluated:       {total}")
    print(f"Precision:       {precision:.2%}")
    print(f"Recall:          {recall:.2%}")
    print(f"F1 score:        {f1:.2%}")
    print(f"Accuracy:        {accuracy:.2%}")

    print("\nFlagged or missed rows:")
    for item in details:
        print(
            f"{item['report_id']} | {item['test_name']} | "
            f"{item['original_value']} -> {item['corrupted_value']} | "
            f"{item['reference_range']} | {item['outcome']}"
        )

    return {
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "skipped": skipped,
        "total_evaluated": total,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "accuracy": accuracy,
        "details": details,
    }


def main():
    ground_truth = load_ground_truth()

    clean_results = evaluate_clean_baseline(ground_truth)
    structural_results = evaluate_structural_corruption(ground_truth)

    all_results = {
        "clean_baseline": clean_results,
        "structural_corruption": structural_results,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)

    print(f"\nFull results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
