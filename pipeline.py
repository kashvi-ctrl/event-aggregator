"""
Main pipeline — run this to fetch, deduplicate, and store events.

Usage:
    python pipeline.py              # uses .env config
    python pipeline.py --radius 10  # override radius
"""

import os
from dotenv import load_dotenv

load_dotenv()

from fetchers import rss
from dedup import deduplicate
from database import init_db, upsert_events, get_all_events, event_count
from categorizer import categorize


def run() -> list[dict]:
    print(f"\n{'='*50}")
    print(f"  Event Aggregator Pipeline")
    print(f"  Sources: RSS/iCal feeds (no API keys needed)")
    print(f"{'='*50}\n")

    # 1. Fetch from all RSS sources
    all_events = rss.fetch()
    print(f"\n[pipeline] Total fetched: {len(all_events)} events\n")

    # 2. Deduplicate
    clean_events = deduplicate(all_events)

    # 3. AI categorization
    print("\n[pipeline] Running AI categorization...")
    enriched_events = categorize(clean_events)

    # 4. Store
    init_db()
    upsert_events(enriched_events)

    print(f"\n[pipeline] Done — {event_count()} events in database\n")
    return enriched_events


def print_summary(events: list[dict]) -> None:
    print(f"\n{'='*50}")
    print(f"  {len(events)} upcoming events near you")
    print(f"{'='*50}")

    by_category: dict[str, list] = {}
    for e in events:
        cat = e.get("category") or "Other"
        by_category.setdefault(cat, []).append(e)

    for cat, evts in sorted(by_category.items()):
        print(f"\n  {cat} ({len(evts)})")
        for e in evts:
            price = "Free" if e.get("is_free") else f"${e.get('price_min', 0):.0f}+"
            date = (e.get("start") or "")[:10]
            print(f"    • {e['name'][:50]:<50}  {date}  {price}")
            print(f"      {e.get('venue', '')}")


if __name__ == "__main__":
    events = run()
    print_summary(events)
