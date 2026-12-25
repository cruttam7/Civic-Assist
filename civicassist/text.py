"""Turning a sentence into words that can be matched."""

from __future__ import annotations

import re
from collections.abc import Collection
from difflib import get_close_matches
from functools import lru_cache

# Words that say nothing about which service someone needs.
STOPWORDS = frozenset(
    [
        "a",
        "about",
        "after",
        "all",
        "also",
        "am",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "be",
        "because",
        "been",
        "before",
        "but",
        "by",
        "can",
        "cant",
        "cannot",
        "could",
        "d",
        "dad",
        "did",
        "do",
        "does",
        "dont",
        "for",
        "from",
        "get",
        "getting",
        "go",
        "going",
        "got",
        "had",
        "has",
        "have",
        "he",
        "help",
        "her",
        "him",
        "his",
        "how",
        "i",
        "if",
        "im",
        "in",
        "is",
        "it",
        "its",
        "ive",
        "just",
        "last",
        "lets",
        "ll",
        "m",
        "mum",
        "me",
        "my",
        "need",
        "needs",
        "next",
        "no",
        "not",
        "now",
        "of",
        "on",
        "once",
        "one",
        "or",
        "our",
        "out",
        "over",
        "pay",
        "paying",
        "payment",
        "payments",
        "please",
        "put",
        "re",
        "s",
        "she",
        "should",
        "so",
        "some",
        "something",
        "support",
        "t",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "they",
        "this",
        "three",
        "to",
        "too",
        "two",
        "up",
        "us",
        "ve",
        "want",
        "was",
        "we",
        "week",
        "what",
        "when",
        "where",
        "which",
        "who",
        "will",
        "with",
        "would",
        "year",
        "you",
        "your",
    ]
)


def words(text: str) -> list[str]:
    cleaned = text.lower().replace("\u2019", "'").replace("'", "")
    return re.findall(r"[a-z]+", cleaned)


@lru_cache(maxsize=4096)
def stem(word: str) -> str:
    """Cut common endings, so "carers", "caring" and "care" meet. Rough on purpose."""
    for ending, swap in (("ies", "y"), ("ing", ""), ("ers", "er"), ("ed", ""), ("s", "")):
        if word.endswith(ending) and len(word) - len(ending) >= 3 and not word.endswith("ss"):
            word = word.removesuffix(ending) + swap
            break
    return word.removesuffix("e") if len(word) > 4 else word


def tokens(text: str) -> list[str]:
    return [stem(w) for w in words(text) if w not in STOPWORDS]


def correct(token: str, vocabulary: Collection[str]) -> str | None:
    """The closest known word to a misspelt one, or None. Short words are left alone."""
    if token in vocabulary:
        return token
    if len(token) < 5:
        return None
    close = get_close_matches(token, vocabulary, n=1, cutoff=0.85)
    return close[0] if close else None
