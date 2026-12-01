"""Week 1: three prompt patterns. Replace each TODO, then run `make check WEEK=1`.

Every function calls the model through the shared helper:

    llm.ask(prompt, system=..., temperature=...)   one system prompt + one question
    llm.chat(messages, temperature=...)            a full list of messages

Read LESSON.md first. The tests fake the model, so `make check` costs no free requests;
`make live WEEK=1` runs these functions against real OpenRouter models.
"""

from __future__ import annotations

from typing import Any

from exercises.common import llm  # noqa: F401  (you'll use llm.ask / llm.chat below)

CATEGORIES = ("card_issue", "loan_enquiry", "mobile_banking", "complaint", "other")
URGENCY_LEVELS = ("low", "medium", "high")


def explain(topic: str, audience: str) -> str:
    SYSTEM = "You are a helpful teacher. Use plain words and answer in 3 sentences or fewer."
    user_prompt = f"Explain {topic} to a {audience}."
    return llm.ask(user_prompt, system=SYSTEM, temperature=0)
    raise NotImplementedError("TODO: explain()")


def classify(message: str) -> str:
    reply = llm.ask(message, system=f"Reply with one of: {', '.join(CATEGORIES)}.", temperature=0)
    label = reply.strip().strip("\"'.").lower()
    return label if label in CATEGORIES else "other"
    raise NotImplementedError("TODO: classify()")


def extract(text: str) -> dict[str, Any]:
    import json
    import re

    SYSTEM = (
        "Extract customer details from the text and reply with a JSON object only, no markdown. "
        'Keys: "name" (string or null), "phone" (string or null), "issue" (string), '
        '"urgency" (one of "low", "medium", "high"). No extra keys.'
    )

    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": text},
    ]

    raw = llm.chat(messages, temperature=0)
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        messages += [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": "Reply with the JSON object only."},
        ]
        data = json.loads(llm.chat(messages, temperature=0))  # raises if still bad

    data = {k: data.get(k) for k in ("name", "phone", "issue", "urgency")}
    if data["urgency"] not in URGENCY_LEVELS:
        raise ValueError(f"Bad urgency: {data['urgency']!r}")
    return data
    raise NotImplementedError("TODO: extract()")
