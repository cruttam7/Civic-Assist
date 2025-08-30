# govdata_loaders.py
# Lightweight CKAN client for data.gov.au
from __future__ import annotations
import requests, time
from typing import List, Dict, Any, Optional

CKAN_BASE = "https://data.gov.au/api/3/action"

class CKANClient:
    def __init__(self, base: str = CKAN_BASE, timeout: int = 20):
        self.base = base
        self.timeout = timeout

    def datastore_search(self, resource_id: str, limit: int = 1000, offset: int = 0) -> Dict[str, Any]:
        r = requests.get(
            f"{self.base}/datastore_search",
            params={"resource_id": resource_id, "limit": limit, "offset": offset},
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json()

def stream_datastore_records(client: CKANClient, resource_id: str, batch: int = 1000):
    offset = 0
    while True:
        data = client.datastore_search(resource_id, limit=batch, offset=offset)
        result = data.get("result", {})
        records = result.get("records", [])
        if not records:
            break
        for rec in records:
            yield rec
        offset += len(records)
        if len(records) < batch:
            break

def normalize_service_row(rec: Dict[str, Any]) -> Dict[str, Any]:
    def g(*keys):
        for k in keys:
            if k in rec and rec[k] not in (None, ""):
                return str(rec[k])
        return ""
    return {
        "id": g("id", "ID", "code", "identifier") or g("service", "name", "title").replace(" ", "_").lower(),
        "service": g("service", "name", "title"),
        "agency": g("agency", "organisation", "owner", "publisher"),
        "description": g("description", "summary", "details"),
        "eligibility": g("eligibility", "eligibility_rules", "who_is_eligible"),
        "life_events": g("life_events", "life_event"),
        "tags": g("tags", "keywords"),
        "link": g("link", "url", "homepage", "landing_page"),
        "jurisdiction": g("jurisdiction") or "Federal",
        "states": g("states", "state"),
        "postcodes": g("postcodes", "postcode"),
        "dataset_source": g("dataset_source") or "data.gov.au resource",
    }

def fetch_services_from_ckan(resource_ids: List[str]) -> List[Dict[str, Any]]:
    client = CKANClient()
    out: List[Dict[str, Any]] = []
    for rid in resource_ids:
        try:
            for rec in stream_datastore_records(client, rid):
                row = normalize_service_row(rec)
                if row.get("service"):
                    out.append(row)
        except Exception:
            continue
        time.sleep(0.2)
    return out
