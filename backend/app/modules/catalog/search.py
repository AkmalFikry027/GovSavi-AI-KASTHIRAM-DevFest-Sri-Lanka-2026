"""Bounded Unicode-aware term expansion for catalogue keyword search."""

from __future__ import annotations

import unicodedata

MAX_SEARCH_QUERY_LENGTH = 100
MAX_SEARCH_TERMS = 30
MAX_SEARCH_NGRAM = 3


def _tokens(value: str) -> list[str]:
    """Split text on punctuation while retaining Unicode combining marks."""
    tokens: list[str] = []
    current: list[str] = []
    for character in value.casefold():
        category = unicodedata.category(character)
        if category[0] in {"L", "N"} or category[0] == "M" and current:
            current.append(character)
        elif current:
            tokens.append("".join(current))
            current.clear()
    if current:
        tokens.append("".join(current))
    return tokens


def expand_search_terms(value: str) -> list[str]:
    """Return deterministic single-word and short phrase terms for Firestore.

    The Firestore query is limited to 30 OR terms. Query strings are capped at
    the same 100 characters exposed by the versioned REST endpoint.
    """
    tokens = _tokens(value[:MAX_SEARCH_QUERY_LENGTH])
    terms: list[str] = []
    seen: set[str] = set()

    for size in range(1, MAX_SEARCH_NGRAM + 1):
        for start in range(max(0, len(tokens) - size + 1)):
            term = " ".join(tokens[start : start + size])
            if term and term not in seen:
                seen.add(term)
                terms.append(term)
                if len(terms) == MAX_SEARCH_TERMS:
                    return terms
    return terms


def build_service_search_keywords(
    *,
    service_id: str,
    department_id: str,
    title: dict[str, object],
    description: dict[str, object],
    curated_keywords: list[str] | tuple[str, ...],
) -> list[str]:
    """Build the persisted search array from text plus reviewed synonyms."""
    source_texts = [service_id, department_id, *curated_keywords]
    for localized in (title, description):
        source_texts.extend(
            value for value in localized.values() if isinstance(value, str) and value.strip()
        )

    terms: set[str] = set()
    for source_text in source_texts:
        terms.update(expand_search_terms(source_text))
    return sorted(terms)
