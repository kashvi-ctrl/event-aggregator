"""
RSS/Atom feed fetcher.
Pulls from all sources in rss_sources.py using feedparser.
No API keys required — all feeds are publicly accessible.

Install: pip install feedparser
"""

import re
import hashlib
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser

from .rss_sources import SOURCES


def _parse_date(entry) -> str:
    """Try multiple date fields feedparser might populate."""
    for field in ("published_parsed", "updated_parsed", "created_parsed"):
        val = getattr(entry, field, None)
        if val:
            try:
                dt = datetime(*val[:6], tzinfo=timezone.utc)
                return dt.strftime("%Y-%m-%dT%H:%M:%S")
            except Exception:
                pass

    # Fallback: raw string fields
    for field in ("published", "updated"):
        raw = getattr(entry, field, None)
        if raw:
            try:
                dt = parsedate_to_datetime(raw)
                return dt.strftime("%Y-%m-%dT%H:%M:%S")
            except Exception:
                pass

    return ""


def _clean_html(text: str) -> str:
    """Strip HTML tags and collapse whitespace."""
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:400]


def _make_id(source_name: str, entry_id: str, title: str) -> str:
    """Generate a stable ID for an event even if the feed doesn't provide one."""
    raw = f"{source_name}|{entry_id or title}"
    return "rss_" + hashlib.md5(raw.encode()).hexdigest()[:12]


def fetch_source(source: dict) -> list[dict]:
    """Parse a single RSS source and return normalized events."""
    url = source["url"]
    name = source["name"]

    try:
        feed = feedparser.parse(url)
    except Exception as e:
        print(f"  [rss:{name}] Parse error: {e}")
        return []

    if feed.bozo and not feed.entries:
        print(f"  [rss:{name}] Feed error or empty: {feed.bozo_exception}")
        return []

    events = []
    for entry in feed.entries:
        title = getattr(entry, "title", "") or "Untitled"
        description = _clean_html(
            getattr(entry, "summary", "")
            or getattr(entry, "content", [{}])[0].get("value", "")
        )
        link = getattr(entry, "link", "")
        entry_id = getattr(entry, "id", "") or link
        start = _parse_date(entry)

        events.append({
            "id": _make_id(name, entry_id, title),
            "name": title,
            "description": description,
            "start": start,
            "end": "",
            "url": link,
            "venue": source["region"],
            "price_min": 0.0,
            "price_max": 0.0,
            "is_free": True,   # RSS rarely has price data; AI layer will refine in phase 2
            "category": source["category"],
            "source": name,
        })

    return events


def fetch_all() -> list[dict]:
    """Fetch from all configured RSS sources."""
    all_events = []

    for source in SOURCES:
        print(f"  [rss] Fetching: {source['name']} ...")
        events = fetch_source(source)
        print(f"         → {len(events)} items")
        all_events += events

    return all_events


# ── Mock data (used when feeds return nothing) ────────────────────────────────

MOCK_EVENTS = [
    {
        "id": "rss_mock_001",
        "name": "Columbia Jazz Night at Merriweather District",
        "description": "Live jazz featuring local artists. Free and open to the public.",
        "start": "2026-06-14T19:00:00",
        "end": "2026-06-14T22:00:00",
        "url": "https://merriweathermusic.com/mock",
        "venue": "Columbia, MD",
        "price_min": 0.0,
        "price_max": 0.0,
        "is_free": True,
        "category": "Music",
        "source": "Merriweather Post Pavilion",
    },
    {
        "id": "rss_mock_002",
        "name": "Howard County Food Truck Festival",
        "description": "20+ food trucks, live music, and activities at Centennial Park.",
        "start": "2026-06-21T11:00:00",
        "end": "2026-06-21T17:00:00",
        "url": "https://patch.com/maryland/columbia/mock",
        "venue": "Ellicott City, MD",
        "price_min": 5.0,
        "price_max": 5.0,
        "is_free": False,
        "category": "Food & Drink",
        "source": "Patch Columbia MD",
    },
    {
        "id": "rss_mock_003",
        "name": "DC Tech Meetup – AI in Product Management",
        "description": "Panel discussion on how PMs are integrating AI tools into product workflows. Free to attend.",
        "start": "2026-06-18T18:30:00",
        "end": "2026-06-18T21:00:00",
        "url": "https://meetup.com/dc-tech/mock",
        "venue": "Washington, DC",
        "price_min": 0.0,
        "price_max": 0.0,
        "is_free": True,
        "category": "Technology",
        "source": "DC Tech Meetup",
    },
    {
        "id": "rss_mock_004",
        "name": "Maryland Hiking Club – Patuxent Trail",
        "description": "6-mile moderate hike along the Patuxent River. All skill levels welcome.",
        "start": "2026-06-15T09:00:00",
        "end": "2026-06-15T13:00:00",
        "url": "https://montgomeryparks.org/mock",
        "venue": "Laurel, MD",
        "price_min": 0.0,
        "price_max": 0.0,
        "is_free": True,
        "category": "Outdoors",
        "source": "Montgomery Parks",
    },
    {
        "id": "rss_mock_005",
        "name": "Baltimore Symphony – Summer Pops at Strathmore",
        "description": "Outdoor concert featuring popular film scores and orchestral favorites under the stars.",
        "start": "2026-06-20T20:00:00",
        "end": "2026-06-20T22:30:00",
        "url": "https://strathmore.org/mock",
        "venue": "North Bethesda, MD",
        "price_min": 25.0,
        "price_max": 95.0,
        "is_free": False,
        "category": "Music",
        "source": "Strathmore",
    },
    {
        "id": "rss_mock_006",
        "name": "Columbia Board Game Night",
        "description": "Casual board game night open to all. Bring a game or just show up. All are welcome.",
        "start": "2026-06-13T18:00:00",
        "end": "2026-06-13T21:00:00",
        "url": "https://patch.com/maryland/columbia/mock2",
        "venue": "Columbia, MD",
        "price_min": 0.0,
        "price_max": 0.0,
        "is_free": True,
        "category": "Social",
        "source": "Patch Columbia MD",
    },
    {
        "id": "rss_mock_007",
        "name": "Smithsonian Free Museum Day",
        "description": "All 19 Smithsonian museums open for free. Special exhibits and family activities throughout the day.",
        "start": "2026-06-22T10:00:00",
        "end": "2026-06-22T17:30:00",
        "url": "https://si.edu/mock",
        "venue": "Washington, DC",
        "price_min": 0.0,
        "price_max": 0.0,
        "is_free": True,
        "category": "Arts & Culture",
        "source": "Smithsonian Events",
    },
    {
        "id": "rss_mock_008",
        "name": "DC Jazz Festival – Opening Night",
        "description": "Capital Bop presents the opening night of the annual DC Jazz Festival featuring local and national artists.",
        "start": "2026-06-19T19:00:00",
        "end": "2026-06-19T23:00:00",
        "url": "https://capitalbop.com/mock",
        "venue": "Washington, DC",
        "price_min": 0.0,
        "price_max": 0.0,
        "is_free": True,
        "category": "Music",
        "source": "Capital Bop",
    },
]


def fetch(use_mock_fallback: bool = True) -> list[dict]:
    """
    Main entry point. Tries real feeds, falls back to mock data if all fail.
    Set use_mock_fallback=False to surface real errors during development.
    """
    print("[rss] Starting RSS fetch from all sources...")
    events = fetch_all()

    if not events and use_mock_fallback:
        print("[rss] No real events fetched (network restricted or feeds down) — using mock data")
        return MOCK_EVENTS

    return events
