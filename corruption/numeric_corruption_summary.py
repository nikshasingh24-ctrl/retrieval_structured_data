
from pathlib import Path
import random
import re

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLEAN_DIR = PROJECT_ROOT / "extracted_clean"
CORRUPTED_DIR = PROJECT_ROOT / "data" / "numeric_corrupted"

pattern = re.compile(r"(?<!\w)\d+\.\d+(?!\w)")

total_decimal_values = 0
deleted_decimals = 0
processed_reports = 0
mismatched_files = []

for index, clean_file in enumerate(sorted(CLEAN_DIR.glob("R*.md"))):
    corrupted_file = (
        CORRUPTED_DIR / f"{clean_file.stem}_numeric.md"
    )

    if not corrupted_file.exists():
        continue

    original = clean_file.read_text(encoding="utf-8")
    saved_corrupted = corrupted_file.read_text(encoding="utf-8")

    rng = random.Random(42 + index)
    report_deletions = 0

    def delete_decimal(match):
        nonlocal_placeholder = None
        global_placeholder = None
        return match.group(0)

    # Count the exact random deletion decisions
    def replace_decimal(match):
        global deleted_decimals
        global total_decimal_values

        number = match.group(0)
        total_decimal_values += 1

        if rng.random() < 0.05:
            deleted_decimals += 1
            return number.replace(".", "", 1)

        return number

    expected_corrupted = pattern.sub(
        replace_decimal,
        original
    )

    if expected_corrupted != saved_corrupted:
        mismatched_files.append(clean_file.name)

    processed_reports += 1

print("\nVERIFIED NUMERIC CORRUPTION")
print("---------------------------")
print(f"Reports processed: {processed_reports}")
print(f"Decimal values: {total_decimal_values}")
print(f"Actual deletions: {deleted_decimals}")

if total_decimal_values:
    print(
        f"Observed deletion rate: "
        f"{deleted_decimals / total_decimal_values * 100:.2f}%"
    )

print(f"Files matching reproducible output: "
      f"{processed_reports - len(mismatched_files)}")
print(f"Files with mismatches: {len(mismatched_files)}")
