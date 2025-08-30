# conversational.py
from typing import List, Optional, Dict
from civicassist_core import Service

def readable_list(items: List[str]) -> str:
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + " and " + items[-1]

def next_steps(svc: Service) -> str:
    steps = []
    if "my.gov" in svc.link.lower() or "mygov" in svc.link.lower():
        steps.append("Sign in to myGov")
    steps.append("Open the official page")
    steps.append("Read eligibility")
    steps.append("Gather documents")
    steps.append("Apply online")
    return " ".join(f"{i+1}. {s}." for i, s in enumerate(steps))

def human_intro(context: Dict[str, str]) -> str:
    bits = []
    if context.get("state"):
        bits.append(f"{context['state']}")
    if context.get("postcode"):
        bits.append(f"postcode {context['postcode']}")
    if context.get("age"):
        bits.append(f"age group {context['age']}")
    if not bits:
        return "Here is what I found."
    return "Here is what I found for " + readable_list(bits) + "."

def summarize_services(services: List[Service], limit: int = 3) -> str:
    if not services:
        return "I did not find a match."
    head = services[:limit]
    lines = [f"- {s.service}. {s.agency}." for s in head]
    if len(services) > limit:
        lines.append(f"- And {len(services)-limit} more.")
    return "\n".join(lines)

def explain_intent(intent: str, svc: Service) -> str:
    if intent == "eligibility":
        return f"Eligibility for {svc.service}. {svc.eligibility or 'See the official page for details.'}"
    if intent == "how_to_apply":
        return f"How to apply for {svc.service}. {next_steps(svc)}"
    if intent == "payment_amount":
        return f"Payment amounts for {svc.service} depend on your details. Use the calculator on the official page."
    if intent == "documents":
        return f"Documents for {svc.service}. ID, residency, income, and medical evidence if relevant. Check the official page for the exact list."
    return f"{svc.service}. {svc.description}"

def friendly_empty(query: str) -> str:
    tips = [
        "Try short terms like jobseeker, rent assistance, medicare.",
        "Set your state or postcode on the left.",
        "Pick a life event if you prefer guided results."
    ]
    return "I did not find a match for your words. " + " ".join(tips)

def follow_up_missing(which: str) -> str:
    if which == "service":
        return "Which service do you mean? For example, JobSeeker Payment or Rent Assistance."
    return "Tell me the service you mean."

def build_reply(
    query: str,
    intent: str,
    detected_event: Optional[str],
    items: List[Service],
    context: Dict[str, str],
    direct_service: Optional[Service] = None,
    missing: Optional[str] = None
) -> str:
    if missing:
        return follow_up_missing(missing)

    if direct_service and intent != "find_services":
        intro = f"Got it. You asked about {direct_service.service}."
        body = explain_intent(intent, direct_service)
        return f"{intro} {body}"

    if detected_event:
        if not items:
            return friendly_empty(query)
        intro = f"{detected_event}. {human_intro(context)}"
        body = summarize_services(items)
        return f"{intro}\n{body}"

    if not items:
        return friendly_empty(query)

    intro = human_intro(context)
    body = summarize_services(items)
    return f"{intro}\n{body}"
