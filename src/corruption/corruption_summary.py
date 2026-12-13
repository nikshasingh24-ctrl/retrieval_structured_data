
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLEAN_DIR = PROJECT_ROOT / "extracted_clean"
CORRUPTED_DIR = PROJECT_ROOT / "data" / "corrupted"

eligible_chars = set("0158OISB")

total_chars = 0
eligible_total = 0
changed_chars = 0
processed_reports = 0

for clean_file in sorted(CLEAN_DIR.glob("R*.md")):
    corrupted_file = CORRUPTED_DIR / (
        clean_file.stem + "_corrupted.md"
    )

    if not corrupted_file.exists():
        print(f"Missing: {corrupted_file.name}")
        continue

    original = clean_file.read_text(encoding="utf-8")
    corrupted = corrupted_file.read_text(encoding="utf-8")

    if len(original) != len(corrupted):
        print(f"Length mismatch: {clean_file.name}")
        continue

    total_chars += len(original)
    eligible_total += sum(
        char in eligible_chars for char in original
    )

    changed_chars += sum(
        a != b for a, b in zip(original, corrupted)
    )

    processed_reports += 1

print("\nCORRUPTION SUMMARY")
print("------------------")
print(f"Reports processed: {processed_reports}")
print(f"Total characters: {total_chars}")
print(f"Eligible characters: {eligible_total}")
print(f"Changed characters: {changed_chars}")

if eligible_total:
    print(
        "Observed eligible-character error rate: "
        f"{changed_chars / eligible_total * 100:.2f}%"
    )
