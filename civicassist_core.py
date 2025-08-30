"""
CivicAssist Core

Local CSV + optional data.gov.au loaders.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Any, Iterable, Optional
import csv, json, re, unicodedata, pathlib

# top
import logging
try:
    import streamlit as st
except Exception:
    st = None

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("civicassist")


DATA_DIR = pathlib.Path(__file__).parent / "datasets"

LIFE_EVENTS = [
    "Lost my job",
    "Having a baby",
    "Retiring",
    "Medical needs",
    "Aged care",
    "New to Australia",
    "Raising children",
    "Disability support",
    "Housing stress",
]

AGE_GROUPS = ["18-24", "25-44", "45-64", "65+"]
LANGUAGES = ["English", "Arabic", "Chinese", "Hindi", "Nepali", "Vietnamese", "Greek", "Italian", "Spanish"]
STATE_CODES = ["ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA"]

@dataclass
class Service:
    id: str
    service: str
    agency: str
    description: str
    eligibility: str
    life_events: List[str]
    tags: List[str]
    link: str
    jurisdiction: str
    states: List[str]
    postcodes: List[str]
    dataset_source: str
    raw: Dict[str, Any] = field(default_factory=dict)

def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower().strip()
    s = re.sub(r"[^a-z0-9\s]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def _split_list(v: Any) -> List[str]:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    return [x.strip() for x in str(v).split("|") if x.strip()]

def _row_to_service(row: Dict[str, Any]) -> Service:
    return Service(
        id=str(row.get("id") or row.get("service") or "").replace(" ", "_").lower(),
        service=str(row.get("service") or ""),
        agency=str(row.get("agency") or ""),
        description=str(row.get("description") or ""),
        eligibility=str(row.get("eligibility") or ""),
        life_events=_split_list(row.get("life_events")),
        tags=_split_list(row.get("tags")),
        link=str(row.get("link") or ""),
        jurisdiction=str(row.get("jurisdiction") or "Australia"),
        states=_split_list(row.get("states")),
        postcodes=_split_list(row.get("postcodes")),
        dataset_source=str(row.get("dataset_source") or ""),
        raw=row,
    )

def _load_local_services() -> List[Service]:
    services: List[Service] = []
    svc_dir = DATA_DIR / "services"
    for p in list(svc_dir.glob("*.csv")) + list(svc_dir.glob("*.json")):
        if p.suffix == ".csv":
            with p.open(newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    services.append(_row_to_service(row))
        else:
            with p.open(encoding="utf-8") as f:
                arr = json.load(f)
                for row in arr:
                    services.append(_row_to_service(row))
    return services

def _load_ckan_services() -> List[Service]:
    cfg = DATA_DIR / "config_sources.json"
    if not cfg.exists():
        return []
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
        resource_ids = data.get("ckan_resource_ids", [])
        if not resource_ids:
            return []
        from govdata_loaders import fetch_services_from_ckan
        rows = fetch_services_from_ckan(resource_ids)
        return [_row_to_service(r) for r in rows if r.get("service")]
    except Exception:
        return []

def load_services() -> List[Service]:
    local = _load_local_services()
    live = _load_ckan_services()
    seen: Dict[str, Service] = {}
    for s in local + live:
        key = s.id or s.service.lower().replace(" ", "_")
        seen[key] = s
    return list(seen.values())

def expand_terms(q: str) -> List[str]:
    syn = {
        "jobseeker": ["unemployment", "income support", "job seeker", "centrelink jobseeker"],
        "rent assistance": ["rent help", "rent support", "cra", "commonwealth rent assistance"],
        "medicare": ["health care", "bulk billing", "medical costs", "pharmaceutical benefits"],
        "aged care": ["home care", "residential care", "my aged care"],
        "parental leave": ["paid parental leave", "dad and partner pay", "ppl"],
        "child care subsidy": ["childcare subsidy", "ccs", "day care subsidy"],
        "age pension": ["pension", "retirement income"],
        "carer payment": ["carer allowance", "carers"],
        "disability support": ["dsp", "disability pension"],
        "family tax benefit": ["ftb", "family payment"],
    }
    qn = _norm(q)
    out = {qn}
    for k, alts in syn.items():
        if qn == _norm(k) or qn in [_norm(a) for a in alts]:
            out.update([_norm(k)] + [_norm(a) for a in alts])
    return list(out)

def score(service: Service, terms: List[str], life_event: Optional[str], age_group: Optional[str]) -> int:
    hay = _norm(" ".join([
        service.service,
        service.description,
        service.eligibility,
        " ".join(service.tags),
        " ".join(service.life_events),
    ]))
    s = 0
    for t in terms:
        if t and t in hay:
            s += 1
    if life_event and life_event in service.life_events:
        s += 2
    if age_group == "65+" and "medicare" in service.service.lower():
        s += 1
    if age_group == "65+" and "age pension" in service.service.lower():
        s += 2
    return s

def filter_by_location(services: Iterable[Service], state: Optional[str], postcode: Optional[str]) -> List[Service]:
    out = []
    for svc in services:
        if state and svc.states and state not in svc.states:
            continue
        if postcode and svc.postcodes and postcode not in svc.postcodes:
            continue
        out.append(svc)
    return out

def search_services(
    query: str,
    life_event: Optional[str] = None,
    state: Optional[str] = None,
    postcode: Optional[str] = None,
    age_group: Optional[str] = None,
    limit: int = 12,
) -> List[Service]:
    services = load_services()
    terms = expand_terms(query)
    if state or postcode:
        services = filter_by_location(services, state, postcode)
    ranked = sorted(services, key=lambda s: score(s, terms, life_event, age_group), reverse=True)
    return [s for s in ranked if score(s, terms, life_event, age_group) > 0][:limit]

def life_event_recommendations(
    life_event: str,
    state: Optional[str] = None,
    postcode: Optional[str] = None,
    age_group: Optional[str] = None,
    limit: int = 12,
) -> List[Service]:
    services = load_services()
    services = [s for s in services if life_event in s.life_events]
    if state or postcode:
        services = filter_by_location(services, state, postcode)
    ranked = sorted(services, key=lambda s: score(s, [], life_event, age_group), reverse=True)
    return ranked[:limit]
def format_card(svc: Service, plain: bool = True) -> str:
    badge = f"[Powered by: {svc.dataset_source or 'Official source'}]"
    if plain:
        return f"{svc.service} — {svc.description}. Eligibility: {svc.eligibility}. Link: {svc.link}. {badge}"
    return (
        f"Service: {svc.service}\n"
        f"Agency: {svc.agency}\n"
        f"Description: {svc.description}\n"
        f"Eligibility: {svc.eligibility}\n"
        f"Life events: {', '.join(svc.life_events)}\n"
        f"Tags: {', '.join(svc.tags)}\n"
        f"Jurisdiction: {svc.jurisdiction}\n"
        f"States: {', '.join(svc.states) if svc.states else 'All'}\n"
        f"Link: {svc.link}\n"
        f"{badge}\n"
    )


def merge_services(base: List[Service], extra: List[Service]) -> List[Service]:
    """Merge extra services into base without duplicates."""
    def key_of(s: Service) -> str:
        return s.id or s.service.lower().replace(" ", "_")

    by_id = {key_of(s): s for s in base}
    for s in extra:
        k = key_of(s)
        if k not in by_id:
            by_id[k] = s
    return list(by_id.values())
