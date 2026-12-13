
from pathlib import Path
from structural_noise import introduce_structural_noise

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_DIR = PROJECT_ROOT / "extracted_clean"
OUTPUT_DIR = PROJECT_ROOT / "data" / "structural_corrupted"

ERROR_RATE = 0.05
SEED_START = 42

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

processed = 0

for index, input_file in enumerate(sorted(INPUT_DIR.glob("*.md"))):
    text = input_file.read_text(encoding="utf-8")

    corrupted = introduce_structural_noise(
        text,
        error_rate=ERROR_RATE,
        seed=SEED_START + index
    )

    output_file = OUTPUT_DIR / f"{input_file.stem}_structural.md"
    output_file.write_text(corrupted, encoding="utf-8")

    processed += 1

print(f"Reports processed: {processed}")
print(f"Output directory: {OUTPUT_DIR}")
