"""TF-IDF retrieval for Campus Compass AI."""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class CampusRetriever:
    def __init__(self, threshold: float = 0.12):
        self.threshold = threshold
        self.vectorizer = None
        self.document_vectors = None
        self.chunks = []

    def index_documents(self, chunks):
        valid = []
        for i, chunk in enumerate(chunks):
            if not isinstance(chunk, dict):
                continue
            text = chunk.get("text")
            if not isinstance(text, str) or not text.strip():
                continue
            item = chunk.copy()
            item.setdefault("chunk_id", i + 1)
            item.setdefault("document", "Unknown document")
            item.setdefault("page", None)
            valid.append(item)

        if not valid:
            self.chunks = []
            self.vectorizer = None
            self.document_vectors = None
            return 0

        self.chunks = valid
        self.vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True
        )
        try:
            self.document_vectors = self.vectorizer.fit_transform(
                [item["text"] for item in self.chunks]
            )
        except ValueError:  # e.g. all text consists only of stop words
            self.vectorizer = None
            self.document_vectors = None
            self.chunks = []
            return 0
        return len(self.chunks)

    def retrieve_chunks(self, question, top_k=3):
        if not isinstance(question, str) or not question.strip():
            return []
        if not self.chunks or self.vectorizer is None:
            return []
        if not isinstance(top_k, int) or top_k < 1:
            top_k = 3

        query_vector = self.vectorizer.transform([question])
        scores = cosine_similarity(query_vector, self.document_vectors)[0]
        ranked = scores.argsort()[::-1]
        results = []
        for idx in ranked:
            score = float(scores[idx])
            if score <= 0:
                continue
            item = self.chunks[idx].copy()
            item["score"] = round(score, 4)
            results.append(item)
            if len(results) >= top_k:
                break
        return results

    def answer_question(self, question, top_k=3):
        results = self.retrieve_chunks(question, top_k)
        if not results or results[0]["score"] < self.threshold:
            return {
                "status": "not_found",
                "answer": "Not found in available college documents.",
                "sources": []
            }

        sources = [{
            "chunk_id": item.get("chunk_id"),
            "document": item.get("document"),
            "page": item.get("page"),
            "snippet": item["text"],
            "score": item["score"]
        } for item in results]

        return {"status": "found", "answer": None, "sources": sources}


_default_retriever = CampusRetriever()


def index_documents(chunks):
    return _default_retriever.index_documents(chunks)


def retrieve_chunks(question, chunks=None, top_k=3):
    if chunks is not None:
        _default_retriever.index_documents(chunks)
    return _default_retriever.retrieve_chunks(question, top_k)


def answer_question(question, chunks=None, top_k=3):
    if chunks is not None:
        _default_retriever.index_documents(chunks)
    return _default_retriever.answer_question(question, top_k)
