
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PROJECT_DIR = Path(__file__).resolve().parents[2]


def load_documents(source_dir="extracted_clean"):
    """
    Load test-level records from extracted Markdown reports.
    """

    data_dir = PROJECT_DIR / source_dir

    if not data_dir.exists():
        raise FileNotFoundError(
            f"Data directory not found: {data_dir}"
        )

    documents = []

    for file_path in sorted(data_dir.glob("*.md")):

        # Remove corruption suffixes while preserving report ID.
        report_id = re.sub(
            r"_(?:corrupted|numeric_corrupted|structural_corrupted|numeric|structural)$",
            "",
            file_path.stem
        )

        content = file_path.read_text(encoding="utf-8")

        # Extract HTML table rows.
        rows = re.findall(
            r"<tr\b[^>]*>(.*?)</tr>",
            content,
            flags=re.IGNORECASE | re.DOTALL
        )

        for row in rows:

            cells = re.findall(
                r"<td\b[^>]*>(.*?)</td>",
                row,
                flags=re.IGNORECASE | re.DOTALL
            )

            cells = [
                re.sub(r"<[^>]+>", "", cell).strip()
                for cell in cells
            ]

            if len(cells) < 5:
                continue

            (
                test_name,
                value,
                unit,
                reference_range,
                abnormal_flag
            ) = cells[:5]

            if test_name.lower() in (
                "test",
                "test name",
                "investigation"
            ):
                continue

            if not test_name:
                continue

            document_text = (
                f"Report ID: {report_id}. "
                f"Test: {test_name}. "
                f"Value: {value}. "
                f"Unit: {unit}. "
                f"Reference range: {reference_range}. "
                f"Abnormality flag: {abnormal_flag}."
            )

            documents.append({
                "report_id": report_id,
                "test_name": test_name,
                "value": value,
                "unit": unit,
                "reference_range": reference_range,
                "abnormal_flag": abnormal_flag,
                "text": document_text
            })

    if not documents:
        raise ValueError(
            f"No test records found in {data_dir}"
        )

    return documents


def retrieve(query, top_k=5, source_dir="extracted_clean"):
    """
    Retrieve the most relevant test-level records using TF-IDF.
    """

    documents = load_documents(source_dir)

    corpus = [
        document["text"]
        for document in documents
    ]

    vectorizer = TfidfVectorizer(
        lowercase=True,
        ngram_range=(1, 2),
        stop_words="english"
    )

    document_vectors = vectorizer.fit_transform(corpus)

    query_vector = vectorizer.transform([query])

    scores = cosine_similarity(
        query_vector,
        document_vectors
    ).flatten()

    ranked_indices = scores.argsort()[::-1][:top_k]

    results = []

    for index in ranked_indices:
        result = documents[index].copy()
        result["score"] = float(scores[index])
        results.append(result)

    return results


if __name__ == "__main__":

    query = (
        "In report R001, what is the reported "
        "value for Hemoglobin?"
    )

    results = retrieve(query, top_k=5)

    print("TEST-LEVEL RETRIEVAL")
    print("--------------------")

    for rank, result in enumerate(results, start=1):
        print(
            f"{rank}. {result['report_id']} | "
            f"{result['test_name']} | "
            f"Value: {result['value']} | "
            f"Score: {result['score']:.4f}"
        )
