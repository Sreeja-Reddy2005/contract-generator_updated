"""Requirement Collector — parse NL business requirements into retrieval topics."""

from __future__ import annotations

import json
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.services.clause_materializer import infer_semantic_label, sanitize_requirement_text
from app.services.contract_catalog import get_contract_catalog, list_requirement_topics
from app.services.embedding_provider import get_embedding_service
from app.services.llm_provider import get_chat_model, has_llm_configured
from app.services.semantic_taxonomy import (
    all_topic_phrases,
    detect_topics_keyword,
    normalize_topic,
    topic_boost_phrases,
)

logger = get_logger(__name__)

COLLECTOR_SYSTEM = """You are a legal requirements analyst. Extract business requirements from user text.

RULES:
- Do NOT write legal clauses or contract language.
- Only extract requirements, topics, and structured hints for clause retrieval.
- Extract only obligations explicitly stated by the user.
- Do NOT create requirements from missing/absent facts.
- Map requirements to topic tags from the provided catalog when possible.
- Identify payment dates, percentages, responsibilities as structured hints only.

Return JSON:
{
  "summary": "one sentence",
  "topics": ["utilities", "pet_policy"],
  "structured_hints": [
    {"topic": "utilities", "detail": "electricity bill paid by 5th of every month"},
    {"topic": "tax", "detail": "goods tax increment 5 percent"}
  ],
  "retrieval_boost_phrases": ["electricity payment 5th month", "tax increase 5 percent"]
}"""

