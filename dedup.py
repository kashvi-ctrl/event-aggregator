"""
Deduplication logic.

The same event often appears across multiple APIs — e.g. a concert
listed on both Eventbrite and Ticketmaster. This module identifies
duplicates using a fuzzy fingerprint (normalized name + date) and
keeps the richest version of each event.
"""

import re
from datetime import datetime


def _normalize_name(name: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    name = name.lower()
    name = re.sub(r"[^\w\s]", "", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name


def _date_key(start: str) -> str:
    """Extract YYYY-MM-DD from an ISO datetime string."""
    if not start:
        return ""
    try:
        return datetime.fromisoformat(start).strftime("%Y-%m-%d")
    except ValueError:
        return start[:10]


def _fingerprint(event: dict) -> str:
    """
    Unique-ish key for an event.
    Two events with the same normalized name on the same date are
    considered duplicates regardless of source.
    """
    return f"{_normalize_name(event['name'])}|{_date_key(event['start'])}"


def _richness_score(event: dict) -> int:
    """
    Score how much useful info an event record has.
    When deduplicating, we keep the highest-scoring version.
    """
    score = 0
    if event.get("description"):
        score += len(event["description"])
    if event.get("venue"):
        score += 10
    if event.get("price_min", 0) > 0 or event.get("price_max", 0) > 0:
        score += 5
    if event.get("url"):
        score += 5
    return score


def deduplicate(events: list[dict]) -> list[dict]:
    """
    Remove duplicate events across sources.
    Keeps the version with the most complete data.
    Returns a list sorted by start date.
    """
    seen: dict[str, dict] = {}

    for event in events:
        fp = _fingerprint(event)
        if fp not in seen:
            seen[fp] = event
        else:
            # Keep whichever version is richer
            if _richness_score(event) > _richness_score(seen[fp]):
                # Merge: keep new base but preserve source info from both
                merged = event.copy()
                merged["source"] = f"{seen[fp]['source']}+{event['source']}"
                seen[fp] = merged

    deduped = list(seen.values())

    # Sort by start date, unknown dates go last
    deduped.sort(key=lambda e: e.get("start") or "9999")

    print(f"[dedup] {len(events)} events → {len(deduped)} after deduplication")
    return deduped
