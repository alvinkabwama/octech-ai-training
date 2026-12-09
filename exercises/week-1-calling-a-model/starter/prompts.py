from __future__ import annotations

import json
import re
from typing import Any

from exercises.common import llm  # noqa: F401  (you'll use llm.ask / llm.chat below)

CATEGORIES = ("card_issue", "loan_enquiry", "mobile_banking", "complaint", "other")
URGENCY_LEVELS = ("low", "medium", "high")


def explain(topic: str, audience: str) -> str:
    SYSTEM = "You are a helpful teacher. Use plain words and answer in 3 sentences or fewer."
    user_prompt = f"Explain {topic} to {audience}."
    return llm.ask(user_prompt, system=SYSTEM, temperature=0)
    


def classify(message: str) -> str:
    system = (
        "Classify the customer's message into exactly one category. "
        "Reply with the category name only.\n"
        "- card_issue: a problem with a physical bank card, such as a lost, "
        "declined, or ATM-captured card\n"
        "- loan_enquiry: a question about borrowing, loan terms, or loan eligibility\n"
        "- mobile_banking: a problem using the mobile banking app, including "
        "login or password problems\n"
        "- complaint: dissatisfaction with the bank or its service\n"
        "- other: anything that does not fit the categories above"
    )
    reply = llm.ask(message, system=system, temperature=0)
    label = reply.strip().strip("\"'.").lower()
    return label if label in CATEGORIES else "other"
    

def _parse(raw: str) -> dict[str, Any]:
    """Remove optional JSON fences, parse the reply, and validate its fields."""
    content = re.sub(
        r"\A```(?:json)?\s*|\s*```\Z",
        "",
        raw.strip(),
        flags=re.IGNORECASE,
    )

    try:
        data = json.loads(content)
    except json.JSONDecodeError as error:
        raise ValueError("The reply is not valid JSON.") from error

    if not isinstance(data, dict):
        raise ValueError("The reply must be a JSON object.")

    required = ("name", "phone", "issue", "urgency")
    if any(key not in data for key in required):
        raise ValueError("The reply is missing a required field.")

    if data["name"] is not None and not isinstance(data["name"], str):
        raise ValueError("Name must be a string or null.")
    if data["phone"] is not None and not isinstance(data["phone"], str):
        raise ValueError("Phone must be a string or null.")
    if not isinstance(data["issue"], str):
        raise ValueError("Issue must be a string.")
    if not isinstance(data["urgency"], str) or data["urgency"] not in URGENCY_LEVELS:
        raise ValueError("Urgency must be low, medium, or high.")

    return {key: data[key] for key in required}


def extract(text: str) -> dict[str, Any]:
    system = (
        "Extract name, phone, issue, and urgency from the user's text. "
        "Reply with a JSON object only, no markdown. Use exactly these fields: "
        "name (string or null), phone (string or null), issue (string), and "
        "urgency (low, medium, or high)."
    )

    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": text},
    ]

    raw = llm.chat(messages, temperature=0)
    try:
        return _parse(raw)
    except ValueError:
        retry_messages = [
            *messages,
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": "Your previous reply was invalid. Reply with valid JSON object only.",
            },
        ]

    retry_raw = llm.chat(retry_messages, temperature=0)
    try:
        return _parse(retry_raw)
    except ValueError as error:
        raise ValueError("The model returned invalid customer details after one retry.") from error
    