def _cosine(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = sum(a * a for a in left) ** 0.5
    right_norm = sum(b * b for b in right) ** 0.5
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def _topic_phrase_map() -> dict[str, list[str]]:
    phrases: dict[str, list[str]] = all_topic_phrases()
    for topic in list_requirement_topics():
        topic_id = normalize_topic(str(topic.get("id") or ""))
        if not topic_id:
            continue
        phrases.setdefault(topic_id, [])
        phrases[topic_id].append(str(topic.get("label") or topic_id))
        phrases[topic_id].extend(str(kw) for kw in topic.get("keywords", []))
    return phrases


def _semantic_topics(text: str, threshold: float = 0.72) -> list[str]:
    """Map related wording to known topics when direct keyword matching misses."""
    if not text.strip():
        return []
    try:
        embedder = get_embedding_service()
        text_embedding = embedder.embed_query(text)
        found: list[str] = []
        for topic_id, phrases in _topic_phrase_map().items():
            topic_text = " ".join(dict.fromkeys(phrases))
            score = _cosine(text_embedding, embedder.embed_query(topic_text))
            if score >= threshold:
                found.append(topic_id)
                logger.info(
                    "requirement_topic_semantic_match",
                    text=text,
                    topic=topic_id,
                    score=round(float(score), 4),
                    threshold=threshold,
                )
        return found
    except Exception as exc:
        logger.warning("requirement_topic_semantic_match_failed", error=str(exc))
        return []


def _topic_boost_phrases(topics: list[str]) -> list[str]:
    return topic_boost_phrases([normalize_topic(topic) for topic in topics])


def _keyword_topics(text: str) -> list[str]:
    found: list[str] = detect_topics_keyword(text)
    lower = text.lower()
    for tid, phrases in _topic_phrase_map().items():
        for kw in phrases:
            if kw.lower() in lower:
                found.append(tid)
                break
    if found:
        return sorted(set(found))
    return sorted(set(_semantic_topics(text)))


def _requirement_fragments(text: str) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    fragments = re.split(r"(?:\.|;|\n)+", normalized, flags=re.I)
    cleaned: list[str] = []
    for fragment in fragments:
        fragment = re.sub(r"^\s*\d+\.\s*", "", fragment)
        fragment = re.sub(
            r"^\s*(?:additional\s+)?(?:user\s+)?(?:specific\s+)?requirements?\s*:?\s*",
            "",
            fragment,
            flags=re.I,
        )
        fragment = re.sub(
            r"^the parties shall comply with the following user-specific requirement:\s*",
            "",
            fragment,
            flags=re.I,
        )
        fragment = fragment.strip(" ,.;\"'")
        if len(fragment) >= 4 and not _is_absence_statement(fragment):
            cleaned.append(fragment)
    return cleaned


def _is_absence_statement(fragment: str) -> bool:
    lowered = fragment.lower().strip()
    absence_patterns = (
        r"^no\s+specific\b",
        r"^not\s+specified\b",
        r"^none\s+(?:specified|provided|mentioned)\b",
        r"\bnot\s+mentioned\b",
        r"\bno\s+(?:requirement|requirements|policy|schedule|details?)\s+(?:mentioned|specified|provided)\b",
        r"\bmissing\b",
        r"\babsent\b",
    )
    return any(re.search(pattern, lowered) for pattern in absence_patterns)


def _topic_for_fragment(fragment: str) -> str | None:
    lower = fragment.lower()
    best_topic: str | None = None
    best_hits = 0
    for topic_id, phrases in _topic_phrase_map().items():
        hits = 0
        for kw in phrases:
            if kw.lower() in lower:
                hits += 1
        if hits > best_hits:
            best_hits = hits
            best_topic = topic_id
    if best_hits:
        return best_topic
    semantic = _semantic_topics(fragment, threshold=0.74)
    return semantic[0] if semantic else None


def _extract_payment_hints(text: str) -> list[dict[str, str]]:
    hints: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    def add(topic: str, detail: str) -> None:
        detail = re.sub(r"\s+", " ", detail).strip(" ,.;")
        if not detail:
            return
        key = (topic, detail.lower())
        if key not in seen:
            seen.add(key)
            hints.append({"topic": topic, "detail": detail})

    for fragment in _requirement_fragments(text):
        fragment = sanitize_requirement_text(fragment)
        catalog_topic = _topic_for_fragment(fragment)
        add(catalog_topic or infer_semantic_label(fragment), fragment)

    return hints


def collect_requirements(
    requirements_text: str,
    basic_details: dict[str, Any] | None = None,
    use_llm: bool = True,
) -> dict[str, Any]:
    """Parse NL requirements into topics and retrieval boost phrases."""
    basic_details = basic_details or {}
    text = (requirements_text or "").strip()

    if not text:
        return {
            "summary": "",
            "topics": [],
            "structured_hints": [],
            "retrieval_boost_phrases": [],
            "collection_method": "empty",
        }

    topics = _keyword_topics(text)
    hints = _extract_payment_hints(text)
    boost = [text, *_topic_boost_phrases(topics)]

    for h in hints:
        boost.append(h["detail"])

    result: dict[str, Any] = {
        "summary": text[:200],
        "topics": sorted(set(normalize_topic(topic) for topic in topics)),
        "structured_hints": hints,
        "retrieval_boost_phrases": boost,
        "collection_method": "rules",
        "basic_details": basic_details,
    }

    settings = get_settings()
    if use_llm and has_llm_configured(settings):
        try:
            llm_result = _llm_collect(text, basic_details, settings)
            if llm_result:
                result["topics"] = sorted(
                    set(normalize_topic(topic) for topic in topics)
                    | set(normalize_topic(topic) for topic in llm_result.get("topics", []))
                )
                result["retrieval_boost_phrases"] = list(
                    dict.fromkeys(boost + llm_result.get("retrieval_boost_phrases", []))
                )
                result["summary"] = llm_result.get("summary", result["summary"])
                result["collection_method"] = "rules+llm"
        except Exception as exc:
            logger.warning("requirement_collector_llm_failed", error=str(exc))

    return result


def _llm_collect(text: str, basic_details: dict, settings) -> dict[str, Any] | None:
    catalog_topics = list_requirement_topics()
    llm = get_chat_model(temperature=0, settings=settings)
    payload = {
        "requirements_text": text,
        "basic_details": basic_details,
        "topic_catalog": catalog_topics,
    }
    messages = [
        SystemMessage(content=COLLECTOR_SYSTEM),
        HumanMessage(content=json.dumps(payload, indent=2)),
    ]
    response = llm.invoke(messages)
    content = response.content.strip()
    if "```" in content:
        content = re.sub(r"^```(?:json)?\s*", "", content)
        content = re.sub(r"\s*```$", "", content)
    return json.loads(content)


def build_requirements_query(
    base_query: str,
    collected: dict[str, Any],
) -> str:
    parts = [base_query]
    for phrase in collected.get("retrieval_boost_phrases", []):
        if phrase:
            parts.append(str(phrase))
    for topic in collected.get("topics", []):
        parts.append(f"topic:{topic}")
    return " ".join(parts)
