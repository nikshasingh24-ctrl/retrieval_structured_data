
from pathlib import Path

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class SemanticRetriever:

    def __init__(self, report_dir=None):
        self.report_dir = (
            Path(report_dir)
            if report_dir is not None
            else PROJECT_ROOT / "extracted_clean"
        )

        self.documents = []
        self.document_ids = []

        self.model = SentenceTransformer("all-MiniLM-L6-v2")

        self.chunk_size = 180
        self.chunk_overlap = 30

        self.chunks = []
        self.chunk_report_ids = []
        self.document_vectors = None

    def split_into_chunks(self, text):

        tokens = self.model.tokenizer.encode(
            text,
            add_special_tokens=False
        )

        chunks = []
        step = self.chunk_size - self.chunk_overlap

        for start in range(0, len(tokens), step):

            chunk_tokens = tokens[start:start + self.chunk_size]

            if not chunk_tokens:
                break

            chunk_text = self.model.tokenizer.decode(
                chunk_tokens,
                skip_special_tokens=True
            )

            chunks.append(chunk_text)

            if start + self.chunk_size >= len(tokens):
                break

        return chunks

    def load_documents(self):

        self.documents = []
        self.document_ids = []
        self.chunks = []
        self.chunk_report_ids = []

        if not self.report_dir.exists():
            raise FileNotFoundError(
                f"Report directory not found: {self.report_dir}"
            )

        for file_path in sorted(self.report_dir.glob("*.md")):

            text = file_path.read_text(encoding="utf-8")

            report_id = file_path.stem

            self.documents.append(text)
            self.document_ids.append(report_id)

            report_chunks = self.split_into_chunks(text)

            for chunk in report_chunks:

                self.chunks.append(chunk)
                self.chunk_report_ids.append(report_id)

        if not self.documents:
            raise ValueError(
                f"No Markdown reports found in {self.report_dir}"
            )

        chunk_vectors = self.model.encode(
            self.chunks,
            normalize_embeddings=True,
            convert_to_numpy=True
        )

        self.document_vectors = chunk_vectors

    def retrieve(self, query, top_k=3):

        if self.document_vectors is None:
            raise RuntimeError(
                "Load documents before retrieval."
            )

        query_vector = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True
        )

        chunk_scores = cosine_similarity(
            query_vector,
            self.document_vectors
        ).flatten()

        report_scores = {}

        for report_id, score in zip(
            self.chunk_report_ids,
            chunk_scores
        ):

            if (
                report_id not in report_scores
                or score > report_scores[report_id]
            ):
                report_scores[report_id] = float(score)

        ranked_reports = sorted(
            report_scores.items(),
            key=lambda item: item[1],
            reverse=True
        )[:top_k]

        return [
            {
                "report_id": report_id,
                "score": score,
                "text": self.documents[
                    self.document_ids.index(report_id)
                ]
            }
            for report_id, score in ranked_reports
        ]
