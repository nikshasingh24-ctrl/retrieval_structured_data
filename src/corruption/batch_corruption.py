
from pathlib import Path
from character_noise import introduce_character_noise

# Project root: medical_report_rag/
PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_DIR = PROJECT_ROOT / "extracted_clean"
OUTPUT_DIR = PROJECT_ROOT / "data" / "corrupted"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

report_files = sorted(INPUT_DIR.glob("R*.md"))

if not report_files:
    raise FileNotFoundError(
        f"No Markdown reports found in: {INPUT_DIR}"
    )

for index, input_file in enumerate(report_files):
    original_text = input_file.read_text(encoding="utf-8")

    corrupted_text = introduce_character_noise(
        original_text,
        error_rate=0.05,
        seed=42 + index
    )

    output_file = OUTPUT_DIR / f"{input_file.stem}_corrupted.md"

    output_file.write_text(
        corrupted_text,
        encoding="utf-8"
    )

    print(f"Corrupted: {input_file.name}")

print(f"\nBatch corruption complete: {len(report_files)} reports.")
print(f"Output folder: {OUTPUT_DIR}")
