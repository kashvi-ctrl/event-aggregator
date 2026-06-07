"""
Interactive CLI — the main demo interface for the project.

Run:  python cli.py

This is what you'd show in an interview or demo. It lets you:
  - Run the full pipeline (fetch + categorize)
  - Search with natural language
  - Browse all events
  - Filter by category or price
"""

import json
import os
import sys
from database import init_db, get_all_events, get_events_filtered, event_count
from search import search_with_fallback, print_results
from pipeline import run as run_pipeline


BANNER = """
╔══════════════════════════════════════════════╗
║       Local Event Aggregator  🗓             ║
║       DC / Maryland Area                     ║
╚══════════════════════════════════════════════╝
"""

MENU = """
  [1] Refresh events (fetch + AI categorize)
  [2] Search  →  natural language query
  [3] Browse all events
  [4] Filter by category
  [5] Free events only
  [q] Quit
"""


def print_event(e: dict, index: int | None = None) -> None:
    tags = []
    try:
        tags = json.loads(e.get("tags") or "[]")
    except Exception:
        pass

    price = "Free" if e.get("is_free") else (
        f"${e.get('price_min', 0):.0f}–${e.get('price_max', 0):.0f}"
        if e.get("price_max", 0) > e.get("price_min", 0)
        else f"${e.get('price_min', 0):.0f}+"
    )
    date = (e.get("start") or "TBD")[:10]
    prefix = f"  {index}." if index is not None else "  •"

    print(f"\n{prefix} {e['name']}")
    print(f"     📅 {date}  |  📍 {e.get('venue', 'TBD')}  |  💰 {price}")
    print(f"     🏷  {e.get('category', '')}  {tags}")
    if e.get("description"):
        print(f"     {e['description'][:120]}...")
    if e.get("url"):
        print(f"     🔗 {e['url']}")


def browse_all() -> None:
    events = get_all_events()
    if not events:
        print("\n  No events yet — run option [1] first.")
        return
    print(f"\n  All upcoming events ({len(events)} total):\n")
    for i, e in enumerate(events, 1):
        print_event(e, i)


def filter_by_category() -> None:
    events = get_all_events()
    categories = sorted(set(e.get("category", "Other") for e in events if e.get("category")))

    if not categories:
        print("\n  No events yet — run option [1] first.")
        return

    print("\n  Available categories:")
    for i, cat in enumerate(categories, 1):
        count = sum(1 for e in events if e.get("category") == cat)
        print(f"    [{i}] {cat} ({count})")

    choice = input("\n  Pick a number: ").strip()
    try:
        cat = categories[int(choice) - 1]
        filtered = get_events_filtered(category=cat)
        print(f"\n  {cat} events ({len(filtered)}):")
        for e in filtered:
            print_event(e)
    except (ValueError, IndexError):
        print("  Invalid choice.")


def free_events() -> None:
    events = get_events_filtered(is_free=True)
    if not events:
        print("\n  No free events found.")
        return
    print(f"\n  Free events ({len(events)}):")
    for e in events:
        print_event(e)


def nl_search() -> None:
    print("\n  Examples:")
    print('    "something chill this weekend under $20"')
    print('    "free outdoor events"')
    print('    "tech networking this week"')
    print('    "date night ideas"')
    query = input("\n  Search: ").strip()
    if not query:
        return
    results = search_with_fallback(query)
    print_results(results, query)


def main() -> None:
    print(BANNER)
    init_db()

    count = event_count()
    if count:
        print(f"  {count} events in database. Last fetch: ready to search.\n")
    else:
        print("  No events yet. Run option [1] to fetch and categorize.\n")

    while True:
        print(MENU)
        choice = input("  Choose: ").strip().lower()

        if choice == "1":
            print()
            run_pipeline()
        elif choice == "2":
            nl_search()
        elif choice == "3":
            browse_all()
        elif choice == "4":
            filter_by_category()
        elif choice == "5":
            free_events()
        elif choice in ("q", "quit", "exit"):
            print("\n  Bye!\n")
            sys.exit(0)
        else:
            print("  Unrecognized option.")

        input("\n  [Enter to continue]")


if __name__ == "__main__":
    main()
