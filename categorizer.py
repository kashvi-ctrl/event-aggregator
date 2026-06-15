"""
Phase 2 – AI categorization using the Anthropic API.

What this does:
  - Takes raw events from the RSS pipeline
  - Sends batches to Claude to:
      1. Normalize category tags (all sources use different terms)
      2. Extract structured fields RSS doesn't give us (price, indoor/outdoor, age range)
      3. Assign vibe tags for the NL search layer in phase 3
  - Updates the database with enriched fields
"""

import json
import os
import time
from dotenv import load_dotenv
load_dotenv()
from database import init_db, get_all_events, upsert_events


# ── Normalized category taxonomy ─────────────────────────────────────────────
# Phase 3's recommendation engine uses these, so they need to be consistent.
CATEGORIES = [
    "Music", "Arts & Culture", "Food & Drink", "Technology",
    "Outdoors & Nature", "Sports & Fitness", "Social & Networking",
    "Education & Workshops", "Comedy", "Family & Kids", "Community",
]

VIBE_TAGS = [
    "free", "cheap (under $20)", "date night", "family-friendly",
    "outdoor", "indoor", "daytime", "evening", "weekend",
    "chill", "high energy", "professional", "creative",
]


SYSTEM_PROMPT = f"""You are an event categorization assistant. Given a list of local events,
return structured JSON enriching each one.

For each event, output:
{{
  "id": "<original event id>",
  "category": "<one of: {', '.join(CATEGORIES)}>",
  "vibe_tags": ["<2-4 tags from: {', '.join(VIBE_TAGS)}>"],
  "is_free": <true|false>,
  "price_note": "<short price description or empty string>",
  "indoor_outdoor": "<indoor|outdoor|both|unknown>",
  "age_range": "<all ages|21+|18+|family|unknown>"
}}

Rules:
- Return ONLY a valid JSON array. No explanation, no markdown, no preamble.
- If you can't determine a field, use the default/unknown value.
- is_free is true only if the event is explicitly free or $0.
- vibe_tags should reflect the actual feel of the event, not just its category.
- For price_note, write something like "Free", "$5 entry", "$25-95", or "" if unknown.
"""


def _make_batch_prompt(events: list[dict]) -> str:
    lines = []
    for e in events:
        lines.append(json.dumps({
            "id": e["id"],
            "name": e["name"],
            "description": e["description"],
            "category_hint": e.get("category", ""),
            "price_min": e.get("price_min", 0),
            "is_free_hint": e.get("is_free", True),
            "venue": e.get("venue", ""),
        }))
    return "Categorize these events:\n\n" + "\n".join(lines)


def _call_claude(events_batch: list[dict]) -> list[dict]:
    """Call the Anthropic API to enrich a batch of events."""
    import urllib.request

    payload = json.dumps({
        "model": "claude-sonnet-4-6",
        "max_tokens": 1000,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": _make_batch_prompt(events_batch)}],
    }).encode()

    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "anthropic-version": "2023-06-01",
            "x-api-key": os.environ.get("ANTHROPIC_API_KEY", ""),
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read())

    raw = result["content"][0]["text"].strip()

    # Strip markdown fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw.strip())


def _merge_enrichment(event: dict, enriched: dict) -> dict:
    """Apply AI-generated fields back onto the event dict."""
    updated = event.copy()
    updated["category"] = enriched.get("category", event.get("category", "Community"))
    updated["tags"] = json.dumps(enriched.get("vibe_tags", []))
    updated["is_free"] = enriched.get("is_free", event.get("is_free", True))

    # Store extra fields in the description if not already there
    price_note = enriched.get("price_note", "")
    indoor_outdoor = enriched.get("indoor_outdoor", "unknown")
    age_range = enriched.get("age_range", "unknown")

    meta = []
    if price_note:
        meta.append(f"Price: {price_note}")
    if indoor_outdoor != "unknown":
        meta.append(f"Setting: {indoor_outdoor}")
    if age_range not in ("unknown", "all ages"):
        meta.append(f"Ages: {age_range}")

    if meta and updated.get("description"):
        updated["description"] = updated["description"].rstrip(".")
        updated["description"] += " | " + " · ".join(meta)

    return updated


def categorize(events: list[dict], batch_size: int = 8) -> list[dict]:
    """
    Enrich a list of events using Claude.
    Processes in batches to stay within token limits.
    Returns the enriched list.
    """
    if not events:
        return []

    enriched_all = []
    batches = [events[i:i+batch_size] for i in range(0, len(events), batch_size)]

    print(f"[categorizer] Enriching {len(events)} events in {len(batches)} batch(es)...")

    for i, batch in enumerate(batches):
        print(f"  Batch {i+1}/{len(batches)} ({len(batch)} events)...")
        try:
            enrichments = _call_claude(batch)

            # Build a lookup by id
            enrichment_map = {e["id"]: e for e in enrichments}

            for event in batch:
                enriched = enrichment_map.get(event["id"], {})
                if enriched:
                    enriched_all.append(_merge_enrichment(event, enriched))
                else:
                    print(f"    Warning: no enrichment returned for {event['id']}")
                    enriched_all.append(event)

        except Exception as ex:
            print(f"    Error in batch {i+1}: {ex} — keeping original data")
            enriched_all.extend(batch)

        if i < len(batches) - 1:
            time.sleep(0.5)  # be polite to the API

    return enriched_all


def run_categorization() -> None:
    """Pull all events from DB, enrich them, write back."""
    init_db()
    events = get_all_events()

    if not events:
        print("[categorizer] No events in database — run pipeline.py first")
        return

    print(f"[categorizer] Found {len(events)} events to enrich")
    enriched = categorize(events)
    upsert_events(enriched)
    print(f"[categorizer] Done — {len(enriched)} events updated in database")

    # Show a sample of what the tags look like
    print("\nSample enriched events:")
    for e in enriched[:4]:
        tags = json.loads(e.get("tags") or "[]")
        print(f"  {e['name'][:45]:<45}  [{e['category']}]  {tags}")


if __name__ == "__main__":
    run_categorization()
