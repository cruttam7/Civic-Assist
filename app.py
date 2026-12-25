"""The web page: streamlit run app.py"""

from __future__ import annotations

import streamlit as st

from civicassist import places, services
from civicassist.search import Index
from civicassist.services import Service

EXAMPLES = ("I lost my job", "Rent went up and I'm struggling", "I look after my mum full time")

st.set_page_config(page_title="CivicAssist", page_icon="🧭", layout="centered")


@st.cache_data
def default_services() -> list[Service]:
    return services.load()


@st.cache_data
def uploaded_services(content: bytes) -> list[Service]:
    return services.parse(content.decode("utf-8-sig").splitlines())


def card(service: Service) -> None:
    # Plain st.write / st.caption calls, never raw HTML: uploaded text is not trusted.
    with st.container(border=True):
        st.subheader(service.name)
        st.caption(service.agency)
        st.text(service.description)
        if service.eligibility:
            st.text(f"Who can get it: {service.eligibility}")
        st.link_button("Open the official page", service.link)


with st.sidebar:
    st.header("About you")
    postcode = st.text_input("Postcode", placeholder="5000", max_chars=4)
    home = places.state_from_postcode(postcode.strip())
    if postcode and not home:
        st.warning("That isn't an Australian postcode.")
    elif home:
        st.caption(f"Showing {home} and national services")

    st.divider()
    st.header("Use your own list")
    upload = st.file_uploader("CSV with the same columns", type="csv")

catalogue = default_services()
if upload is not None:
    try:
        catalogue = uploaded_services(upload.getvalue())
        st.sidebar.success(f"Loaded {len(catalogue)} services")
    except (ValueError, UnicodeDecodeError) as error:
        st.sidebar.error(f"Could not use that file: {error}")

st.title("CivicAssist")
st.write("Say what's going on in your own words. I'll point you to the right government service.")

ask, browse = st.tabs(["Ask", "Browse"])

with ask:
    question = st.text_input("What do you need help with?", key="question")

    def use(example: str) -> None:
        st.session_state.question = example

    if not question:
        for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES, strict=True):
            column.button(example, on_click=use, args=(example,), width="stretch")
    else:
        hits = Index(catalogue).search(question, places.state_in(question) or home)
        if not hits:
            st.info(
                "I couldn't match that to a service. Try other words, open Browse, "
                "or go to servicesaustralia.gov.au."
            )
        for hit in hits:
            card(hit.service)

with browse:
    event = st.selectbox("What has happened?", services.life_events(catalogue))
    for service in catalogue:
        if event in service.life_events and service.covers(home):
            card(service)

st.caption(
    "A student project, not a government website. Rules change, so check the official page "
    "before you apply."
)
