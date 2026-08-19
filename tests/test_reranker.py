from app.reranker import score


def test_complete_match() -> None:
    assert score("java lotus", "lotus java table") == 2.0


def test_uppercase_match() -> None:
    assert score("Java lotus", "Lotus java table") == 2.0


def test_punctuation_match() -> None:
    assert score("java. lotus", "lotus. java table") == 2.0


def test_duplicates_query_match() -> None:
    assert score("java java lotus lotus lotus lotus", "lotus java table") == 2.0


def test_non_match() -> None:
    assert score("mojave octet", "bike plane cube") == 0.0


def test_empty_match() -> None:
    assert score("", "lotus java table") == 0.0
