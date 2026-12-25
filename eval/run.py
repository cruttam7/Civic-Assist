"""Scores the search on the labelled questions: python eval/run.py"""

from __future__ import annotations

import csv
import sys
from dataclasses import dataclass
from pathlib import Path

from civicassist import places, services
from civicassist.search import Index

QUESTIONS = Path(__file__).parent / "questions.csv"


@dataclass
class Result:
    asked: int = 0
    first: int = 0
    in_three: int = 0
    off_topic: int = 0
    refused: int = 0


def evaluate(which: str, show_misses: bool = False) -> Result:
    index = Index(services.load())
    result = Result()
    with QUESTIONS.open(encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r["set"] == which]
    for row in rows:
        question = row["question"]
        # Everyone in the set lives in SA unless they say otherwise.
        hits = index.search(question, places.state_in(question) or "SA")
        got = [h.service.id for h in hits]
        right = set(filter(None, row["expected"].split("|")))
        if not right:
            result.off_topic += 1
            result.refused += not got
            good = not got
        else:
            result.asked += 1
            result.first += bool(right & set(got[:1]))
            result.in_three += bool(right & set(got))
            good = bool(right & set(got[:1]))
        if show_misses and not good:
            print(f"  {question!r}: got {got}, wanted {sorted(right)}")
    return result


if __name__ == "__main__":
    for which in sys.argv[1:] or ["dev", "holdout"]:
        r = evaluate(which, show_misses=True)
        print(
            f"{which}: right first {r.first}/{r.asked}, in top three {r.in_three}/{r.asked},"
            f" off-topic refused {r.refused}/{r.off_topic}"
        )
