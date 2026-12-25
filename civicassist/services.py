"""The list of services and how it is read."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_CSV = Path(__file__).parent / "services.csv"
REQUIRED = ("id", "service", "agency", "description", "link")


@dataclass(frozen=True, slots=True)
class Service:
    id: str
    name: str
    agency: str
    description: str
    eligibility: str
    life_events: tuple[str, ...]
    phrases: tuple[str, ...]
    """How people really ask for it, such as "made redundant"."""
    link: str
    states: tuple[str, ...]
    """Empty means the whole country."""

    def covers(self, state: str | None) -> bool:
        return not self.states or state is None or state in self.states


def parse(lines: Iterable[str]) -> list[Service]:
    reader = csv.DictReader(lines)
    missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"missing column: {', '.join(missing)}")

    services: dict[str, Service] = {}
    for number, row in enumerate(reader, 2):
        service = Service(
            id=_text(row, "id"),
            name=_text(row, "service"),
            agency=_text(row, "agency"),
            description=_text(row, "description"),
            eligibility=_text(row, "eligibility"),
            life_events=_many(row, "life_events"),
            phrases=_many(row, "phrases"),
            link=_text(row, "link"),
            states=_many(row, "states"),
        )
        if not service.id or not service.name:
            raise ValueError(f"line {number}: id and service are required")
        if service.id in services:
            raise ValueError(f"line {number}: id {service.id!r} is used twice")
        # Uploaded files are not trusted, so only real web links get through.
        url = urlparse(service.link)
        if url.scheme != "https" or not url.netloc:
            raise ValueError(f"line {number}: link must start with https://")
        services[service.id] = service
    return list(services.values())


def load(path: Path = DEFAULT_CSV) -> list[Service]:
    with path.open(newline="", encoding="utf-8") as handle:
        return parse(handle)


def life_events(services: Iterable[Service]) -> list[str]:
    return sorted({event for s in services for event in s.life_events})


def _text(row: dict[str, str | None], column: str) -> str:
    return (row.get(column) or "").strip()


def _many(row: dict[str, str | None], column: str) -> tuple[str, ...]:
    return tuple(part.strip() for part in _text(row, column).split("|") if part.strip())
