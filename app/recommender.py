from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

TOKEN_RE = re.compile(r"[a-z0-9+#]+(?:\.[a-z0-9+#]+)?")

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "for", "from", "has", "have",
    "hiring", "i", "in", "is", "it", "job", "need", "of", "on", "or", "our",
    "role", "test", "tests", "the", "to", "we", "who", "with", "work", "works",
}

TYPE_TERMS = {
    "K": {"knowledge", "skill", "skills", "technical", "coding", "programming", "language"},
    "P": {"personality", "behavior", "behaviour", "opq", "motivational"},
    "A": {"aptitude", "ability", "cognitive", "numerical", "verbal", "reasoning"},
    "S": {"simulation", "simulate", "hands-on", "practical"},
    "B": {"situational", "judgement", "judgment", "biodata"},
    "C": {"competency", "competencies"},
    "D": {"development", "360"},
    "E": {"exercise", "exercises"},
}

SYNONYMS = {
    "developer": ["software", "programming", "coding", "java", "python", "javascript"],
    "engineer": ["engineering", "technical"],
    "stakeholder": ["communication", "interpersonal", "collaboration", "behavior"],
    "manager": ["management", "leadership", "supervisor"],
    "salesperson": ["sales", "account"],
    "support": ["customer", "service", "contact", "center"],
    "data": ["sql", "analytics", "analysis", "database"],
    "frontend": ["front", "javascript", "react", "angular", "html", "css"],
    "backend": ["java", "python", "sql", "api", "database"],
}


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


def wanted_types(query: str) -> set[str]:
    tokens = set(tokenize(query))
    matches: set[str] = set()
    for code, words in TYPE_TERMS.items():
        if tokens & words:
            matches.add(code)
    if {"technical", "developer", "engineer", "software", "java", "python", "sql"} & tokens:
        matches.add("K")
    return matches


def expand_query(query: str) -> list[str]:
    tokens = tokenize(query)
    expanded = list(tokens)
    for token in tokens:
        expanded.extend(SYNONYMS.get(token, []))
    return expanded


def record_text(record: dict[str, Any]) -> str:
    return " ".join(
        str(record.get(key, ""))
        for key in ("name", "description", "job_levels", "languages", "test_type", "duration")
    )


def score_record(record: dict[str, Any], query: str) -> float:
    q_tokens = expand_query(query)
    if not q_tokens:
        return 0.0
    doc_tokens = tokenize(record_text(record))
    doc_counts = Counter(doc_tokens)
    score = 0.0
    name = record.get("name", "").lower()
    description = record.get("description", "").lower()

    for token in q_tokens:
        if token in doc_counts:
            score += 1.0 + math.log1p(doc_counts[token])
        if token in name:
            score += 3.0
        elif token in description:
            score += 0.6

    types = wanted_types(query)
    record_types = set(str(record.get("test_type", "")).replace(" ", ""))
    if types:
        if record_types & types:
            score += 4.0
        else:
            score -= 1.5

    q_lower = query.lower()
    if "mid" in q_lower and "Mid-Professional" in str(record.get("job_levels", "")):
        score += 1.5
    if ("graduate" in q_lower or "entry" in q_lower) and (
        "Graduate" in str(record.get("job_levels", "")) or "Entry-Level" in str(record.get("job_levels", ""))
    ):
        score += 1.5
    if ("senior" in q_lower or "leader" in q_lower or "manager" in q_lower) and (
        "Manager" in str(record.get("job_levels", "")) or "Director" in str(record.get("job_levels", ""))
    ):
        score += 1.3
    return score


def rank_catalog(catalog: list[dict[str, Any]], query: str, limit: int = 10) -> list[dict[str, Any]]:
    ranked = [(score_record(record, query), record) for record in catalog]
    ranked = [(score, record) for score, record in ranked if score > 0]
    ranked.sort(key=lambda pair: (-pair[0], pair[1].get("name", "")))
    if not ranked:
        return []

    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    types = wanted_types(query)
    for _, record in ranked:
        name = record["name"]
        if name in seen:
            continue
        seen.add(name)
        results.append(record)
        if len(results) >= limit:
            break

    if "P" in types and not any("P" in r.get("test_type", "") for r in results):
        for _, record in ranked:
            if "P" in record.get("test_type", "") and record["name"] not in seen:
                results[-1] = record
                break
    return results[:limit]
