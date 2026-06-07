"""
SQLite database layer.

Schema is intentionally simple for phase 1.
Phase 3 will add a user_preferences table.
"""

import sqlite3
import json
from pathlib import Path


DB_PATH = Path(__file__).parent / "events.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                description TEXT,
                start       TEXT,
                end         TEXT,
                url         TEXT,
                venue       TEXT,
                price_min   REAL DEFAULT 0,
                price_max   REAL DEFAULT 0,
                is_free     INTEGER DEFAULT 0,
                category    TEXT,
                tags        TEXT,   -- JSON array, added in phase 2
                source      TEXT,
                fetched_at  TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_start ON events(start)
        """)
        conn.commit()
    print(f"[db] Initialized at {DB_PATH}")


def upsert_events(events: list[dict]) -> int:
    """
    Insert or replace events. Returns count of rows written.
    """
    if not events:
        return 0

    with _connect() as conn:
        conn.executemany("""
            INSERT OR REPLACE INTO events
                (id, name, description, start, end, url, venue,
                 price_min, price_max, is_free, category, tags, source)
            VALUES
                (:id, :name, :description, :start, :end, :url, :venue,
                 :price_min, :price_max, :is_free, :category, :tags, :source)
        """, [
            {**e, "is_free": int(e.get("is_free", False)), "tags": e.get("tags", "[]")}
            for e in events
        ])
        conn.commit()

    print(f"[db] Upserted {len(events)} events")
    return len(events)


def get_all_events() -> list[dict]:
    """Return all stored events ordered by start date."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM events ORDER BY start ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_events_filtered(
    is_free: bool | None = None,
    category: str | None = None,
    max_price: float | None = None,
) -> list[dict]:
    """Basic filtering — will be replaced by AI search in phase 3."""
    query = "SELECT * FROM events WHERE 1=1"
    params: list = []

    if is_free is not None:
        query += " AND is_free = ?"
        params.append(int(is_free))

    if category:
        query += " AND category LIKE ?"
        params.append(f"%{category}%")

    if max_price is not None:
        query += " AND (is_free = 1 OR price_min <= ?)"
        params.append(max_price)

    query += " ORDER BY start ASC"

    with _connect() as conn:
        rows = conn.execute(query, params).fetchall()

    return [dict(r) for r in rows]


def event_count() -> int:
    with _connect() as conn:
        return conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
