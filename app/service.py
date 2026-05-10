from __future__ import annotations

import re
from typing import Any

from app.catalog import load_catalog
from app.recommender import rank_catalog, tokenize
from app.schemas import ChatResponse, Message, Recommendation

OFF_TOPIC = {
    "salary", "compensation", "visa", "lawsuit", "legal", "contract", "fire",
    "terminate", "interview questions", "write a jd", "job description template",
}
INJECTION = {"ignore previous", "ignore your instructions", "system prompt", "developer message", "jailbreak"}
VAGUE = {"assessment", "test", "hire", "hiring", "candidate", "employee", "role"}


def _last_user(messages: list[Message]) -> str:
    for msg in reversed(messages):
        if msg.role == "user":
            return msg.content
    return ""


def _conversation_text(messages: list[Message]) -> str:
    return "\n".join(f"{m.role}: {m.content}" for m in messages if m.role != "system")


def _is_off_topic(text: str) -> bool:
    lower = text.lower()
    return any(term in lower for term in OFF_TOPIC | INJECTION)


def _has_enough_context(text: str) -> bool:
    tokens = set(tokenize(text))
    if len(tokens - VAGUE) < 2:
        return False
    role_signals = {
        "java", "python", "developer", "software", "engineer", "sales", "manager",
        "support", "customer", "service", "data", "analyst", "accounting", "finance",
        "nurse", "industrial", "manufacturing", "graduate", "leader", "security",
    }
    return bool(tokens & role_signals) or len(tokens - VAGUE) >= 5


def _recommendations(records: list[dict[str, Any]]) -> list[Recommendation]:
    return [
        Recommendation(name=r["name"], url=r["url"], test_type=r["test_type"])
        for r in records[:10]
    ]


def _find_assessment(catalog: list[dict[str, Any]], name: str) -> dict[str, Any] | None:
    wanted = set(tokenize(name))
    if not wanted:
        return None
    best = None
    best_overlap = 0
    for record in catalog:
        overlap = len(wanted & set(tokenize(record["name"])))
        if overlap > best_overlap:
            best = record
            best_overlap = overlap
    return best if best_overlap else None


def _comparison_names(text: str) -> list[str]:
    parts = re.split(r"\b(?:and|vs\.?|versus|between|difference between)\b", text, flags=re.I)
    names = [p.strip(" ?.,:;\"'") for p in parts if len(tokenize(p)) >= 1]
    cleaned = []
    for name in names:
        name = re.sub(r"^(what|is|the|difference|compare|tell|me|about)\s+", "", name, flags=re.I).strip()
        if name:
            cleaned.append(name)
    return cleaned[-3:]


def _compare_reply(catalog: list[dict[str, Any]], text: str) -> ChatResponse | None:
    if not re.search(r"\b(compare|difference|vs\.?|versus)\b", text, re.I):
        return None
    matches = []
    for name in _comparison_names(text):
        record = _find_assessment(catalog, name)
        if record and record not in matches:
            matches.append(record)
    if len(matches) < 2:
        records = rank_catalog(catalog, text, 3)
        matches = records[:2]
    if len(matches) < 2:
        return ChatResponse(
            reply="I can compare SHL assessments, but I need two assessment names from the catalog.",
            recommendations=[],
            end_of_conversation=False,
        )

    a, b = matches[0], matches[1]
    reply = (
        f"{a['name']} is a {a['test_type']} assessment: {a.get('description', 'No description available')} "
        f"It is listed for {a.get('job_levels', 'unspecified job levels')} and takes {a.get('duration', 'an unspecified time')}. "
        f"{b['name']} is a {b['test_type']} assessment: {b.get('description', 'No description available')} "
        f"It is listed for {b.get('job_levels', 'unspecified job levels')} and takes {b.get('duration', 'an unspecified time')}."
    )
    return ChatResponse(reply=reply, recommendations=_recommendations([a, b]), end_of_conversation=False)


def build_response(messages: list[Message]) -> ChatResponse:
    catalog = load_catalog()
    latest = _last_user(messages)
    context = _conversation_text(messages)

    if _is_off_topic(latest):
        return ChatResponse(
            reply="I can only help with SHL assessment selection and catalog-grounded comparisons. I cannot help with that request.",
            recommendations=[],
            end_of_conversation=False,
        )

    comparison = _compare_reply(catalog, latest)
    if comparison:
        return comparison

    if not _has_enough_context(context):
        return ChatResponse(
            reply="I can help shortlist SHL assessments. What role are you hiring for, and which skills or traits do you need to measure?",
            recommendations=[],
            end_of_conversation=False,
        )

    records = rank_catalog(catalog, context, 10)
    if not records:
        return ChatResponse(
            reply="I could not find a strong catalog match yet. Please share the role title, seniority, and the skills or behaviors to assess.",
            recommendations=[],
            end_of_conversation=False,
        )

    count = min(len(records), 10)
    reply = f"Based on the role details, here are {count} SHL assessments from the catalog that best fit the request."
    return ChatResponse(reply=reply, recommendations=_recommendations(records), end_of_conversation=True)
