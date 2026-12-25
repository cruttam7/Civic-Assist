"""Ranks services for a question, and says nothing when nothing fits.

BM25 is the classic search-engine score: a word counts for more when few services
use it, and repeating a word matters less each time. On top of that, a service
gets a bonus when one of its everyday phrases appears in full.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

from .services import Service
from .text import correct, stem, tokens, words

K1, B = 1.2, 0.5
# How much a word counts in each part of a service.
WEIGHTS = {"name": 3, "phrases": 2, "life_events": 1, "description": 1}
PHRASE_BONUS = 2.5
MIN_SCORE = 2.0
"""Below this it is better to say "I don't know" than to guess."""


@dataclass(frozen=True, slots=True)
class Hit:
    service: Service
    score: float
    matched: tuple[str, ...]


class Index:
    def __init__(self, services: Sequence[Service]) -> None:
        self.services = list(services)
        self.counts = [self._count(s) for s in self.services]
        self.lengths = [c.total() for c in self.counts]
        self.average = sum(self.lengths) / max(1, len(self.lengths))
        seen = Counter(t for c in self.counts for t in c)
        n = len(self.services)
        self.idf = {t: math.log(1 + (n - k + 0.5) / (k + 0.5)) for t, k in seen.items()}
        self.phrases = [
            [" ".join(stem(w) for w in words(p)) for p in (s.name, *s.phrases)]
            for s in self.services
        ]

    @staticmethod
    def _count(service: Service) -> Counter[str]:
        parts = {
            "name": service.name,
            "phrases": " ".join(service.phrases),
            "life_events": " ".join(service.life_events),
            "description": service.description,
        }
        total: Counter[str] = Counter()
        for part, text in parts.items():
            for token in tokens(text):
                total[token] += WEIGHTS[part]
        return total

    def search(self, question: str, state: str | None = None, limit: int = 3) -> list[Hit]:
        fixed = {t: correct(t, self.idf) for t in tokens(question)}
        wanted = {good for good in fixed.values() if good}
        sentence = " ".join(correct(stem(w), self.idf) or stem(w) for w in words(question))

        hits = []
        for i, service in enumerate(self.services):
            if not service.covers(state):
                continue
            matched = [t for t in sorted(wanted) if t in self.counts[i]]
            score = sum(self._bm25(t, i) for t in matched)
            longest = max(
                (len(p.split()) for p in self.phrases[i] if f" {p} " in f" {sentence} "),
                default=0,
            )
            if longest:
                score += PHRASE_BONUS * math.sqrt(longest)
            if score >= MIN_SCORE:
                hits.append(Hit(service, score, tuple(matched)))
        hits.sort(key=lambda h: (-h.score, h.service.name))
        # Drop weak extras that only share a common word with the best answer.
        return [h for h in hits if h.score >= 0.35 * hits[0].score][:limit]

    def _bm25(self, token: str, i: int) -> float:
        count = self.counts[i][token]
        size = 1 - B + B * self.lengths[i] / self.average
        return self.idf[token] * count * (K1 + 1) / (count + K1 * size)
