import re
from typing import Optional, Dict, Any, List
from rapidfuzz import fuzz, process
from rank_bm25 import BM25Okapi

INTENTS = ["find_services", "eligibility", "how_to_apply", "payment_amount", "documents"]

EVENT_KEYWORDS = {
    "Lost my job": ["lost my job","laid off","redundant","jobless","unemployed","jobseeker","job seeker"],
    "Having a baby": ["having a baby","pregnant","newborn","ppl","parental leave","dad and partner pay"],
    "Retiring": ["retiring","retirement","age pension"],
    "Medical needs": ["medicare","medical","doctor","health","pbs","medicine"],
    "Aged care": ["aged care","home care","residential care","my aged care"],
    "New to Australia": ["new to australia","migrant","refugee","permanent resident"],
    "Raising children": ["childcare","child care","school","ccs","family tax"],
    "Disability support": ["disability","dsp","impairment","support pension"],
    "Housing stress": ["rent","eviction","housing","bills","concession","cost of living"],
}

STATE_ALIASES = {
    "sa":"SA","south australia":"SA","nsw":"NSW","new south wales":"NSW",
    "vic":"VIC","victoria":"VIC","qld":"QLD","queensland":"QLD",
    "wa":"WA","western australia":"WA","tas":"TAS","tasmania":"TAS",
    "nt":"NT","northern territory":"NT","act":"ACT","australian capital territory":"ACT",
}

def detect_event(text: str) -> Optional[str]:
    t = text.lower()
    best, score = None, 0
    for ev, keys in EVENT_KEYWORDS.items():
        for k in keys:
            s = fuzz.partial_ratio(t, k)
            if s > score:
                best, score = ev, s
    return best if score >= 70 else None

def extract_entities(text: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    mp = re.search(r"\b(\d{3,4})\b", text)
    if mp:
        out["postcode"] = mp.group(1)
    ma = re.search(r"\b(\d{2})\s*(?:years?|yo|yrs?)\b", text.lower())
    if ma:
        n = int(ma.group(1))
        out["age_group"] = "18-24" if n < 25 else "25-44" if n < 45 else "45-64" if n < 65 else "65+"
    for k, v in STATE_ALIASES.items():
        if re.search(rf"\b{k}\b", text.lower()):
            out["state"] = v
            break
    return out

def detect_intent(text: str) -> str:
    t = text.lower()
    rules = [
        ("eligibility", ["eligible","eligibility","qualify","qualifying","am i eligible"]),
        ("how_to_apply", ["apply","application","how do i apply","where do i apply"]),
        ("payment_amount", ["how much","payment rate","rate","amount","paid","per fortnight"]),
        ("documents", ["documents","id","evidence","proof","what do i need"]),
    ]
    for name, keys in rules:
        if any(k in t for k in keys):
            return name
    return "find_services"

def bm25_rank(query: str, services: List[dict], k: int = 12) -> List[int]:
    docs = []
    for s in services:
        blob = " ".join([
            s.get("service",""),
            s.get("description",""),
            s.get("eligibility",""),
            " ".join(s.get("life_events", [])),
            " ".join(s.get("tags", [])),
        ])
        docs.append(blob.lower())
    tokens = [d.split() for d in docs]
    bm25 = BM25Okapi(tokens)
    scores = bm25.get_scores(query.lower().split())
    order = sorted(range(len(services)), key=lambda i: scores[i], reverse=True)
    return order[:k]

def fuzzy_pick(name: str, options: List[str], cutoff: int = 88) -> Optional[str]:
    m = process.extractOne(name, options, score_cutoff=cutoff)
    return m[0] if m else None
