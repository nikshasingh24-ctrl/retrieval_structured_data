
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class TfidfRetriever:

    def __init__(self, report_dir=None):
        self.report_dir = (
            Path(report_dir)
            if report_dir is not None
            else PROJECT_ROOT / "extracted_clean"
        )

        self.documents = []
        self.document_ids = []

        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            stop_words="english"
        )

        self.document_vectors = None

    def load_documents(self):
        self.documents = []
        self.document_ids = []

        if not self.report_dir.exists():
            raise FileNotFoundError(
                f"Report directory not found: {self.report_dir}"
            )

        for file_path in sorted(self.report_dir.glob("*.md")):
            text = file_path.read_text(encoding="utf-8")

            self.documents.append(text)
            self.document_ids.append(file_path.stem)

        if not self.documents:
            raise ValueError(
                f"No Markdown reports found in {self.report_dir}"
            )

        self.document_vectors = self.vectorizer.fit_transform(
            self.documents
        )

    def retrieve(self, query, top_k=3):
        if self.document_vectors is None:
            raise RuntimeError(
                "Load documents before retrieval."
            )

        query_vector = self.vectorizer.transform([query])

        scores = cosine_similarity(
            query_vector,
            self.document_vectors
        ).flatten()

        ranked_indices = scores.argsort()[::-1][:top_k]

        return [
            {
                "report_id": self.document_ids[index],
                "score": float(scores[index]),
                "text": self.documents[index]
            }
            for index in ranked_indices
        ]
