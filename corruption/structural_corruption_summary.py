
from pathlib import Path
import re

PROJECT_ROOT = Path(__file__).resolve().parents[2]

CLEAN_DIR = PROJECT_ROOT / "extracted_clean"
CORRUPTED_DIR = PROJECT_ROOT / "data" / "structural_corrupted"

def extract_results(text):
    rows = re.findall(r"<tr>(.*?)</tr>", text, re.DOTALL | re.I)
    results = []

    for row in rows:
        cells = re.findall(r"<td>(.*?)</td>", row, re.DOTALL | re.I)
        if len(cells) == 5:
            results.append(cells[1].strip())

    return results

total_rows = 0
changed_rows = 0
reports_with_changes = 0
missing_files = 0

for clean_file in sorted(CLEAN_DIR.glob("*.md")):
    corrupted_file = CORRUPTED_DIR / f"{clean_file.stem}_structural.md"

    if not corrupted_file.exists():
        missing_files += 1
        continue

    original = extract_results(clean_file.read_text(encoding="utf-8"))
    corrupted = extract_results(corrupted_file.read_text(encoding="utf-8"))

    if len(original) != len(corrupted):
        print(f"ROW COUNT MISMATCH: {clean_file.name}")
        continue

    changed = sum(a != b for a, b in zip(original, corrupted))
    total_rows += len(original)
    changed_rows += changed

    if changed:
        reports_with_changes += 1

print("STRUCTURAL CORRUPTION SUMMARY")
print("-----------------------------")
print("Reports with changes:", reports_with_changes)
print("Total result rows:", total_rows)
print("Changed result rows:", changed_rows)
print("Observed row-change rate:",
      f"{changed_rows / total_rows * 100:.2f}%" if total_rows else "N/A")
print("Missing files:", missing_files)
