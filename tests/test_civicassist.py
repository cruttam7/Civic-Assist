from __future__ import annotations

import sys
from pathlib import Path

import pytest

from civicassist import places, services, text
from civicassist.__main__ import main
from civicassist.search import Index

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "eval"))

from run import evaluate  # noqa: E402


@pytest.fixture(scope="module")
def index() -> Index:
    return Index(services.load())


def top(index: Index, question: str, state: str | None = "SA") -> str | None:
    hits = index.search(question, state)
    return hits[0].service.id if hits else None


# ---------- search quality ----------


@pytest.mark.parametrize("which", ["dev", "holdout"])
def test_quality_does_not_drop(which: str) -> None:
    r = evaluate(which)
    assert r.first / r.asked >= 0.95
    assert r.refused / r.off_topic >= 0.75


def test_spelling_mistakes(index: Index) -> None:
    assert top(index, "medicair card") == "medicare"
    assert top(index, "child care subsidey") == "child_care_subsidy"


@pytest.mark.parametrize("question", ["", "   ", "???", "12345", "the and of", "💡"])
def test_nothing_to_go_on(index: Index, question: str) -> None:
    assert index.search(question) == []


def test_state_services_stay_in_their_state(index: Index) -> None:
    question = "concession for power bills"
    assert top(index, question, "SA") == "sa_cost_of_living_concession"
    assert top(index, question, "VIC") != "sa_cost_of_living_concession"


def test_closed_payment_is_gone(index: Index) -> None:
    """Dad and Partner Pay closed. Dads now use Parental Leave Pay."""
    assert all("Dad and Partner" not in s.name for s in index.services)
    assert top(index, "dad and partner pay for a newborn") == "paid_parental_leave"


# ---------- places ----------


@pytest.mark.parametrize(
    ("postcode", "state"),
    [("5038", "SA"), ("2601", "ACT"), ("2000", "NSW"), ("0800", "NT"), ("9999", "QLD")],
)
def test_postcodes(postcode: str, state: str) -> None:
    assert places.state_from_postcode(postcode) == state


@pytest.mark.parametrize("bad", ["", "500", "50000", "abcd", "0000", "٥٠٣٨"])
def test_bad_postcodes(bad: str) -> None:
    assert places.state_from_postcode(bad) is None


def test_state_in_a_sentence() -> None:
    assert places.state_in("bills in South Australia") == "SA"
    assert places.state_in("I live in WA") == "WA"
    assert places.state_in("postcode 3000") == "VIC"
    assert places.state_in("I need to act now") is None
    assert places.state_in("I arrived in 2024 with $5000") is None


# ---------- text ----------


def test_correct_leaves_short_and_unknown_words() -> None:
    assert text.correct("paymint", {"payment"}) == "payment"
    assert text.correct("rint", {"rent"}) is None
    assert text.correct("weather", {"water"}) is None


# ---------- the data file ----------

HEADER = "id,service,agency,description,link"


def test_bundled_services_are_complete() -> None:
    for s in services.load():
        assert s.description and s.eligibility and s.phrases and s.life_events
        assert s.link.split("/")[2].endswith(".gov.au")


@pytest.mark.parametrize(
    ("lines", "message"),
    [
        (["id,service", "a,b"], "missing column"),
        ([HEADER, "a,A,x,y,javascript:alert(1)"], "https"),
        ([HEADER, "a,A,x,y,https://a.au", "a,B,x,y,https://b.au"], "used twice"),
        ([HEADER, " ,,,,"], "required"),
    ],
)
def test_bad_files_are_refused(lines: list[str], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        services.parse(lines)


# ---------- command line and page ----------


def test_command_line(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["I", "lost", "my", "job"]) == 0
    assert "JobSeeker Payment" in capsys.readouterr().out
    assert main(["best", "pizza"]) == 1
    assert main([]) == 2


def test_page() -> None:
    testing = pytest.importorskip("streamlit.testing.v1")
    page = testing.AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not page.exception
    page.button[0].click().run()
    assert not page.exception
    assert page.subheader[0].value == "JobSeeker Payment"
    page.text_input(key="question").set_value("best pizza near me").run()
    assert "couldn't match" in page.info[0].value
