import os
from typing import List, Optional

import pandas as pd
import streamlit as st

from civicassist_core import (
    LIFE_EVENTS, AGE_GROUPS, LANGUAGES, STATE_CODES,
    load_services, Service, _row_to_service, merge_services,
    expand_terms, score, filter_by_location,
)
from utils_postcode import state_from_postcode
from nlu import detect_event as nlu_event, extract_entities, detect_intent, bm25_rank, fuzzy_pick
from conversational import build_reply

# Page
st.set_page_config(page_title="CivicAssist", page_icon="🦘", layout="wide")

# Session
ss = st.session_state
ss.setdefault("chat", [])
ss.setdefault("compare_ids", set())
ss.setdefault("merged_services", None)
ss.setdefault("user_ctx", {"age": "25-44", "state": "SA", "postcode": "5038", "lang": "English"})
ss.setdefault("last_items", [])

# Data helpers
def _active_services() -> List[Service]:
    return ss["merged_services"] or load_services()

def search_local(
    query: str,
    life_event: Optional[str],
    state: Optional[str],
    postcode: Optional[str],
    age_group: Optional[str],
    limit: int = 12
) -> List[Service]:
    services = _active_services()
    if state or postcode:
        services = filter_by_location(services, state, postcode)
    terms = expand_terms(query)
    ranked = sorted(services, key=lambda s: score(s, terms, life_event, age_group), reverse=True)
    return [s for s in ranked if score(s, terms, life_event, age_group) > 0][:limit]

def life_event_local(
    life_event: str,
    state: Optional[str],
    postcode: Optional[str],
    age_group: Optional[str],
    limit: int = 12
) -> List[Service]:
    services = [s for s in _active_services() if life_event in s.life_events]
    if state or postcode:
        services = filter_by_location(services, state, postcode)
    ranked = sorted(services, key=lambda s: score(s, [], life_event, age_group), reverse=True)
    return ranked[:limit]

# Sidebar
with st.sidebar:
    st.header("Personalisation")
    age = st.selectbox("Age group", AGE_GROUPS, index=AGE_GROUPS.index(ss.user_ctx["age"]))
    postcode = st.text_input("Postcode", value=ss.user_ctx["postcode"])
    auto_state = st.toggle("Auto detect state from postcode", value=True)
    if auto_state:
        detected = state_from_postcode(postcode)
        state = st.selectbox(
            "State or territory",
            [""] + STATE_CODES,
            index=([""] + STATE_CODES).index(detected) if detected in STATE_CODES else 1
        )
    else:
        state = st.selectbox(
            "State or territory",
            [""] + STATE_CODES,
            index=([""] + STATE_CODES).index(ss.user_ctx["state"]) if ss.user_ctx["state"] in STATE_CODES else 1
        )
    ss.user_ctx.update({"age": age, "state": state or "", "postcode": postcode or ""})

    st.divider()
    st.subheader("Upload dataset")
    up = st.file_uploader("CSV matching services_min.csv", type=["csv"])
    if up is not None:
        try:
            df = pd.read_csv(up)
            rows = [_row_to_service(dict(r)) for _, r in df.iterrows()]
            ss.merged_services = merge_services(load_services(), rows)
            st.success(f"Loaded {len(rows)} services")
        except Exception as e:
            st.error(f"Upload failed: {e}")
    st.divider()
    if st.button("Clear compare"):
        ss.compare_ids = set()

# Header
st.title("CivicAssist")
st.caption("Chat about your situation. I link you to the right government pages.")

# Card renderer
def render_card(svc: Service):
    st.markdown(
        f"<div style='border:1px solid #e5e7eb;border-radius:12px;padding:12px;margin-bottom:10px'>"
        f"<div><b>{svc.service}</b></div>"
        f"<div style='color:#4b5563;font-size:13px'>{svc.agency}</div>"
        f"<div style='margin-top:6px'>{svc.description}</div>"
        f"<div style='color:#4b5563;font-size:13px;margin-top:6px'>Eligibility: {svc.eligibility}</div>"
        f"<div style='margin-top:8px;font-size:12px;background:#f3f4f6;display:inline-block;padding:2px 8px;border-radius:999px'>"
        f"Source · <a href='{svc.link}' target='_blank' rel='noopener noreferrer'>{svc.dataset_source or 'Official site'}</a>"
        f"</div></div>",
        unsafe_allow_html=True
    )
    c1, c2 = st.columns(2)
    c2.link_button("Open official", url=svc.link)

# Chat brain
def chat_route(user_text: str):
    ents = extract_entities(user_text)
    if ents.get("postcode"):
        ss.user_ctx["postcode"] = ents["postcode"]
    if ents.get("age_group"):
        ss.user_ctx["age"] = ents["age_group"]
    if ents.get("state"):
        ss.user_ctx["state"] = ents["state"]

    intent = detect_intent(user_text)
    ev = nlu_event(user_text)

    state_opt = ss.user_ctx["state"] or None
    pc_opt = ss.user_ctx["postcode"] or None
    age_opt = ss.user_ctx["age"] or None

    services = _active_services()

    names = [s.service for s in services]
    picked = fuzzy_pick(user_text, names, cutoff=90)
    direct = next((s for s in services if s.service == picked), None) if picked else None

    missing = None
    if intent in ("eligibility", "how_to_apply", "payment_amount", "documents") and not direct and not ss.get("last_items"):
        missing = "service"

    if not ev and "job" in user_text.lower():
        ev = "Lost my job"

    if ev:
        items = life_event_local(ev, state_opt, pc_opt, age_opt)
        ss.last_items = items
        reply = build_reply(
            query=user_text,
            intent=intent,
            detected_event=ev,
            items=items,
            context=ss.user_ctx,
            direct_service=direct,
            missing=missing
        )
        return reply, items

    pool = services
    order = bm25_rank(user_text, [s.__dict__ for s in pool], k=12)
    items = [pool[i] for i in order]
    if state_opt or pc_opt:
        items = filter_by_location(items, state_opt, pc_opt)
    ss.last_items = items
    reply = build_reply(
        query=user_text,
        intent=intent,
        detected_event=None,
        items=items,
        context=ss.user_ctx,
        direct_service=direct,
        missing=missing
    )
    return reply, items

# Chat UI
for m in ss.chat:
    st.chat_message(m["role"]).write(m["content"])

prompt = st.chat_input("Tell me your situation or ask for a service")
if prompt:
    st.chat_message("user").write(prompt)
    ss.chat.append({"role": "user", "content": prompt})
    reply, items = chat_route(prompt)
    st.chat_message("assistant").write(reply)
    ss.chat.append({"role": "assistant", "content": reply})
    if items:
        st.subheader("Details")
        for svc in items[:6]:
            render_card(svc)

# Manual browse panels
with st.expander("Browse by life event"):
    ev = st.selectbox("Life event", LIFE_EVENTS, index=LIFE_EVENTS.index("Lost my job"))
    if st.button("Show"):
        items = life_event_local(ev, ss.user_ctx["state"] or None, ss.user_ctx["postcode"] or None, ss.user_ctx["age"] or None)
        if not items:
            st.info("No matches.")
        else:
            for s in items[:6]:
                render_card(s)

with st.expander("Search"):
    q = st.text_input("Keywords", placeholder="medicare, rent assistance, parental leave")
    if st.button("Search now"):
        items = search_local(q, None, ss.user_ctx["state"] or None, ss.user_ctx["postcode"] or None, ss.user_ctx["age"] or None)
        if not items:
            st.info("No matches.")
        else:
            for s in items[:6]:
                render_card(s)

st.caption("Advisory guidance. Confirm details on the official site before you apply.")
