# ai.py
# Simple, safe AI helpers with an offline fallback.
# If you set OPENAI_API_KEY in your environment, the app will use it.
from __future__ import annotations
import os, requests, textwrap

def _offline_plain_english(service, user_ctx):
    lines = []
    lines.append(f"{service.service}: what it does")
    lines.append(service.description.strip() or "No summary")
    if service.eligibility:
        lines.append("Who is eligible")
        lines.append(service.eligibility.strip())
    if user_ctx.get("state"):
        lines.append(f"Location filter applied: {user_ctx['state']}")
    if user_ctx.get("postcode"):
        lines.append(f"Postcode filter applied: {user_ctx['postcode']}")
    lines.append(f"Check details on the official page: {service.link}")
    return "\n".join(lines)

def explain_service(service, user_ctx):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return _offline_plain_english(service, user_ctx)

    prompt = f"""
Summarise this government service in plain English for a citizen. Keep it under 120 words. Use short sentences.

Service name: {service.service}
Agency: {service.agency}
Description: {service.description}
Eligibility: {service.eligibility}
Jurisdiction: {service.jurisdiction}
States: {", ".join(service.states) if service.states else "All"}
Life events: {", ".join(service.life_events)}
Tags: {", ".join(service.tags)}
Official link: {service.link}

User context:
State: {user_ctx.get("state") or "unknown"}
Postcode: {user_ctx.get("postcode") or "unknown"}
Age group: {user_ctx.get("age") or "unknown"}

End with: "Source: {service.dataset_source}"
"""
    try:
        # OpenAI responses endpoint (JSON). Change model if needed.
        r = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": "gpt-4o-mini",
                "messages": [{"role": "user", "content": prompt.strip()}],
                "temperature": 0.2,
                "max_tokens": 220,
            },
            timeout=25,
        )
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return _offline_plain_english(service, user_ctx)

def translate(text, language):
    # Placeholder for multilingual demo.
    if language == "English":
        return text
    return f"[{language}] {text}"
