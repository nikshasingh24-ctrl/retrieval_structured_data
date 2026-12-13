
import random
import re


def introduce_decimal_noise(text, error_rate=0.05, seed=42):
    """
    Simulate OCR errors by deleting decimal points
    from numeric values.
    """
    rng = random.Random(seed)

    def replace_decimal(match):
        number = match.group(0)

        if "." in number and rng.random() < error_rate:
            return number.replace(".", "", 1)

        return number

    corrupted_text = re.sub(
        r"(?<!\w)\d+\.\d+(?!\w)",
        replace_decimal,
        text
    )

    return corrupted_text
