"""
Curated list of open RSS feeds for the DC/MD/Columbia area.
All of these are publicly accessible without API keys.

Each source is a dict with:
  url      - RSS feed URL
  name     - human-readable source name
  category - default category if the feed doesn't specify one
  region   - geographic area hint
"""

SOURCES = [
    # ── LOCAL NEWS / EVENTS ──────────────────────────────────────────────
    {
        "url": "https://patch.com/maryland/columbia/rss.xml",
        "name": "Patch Columbia MD",
        "category": "Community",
        "region": "Columbia, MD",
    },
    {
        "url": "https://patch.com/maryland/ellicottcity/rss.xml",
        "name": "Patch Ellicott City",
        "category": "Community",
        "region": "Ellicott City, MD",
    },
    {
        "url": "https://patch.com/maryland/laurel/rss.xml",
        "name": "Patch Laurel MD",
        "category": "Community",
        "region": "Laurel, MD",
    },

    # ── DC ARTS & CULTURE ─────────────────────────────────────────────────
    {
        "url": "https://capitalbop.com/feed",
        "name": "Capital Bop",
        "category": "Music",
        "region": "Washington, DC",
    },
    {
        "url": "https://www.washingtoncitypaper.com/arts/event/rss",
        "name": "Washington City Paper Events",
        "category": "Arts & Culture",
        "region": "Washington, DC",
    },
    {
        "url": "https://dcist.com/feed/",
        "name": "DCist",
        "category": "Community",
        "region": "Washington, DC",
    },

    # ── SMITHSONIAN ───────────────────────────────────────────────────────
    {
        "url": "https://www.si.edu/rss/events",
        "name": "Smithsonian Events",
        "category": "Arts & Culture",
        "region": "Washington, DC",
    },

    # ── VENUES ───────────────────────────────────────────────────────────
    {
        "url": "https://www.strathmore.org/events/rss",
        "name": "Strathmore",
        "category": "Music",
        "region": "North Bethesda, MD",
    },
    {
        "url": "https://www.merriweathermusic.com/events/rss",
        "name": "Merriweather Post Pavilion",
        "category": "Music",
        "region": "Columbia, MD",
    },

    # ── OUTDOOR / NATURE ──────────────────────────────────────────────────
    {
        "url": "https://www.montgomeryparks.org/events/feed/",
        "name": "Montgomery Parks",
        "category": "Outdoors",
        "region": "Montgomery County, MD",
    },
    {
        "url": "https://www.nps.gov/rss/events.xml",
        "name": "National Park Service Events",
        "category": "Outdoors",
        "region": "DC Metro Area",
    },

    # ── TECH / PROFESSIONAL ───────────────────────────────────────────────
    {
        "url": "https://www.meetup.com/DC-Tech-Meetup/events/rss/",
        "name": "DC Tech Meetup",
        "category": "Technology",
        "region": "Washington, DC",
    },
]
