
"""Build concise extractive answers and supporting citations."""

import re


STOPWORDS = {
    "what", "is", "the", "a", "an", "of", "in", "on",
    "for", "to", "and", "or", "are", "was", "were",
    "when", "where", "how", "can", "do", "does", "did",
    "should", "i", "me", "my", "we", "our", "from",
    "with", "about", "who", "which", "this", "that"
}

# Handle common variations in college-related questions.
ALIASES = {
    "register": {"register", "registration"},
    "registration": {"register", "registration"},
    "exam": {"exam", "exams", "examination", "examinations"},
    "exams": {"exam", "exams", "examination", "examinations"},
    "examination": {"exam", "exams", "examination", "examinations"},
}


def tokenize(text):
    words = re.findall(r"[a-zA-Z0-9]+", str(text).lower())
    return [word for word in words if word not in STOPWORDS]


def split_sentences(text):
    """Split document chunks into smaller evidence units."""

    text = str(text).replace("\n", " ")
    text = text.replace("•", "\n")

    # Separate numbered sections.
    text = re.sub(r"\s+(?=\d+\.\s+[A-Z])", "\n", text)

    parts = []

    for section in text.split("\n"):
        sentences = re.split(r"(?<=[.!?])\s+", section)

        for sentence in sentences:
            sentence = sentence.strip()

            # Remove numbered headings.
            sentence = re.sub(r"^\d+\.\s*", "", sentence)

            if len(sentence.split()) >= 4:
                parts.append(sentence)

    return parts


def sentence_score(question_terms, sentence):
    """Calculate how relevant a sentence is to the question."""

    sentence_terms = set(tokenize(sentence))

    matched = set()

    for term in question_terms:
        variants = ALIASES.get(term, {term})

        if variants.intersection(sentence_terms):
            matched.add(term)

    if not question_terms:
        return 0

    score = len(matched) / len(question_terms)

    # Reward sentences containing multiple relevant terms.
    score += min(len(matched), 3) * 0.05

    return score


def build_response(retrieval_result):

    not_found = {
        "status": "not_found",
        "answer": "Not found in available college documents.",
        "answer_type": "not_found",
        "sources": []
    }

    if not isinstance(retrieval_result, dict):
        return not_found

    if retrieval_result.get("status") != "found":
        return not_found

    raw_sources = retrieval_result.get("sources") or []

    if not raw_sources:
        return not_found

    question = retrieval_result.get("question", "")

    # Use question terms supplied by the API when available.
    question_terms = set(tokenize(question))

    candidates = []

    for source in raw_sources:

        if not isinstance(source, dict):
            continue

        snippet = source.get("snippet", "")

        if not snippet:
            continue

        sentences = split_sentences(snippet)

        for sentence in sentences:

            score = sentence_score(
                question_terms,
                sentence
            )

            if score > 0:
                candidates.append({
                    "sentence": sentence,
                    "source": source,
                    "relevance": score
                })

    if not candidates:
        return not_found

    # Select the most relevant supporting sentence.
    candidates.sort(
        key=lambda item: (
            item["relevance"],
            float(item["source"].get("score") or 0)
        ),
        reverse=True
    )

    best = candidates[0]

    answer = best["sentence"]

    original_source = best["source"]

    source_result = {
        "document": original_source.get("document"),
        "page": original_source.get("page"),
        "snippet": answer,
        "score": original_source.get("score")
    }

    return {
        "status": "found",
        "answer": answer,
        "answer_type": "extractive",
        "sources": [source_result]
    }
