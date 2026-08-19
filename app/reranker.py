import re


def _tokenize(text: str) -> set[str]:
    return set(re.sub(r"[^\w\s]", "", text.lower()).split())


def score(query: str, content: str) -> float:
    """Simple reranker, returns float for intersection of query and content"""

    query_words = _tokenize(query)
    content_words = _tokenize(content)

    total_intersect = query_words.intersection(content_words)

    return float(len(total_intersect))
