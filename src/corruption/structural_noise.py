
import random
import re


def introduce_structural_noise(text, error_rate=0.05, seed=42):
    rng = random.Random(seed)

    row_pattern = re.compile(
        r"<tr>(.*?)</tr>",
        re.DOTALL | re.IGNORECASE
    )
    cell_pattern = re.compile(
        r"<td>(.*?)</td>",
        re.DOTALL | re.IGNORECASE
    )

    rows = list(row_pattern.finditer(text))
    data_rows = []

    for row in rows:
        cells = list(cell_pattern.finditer(row.group(1)))
        if len(cells) == 5:
            data_rows.append((row, cells))

    replacements = []
    index = 0

    while index < len(data_rows) - 1:
        if rng.random() < error_rate:
            row_a, cells_a = data_rows[index]
            row_b, cells_b = data_rows[index + 1]

            value_a = cells_a[1].group(1)
            value_b = cells_b[1].group(1)

            start_a = row_a.start(1) + cells_a[1].start(1)
            end_a = row_a.start(1) + cells_a[1].end(1)

            start_b = row_b.start(1) + cells_b[1].start(1)
            end_b = row_b.start(1) + cells_b[1].end(1)

            replacements.append((start_a, end_a, value_b))
            replacements.append((start_b, end_b, value_a))

            index += 2
        else:
            index += 1

    for start, end, replacement in sorted(
        replacements, reverse=True
    ):
        text = text[:start] + replacement + text[end:]

    return text
