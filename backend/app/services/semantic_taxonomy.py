"""Document-agnostic semantic taxonomy for retrieval, activation, and placement."""

from __future__ import annotations

from typing import Any

from app.services.document_graph_utils import tokenize_legal_text


SEMANTIC_TOPICS: dict[str, dict[str, Any]] = {
    "compensation": {
        "aliases": ["salary", "wage", "pay", "bonus", "commission", "stipend", "compensation"],
        "placement_topics": ["compensation", "payment"],
    },
    "benefits": {
        "aliases": [
            "benefit", "benefits", "food allowance", "meal allowance", "meal benefit",
            "lunch benefit", "lunch coupon", "lunch coupons", "gym membership",
        ],
        "placement_topics": ["compensation", "benefits"],
    },
    "reimbursement": {
        "aliases": [
            "reimbursement", "reimburse", "expense reimbursement", "internet reimbursement",
            "broadband reimbursement", "wifi reimbursement", "connectivity allowance",
            "travel reimbursement", "software license reimbursement", "home internet expense",
        ],
        "placement_topics": ["compensation", "payment", "benefits"],
    },
    "confidentiality": {
        "aliases": ["confidential", "confidentiality", "non disclosure", "non-disclosure", "nda", "trade secret"],
        "placement_topics": ["confidentiality", "security"],
    },
    "security": {
        "aliases": ["security", "password", "passwords", "secure", "access", "credentials", "keys", "authentication"],
        "placement_topics": ["security", "confidentiality", "compliance"],
    },
    "privacy": {
        "aliases": ["privacy", "personal data", "data protection", "data privacy", "customer data"],
        "placement_topics": ["privacy", "compliance", "confidentiality"],
    },
    "intellectual_property": {
        "aliases": ["intellectual property", "ip", "copyright", "patent", "trademark", "license", "software license"],
        "placement_topics": ["intellectual_property", "compliance"],
    },
    "termination": {
        "aliases": ["termination", "terminate", "expiration", "notice", "vacate", "move out", "move-out", "return upon termination"],
        "placement_topics": ["termination", "term"],
    },
    "compliance": {
        "aliases": ["compliance", "law", "regulation", "policy", "standard", "statutory", "legal requirement"],
        "placement_topics": ["compliance", "governing_law"],
    },
    "property": {
        "aliases": ["property", "equipment", "device", "asset", "premises", "furniture", "fixture", "damage", "pet", "pets"],
        "placement_topics": ["property", "property_rules", "maintenance"],
    },
    "insurance": {
        "aliases": ["insurance", "coverage", "insured", "policy limit"],
        "placement_topics": ["insurance", "liability"],
    },
    "payment": {
        "aliases": ["payment", "rent", "fee", "invoice", "billing", "charge", "deposit", "due date", "utility", "utilities"],
        "placement_topics": ["payment", "compensation"],
    },
    "tax": {
        "aliases": ["tax", "gst", "vat", "withholding", "tax increase", "charge increase"],
        "placement_topics": ["tax", "payment"],
    },
    "liability": {
        "aliases": ["liability", "damages", "indemnity", "indemnification", "negligence", "limitation of liability"],
        "placement_topics": ["liability", "insurance"],
    },
    "governing_law": {
        "aliases": ["governing law", "jurisdiction", "venue", "dispute", "arbitration"],
        "placement_topics": ["governing_law", "compliance"],
    },
    "remote_work": {
        "aliases": ["remote work", "work from home", "wfh", "hybrid work", "telework"],
        "placement_topics": ["remote_work", "employment", "performance"],
    },
}

LEGACY_TOPIC_ALIASES: dict[str, str] = {
    "employee_benefits": "benefits",
    "utilities": "payment",
    "pets": "property",
    "pet_policy": "property",
    "furniture_damage": "property",
    "property_alterations": "property",
    "appliance": "property",
    "security_deposit": "payment",
    "data_retention": "privacy",
    "return_or_destruction": "confidentiality",
    "return_of_property": "property",
    "survival_clause": "termination",
    "non_solicitation": "compliance",
    "injunctive_relief": "liability",
    "limitation_of_liability": "liability",
}


def normalize_topic(topic: str | None) -> str:
    value = str(topic or "").lower().strip().replace("-", "_").replace(" ", "_")
    return LEGACY_TOPIC_ALIASES.get(value, value)


def topic_aliases(topic: str) -> list[str]:
    canonical = normalize_topic(topic)
    aliases = list(SEMANTIC_TOPICS.get(canonical, {}).get("aliases", []))
    aliases.append(canonical.replace("_", " "))
    legacy = [old.replace("_", " ") for old, new in LEGACY_TOPIC_ALIASES.items() if new == canonical]
    return list(dict.fromkeys([*aliases, *legacy]))


def all_topic_phrases() -> dict[str, list[str]]:
    return {topic: topic_aliases(topic) for topic in SEMANTIC_TOPICS}


def keyword_score(text: str, topic: str) -> float:
    lower = text.lower()
    aliases = topic_aliases(topic)
    if any(alias.lower() in lower for alias in aliases):
        return 1.0
    tokens = set(tokenize_legal_text(text))
    alias_tokens = set(tokenize_legal_text(" ".join(aliases)))
    if not tokens or not alias_tokens:
        return 0.0
    return len(tokens & alias_tokens) / max(len(tokens), 1)


def detect_topics_keyword(text: str) -> list[str]:
    return sorted(topic for topic in SEMANTIC_TOPICS if keyword_score(text, topic) > 0)


def topic_boost_phrases(topics: list[str], limit_per_topic: int = 8) -> list[str]:
    phrases: list[str] = []
    for topic in topics:
        phrases.extend(topic_aliases(topic)[:limit_per_topic])
    return list(dict.fromkeys(phrases))


def placement_topics_for(topic: str) -> list[str]:
    canonical = normalize_topic(topic)
    configured = SEMANTIC_TOPICS.get(canonical, {}).get("placement_topics", [])
    return list(dict.fromkeys([canonical, *configured]))


def clause_activation_metadata(text: str, existing: dict[str, Any] | None = None) -> dict[str, Any]:
    existing = existing or {}
    topics = [normalize_topic(t) for t in existing.get("activation_topics", []) or []]
    topics.extend(detect_topics_keyword(text))
    topics = sorted(set(t for t in topics if t))
    keywords = list(existing.get("activation_keywords", []) or [])
    for topic in topics:
        keywords.extend(topic_aliases(topic)[:5])
    placement_topic = normalize_topic(existing.get("placement_topic") or (topics[0] if topics else "general"))
    return {
        "activation_topics": topics,
        "activation_keywords": list(dict.fromkeys(str(k) for k in keywords if str(k).strip())),
        "placement_topic": placement_topic,
    }
