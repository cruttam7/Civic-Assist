"""Ask from the command line: python -m civicassist "I lost my job" """

from __future__ import annotations

import sys

from . import places, services
from .search import Index


def main(argv: list[str]) -> int:
    question = " ".join(argv).strip()
    if not question:
        print('usage: python -m civicassist "I lost my job"', file=sys.stderr)
        return 2
    hits = Index(services.load()).search(question, places.state_in(question))
    if not hits:
        print("No matching service. Try other words, or see https://www.servicesaustralia.gov.au")
        return 1
    for hit in hits:
        s = hit.service
        print(f"{s.name} ({s.agency})\n  {s.description}\n  Who: {s.eligibility}\n  {s.link}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
