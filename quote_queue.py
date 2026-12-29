"""Offline quote review demo. Run with Python 3.11+. No messages are sent."""

import sqlite3
from collections.abc import Iterable
from contextlib import closing
from typing import NamedTuple


class Event(NamedTuple):
    event_id: str
    quote_id: str
    kind: str


def open_queue(path: str = ":memory:") -> sqlite3.Connection:
    """Open a dedicated queue connection. Use a file path to persist events."""
    db = sqlite3.connect(path, isolation_level="IMMEDIATE")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS events (
            event_id TEXT PRIMARY KEY NOT NULL,
            quote_id TEXT NOT NULL,
            kind TEXT NOT NULL CHECK (kind IN ('received', 'reply', 'booking'))
        );
        CREATE INDEX IF NOT EXISTS by_quote ON events (quote_id, kind);

        -- Each quote ID represents one enquiry. Reopened work gets a new ID.
        -- A reply or booking always wins, even if it arrived before the quote.
        CREATE VIEW IF NOT EXISTS pending_drafts AS
        SELECT DISTINCT receipt.quote_id
        FROM events AS receipt
        WHERE receipt.kind = 'received'
          AND NOT EXISTS (
              SELECT 1 FROM events AS closure
              WHERE closure.quote_id = receipt.quote_id
                AND closure.kind IN ('reply', 'booking')
          );
    """)
    return db


def record(db: sqlite3.Connection, batch: Iterable[Event]) -> int:
    """Commit a whole batch or roll it back. Return the number of new events."""
    added = 0
    with db:
        for event in batch:
            if any(not isinstance(field, str) or not field.strip() for field in event):
                raise ValueError("Event fields must be non-empty strings")
            result = db.execute(
                """INSERT INTO events (event_id, quote_id, kind) VALUES (?, ?, ?)
                   ON CONFLICT(event_id) DO NOTHING""",
                event,
            )
            if result.rowcount == 1:
                added += 1
                continue

            # Exact retries are harmless. Reusing an ID for new data is an error.
            original = db.execute(
                "SELECT quote_id, kind FROM events WHERE event_id = ?",
                (event.event_id,),
            ).fetchone()
            if original != (event.quote_id, event.kind):
                raise ValueError(f"Conflicting event ID: {event.event_id}")
    return added


def pending(db: sqlite3.Connection) -> list[str]:
    """List the quote IDs that still need a human to review a reminder."""
    rows = db.execute("SELECT quote_id FROM pending_drafts ORDER BY quote_id")
    return [row[0] for row in rows]


def demo() -> None:
    events = [
        Event("E1", "Q101", "received"),
        Event("E1", "Q101", "received"),  # Delivery retry
        Event("E2", "Q102", "booking"),   # Arrives out of order
        Event("E3", "Q102", "received"),
        Event("E4", "Q101", "reply"),
    ]
    with closing(open_queue()) as db:
        for event in events:
            outcome = "added" if record(db, [event]) else "replay"
            queue = ", ".join(pending(db)) or "empty"
            print(f"{event.event_id}  {event.quote_id}  {event.kind:8}  {outcome:6}  Queue: {queue}")


if __name__ == "__main__":
    demo()
