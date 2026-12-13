
import random
from pathlib import Path


def introduce_character_noise(text, error_rate=0.01, seed=42):
    """
    Introduce reproducible character-level OCR-like errors.

    error_rate: Probability of changing each eligible character.
    seed: Controls reproducibility.
    """

    rng = random.Random(seed)

    substitutions = {
        "0": "O",
        "1": "I",
        "5": "S",
        "8": "B",
        "O": "0",
        "I": "1",
        "S": "5",
        "B": "8"
    }

    corrupted_text = []

    for character in text:
        if character in substitutions and rng.random() < error_rate:
            corrupted_text.append(substitutions[character])
        else:
            corrupted_text.append(character)

    return "".join(corrupted_text)


if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]

    input_file = project_root / "extracted_clean" / "R001.md"
    output_dir = project_root / "data" / "corrupted"
    output_dir.mkdir(parents=True, exist_ok=True)

    original_text = input_file.read_text(encoding="utf-8")

    corrupted_text = introduce_character_noise(
        original_text,
        error_rate=0.05,
        seed=42
    )

    output_file = output_dir / "R001_corrupted.md"
    output_file.write_text(corrupted_text, encoding="utf-8")

    print("Character corruption completed.")
    print(f"Original characters: {len(original_text)}")
    print(f"Corrupted characters: {len(corrupted_text)}")
    print(f"Saved to: {output_file}")
