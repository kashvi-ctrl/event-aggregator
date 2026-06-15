"""
Phase 3 – Natural language search using Claude.

Examples of queries this handles:
  "something chill this weekend under $20"
  "free outdoor events near me"
  "things to do with family on Saturday"
  "tech events or networking this week"
  "date night ideas that aren't too expensive"

How it works:
  1. Load all events from the database
  2. Send the user's query + event summaries to Claude
  3. Claude ranks and filters, returns matching event IDs with reasoning
  4. We fetch and display the full event records
"""

import json
import os
from dotenv import load_dotenv
load_dotenv()
from database import init_db, get_all_events


SEARCH_SYSTEM_PROMPT = """You are a local event recommendation assistant for the DC/Maryland area.
Given a natural language query and a list of upcoming events, return the best matches.

Respond ONLY with a valid JSON array (no markdown, no explanation) in this format:
[
  {
    "id": "<event id>",
    "score": <1-10 relevance score>,
    "reason": "<one sentence why this matches the query>"
  }
]

Rules:
- Include only events that genuinely match the query. Don't force matches.
- Score 8-10: strong match. Score 5-7: decent match. Below 5: skip it.
- Consider vibe tags, category, price, and description when matching.
- For time-based queries ("this weekend", "Saturday"), use the event's start date.
- Return results sorted by score descending.
- Max 6 results.
"""


def _format_events_for_prompt(events: list[dict]) -> str:
    """Summarize events compactly for the prompt."""
    lines = []
    for e in events:
        tags = []
        try:
            tags = json.loads(e.get("tags") or "[]")
        except Exception:
            pass

        lines.append(json.dumps({
            "id": e["id"],
            "name": e["name"],
            "description": (e.get("description") or "")[:200],
            "category": e.get("category", ""),
            "vibe_tags": tags,
            "is_free": bool(e.get("is_free")),
            "price_min": e.get("price_min", 0),
            "start": e.get("start", ""),
            "venue": e.get("venue", ""),
        }))

    return "\n".join(lines)


def _call_claude_search(query: str, events: list[dict]) -> list[dict]:
    """Send query + events to Claude, get ranked matches back."""
    import urllib.request

    events_text = _format_events_for_prompt(events)
    user_message = f'Query: "{query}"\n\nEvents:\n{events_text}'

    payload = json.dumps({
        "model": "claude-sonnet-4-6",
        "max_tokens": 1000,
        "system": SEARCH_SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": user_message}],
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
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw.strip())


def search(query: str, events: list[dict] | None = None) -> list[dict]:
    """
    Run a natural language search over events.

    Args:
        query: plain English query from the user
        events: list of event dicts (loads from DB if not provided)

    Returns:
        list of matching event dicts, enriched with 'score' and 'reason'
    """
    if events is None:
        init_db()
        events = get_all_events()

    if not events:
        print("[search] No events in database — run pipeline.py first")
        return []

    print(f'[search] Searching {len(events)} events for: "{query}"')

    try:
        matches = _call_claude_search(query, events)
    except Exception as e:
        print(f"[search] Claude call failed: {e}")
        return []

    # Build lookup and attach score/reason
    event_map = {e["id"]: e for e in events}
    results = []

    for match in matches:
        event = event_map.get(match["id"])
        if event:
            enriched = event.copy()
            enriched["score"] = match.get("score", 0)
            enriched["reason"] = match.get("reason", "")
            results.append(enriched)

    return results


def print_results(results: list[dict], query: str) -> None:
    print(f'\n{"="*54}')
    print(f'  Results for: "{query}"')
    print(f'{"="*54}')

    if not results:
        print("  No matches found.")
        return

    for r in results:
        tags = []
        try:
            tags = json.loads(r.get("tags") or "[]")
        except Exception:
            pass

        price = "Free" if r.get("is_free") else f"${r.get('price_min', 0):.0f}+"
        date = (r.get("start") or "")[:10]
        score = r.get("score", "?")

        print(f"\n  [{score}/10] {r['name']}")
        print(f"         {date}  ·  {r.get('venue', '')}  ·  {price}")
        print(f"         {r.get('category', '')}  {tags}")
        print(f"         → {r.get('reason', '')}")
        if r.get("url"):
            print(f"         {r['url']}")


# ── Demo mode (mock results when API key not set) ─────────────────────────────

MOCK_RESULTS = {
    "free": [
        {"name": "Columbia Jazz Night at Merriweather District", "score": 9,
         "reason": "Free outdoor music event, exactly matches the query."},
        {"name": "DC Jazz Festival – Opening Night", "score": 8,
         "reason": "Free jazz event in the area, strong match."},
        {"name": "Smithsonian Free Museum Day", "score": 7,
         "reason": "Free entry to all Smithsonian museums, great free option."},
    ],
    "outdoor": [
        {"name": "Maryland Hiking Club – Patuxent Trail", "score": 10,
         "reason": "Outdoor hiking event, perfect match."},
        {"name": "Columbia Jazz Night at Merriweather District", "score": 7,
         "reason": "Outdoor venue, music in the open air."},
    ],
    "default": [
        {"name": "DC Tech Meetup – AI in Product Management", "score": 8,
         "reason": "Tech/professional networking, matches general interest."},
        {"name": "Columbia Board Game Night", "score": 7,
         "reason": "Social, chill, free — good default recommendation."},
    ],
}


def search_with_fallback(query: str) -> list[dict]:
    """Search with mock fallback if API unavailable."""
    init_db()
    events = get_all_events()

    try:
        results = search(query, events)
        if results:
            return results
    except Exception:
        pass

    # Mock fallback
    print("[search] API unavailable — returning mock results")
    q = query.lower()
    if "free" in q:
        mock = MOCK_RESULTS["free"]
    elif "outdoor" in q or "outside" in q or "hik" in q:
        mock = MOCK_RESULTS["outdoor"]
    else:
        mock = MOCK_RESULTS["default"]

    event_map = {e["name"]: e for e in events}
    results = []
    for m in mock:
        event = event_map.get(m["name"])
        if event:
            enriched = event.copy()
            enriched["score"] = m["score"]
            enriched["reason"] = m["reason"]
            results.append(enriched)

    return results


if __name__ == "__main__":
    import sys

    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "free events this weekend"
    results = search_with_fallback(query)
    print_results(results, query)
