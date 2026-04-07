from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import NotificationEvent


class Storage:
    def __init__(self, database_path: Path, max_history_items: int) -> None:
        self.database_path = database_path
        self.max_history_items = max_history_items
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.database_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS events (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                source TEXT NOT NULL,
                event_type TEXT NOT NULL,
                title TEXT NOT NULL,
                summary TEXT NOT NULL,
                body TEXT NOT NULL,
                raw_payload TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                options TEXT NOT NULL DEFAULT '[]',
                user_choice TEXT DEFAULT NULL
            )
            """
        )
        # migrate old tables
        cols = [row[1] for row in self.connection.execute("PRAGMA table_info(events)").fetchall()]
        if "options" not in cols:
            self.connection.execute("ALTER TABLE events ADD COLUMN options TEXT NOT NULL DEFAULT '[]'")
        if "user_choice" not in cols:
            self.connection.execute("ALTER TABLE events ADD COLUMN user_choice TEXT DEFAULT NULL")
        self.connection.commit()

    def add_event(self, event: NotificationEvent, payload: dict) -> None:
        self.connection.execute(
            """
            INSERT OR IGNORE INTO events (
                id, created_at, source, event_type, title, summary, body, raw_payload, is_read, options
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event.event_id,
                event.created_at,
                event.source,
                event.event_type,
                event.title,
                event.summary,
                event.body,
                json.dumps(payload, ensure_ascii=False),
                int(event.is_read),
                json.dumps(event.options, ensure_ascii=False),
            ),
        )
        self.connection.commit()
        self.trim_history()

    def list_events(self) -> list[sqlite3.Row]:
        cursor = self.connection.execute(
            """
            SELECT id, created_at, source, event_type, title, summary, body, raw_payload, is_read, options, user_choice
            FROM events
            ORDER BY datetime(created_at) DESC, rowid DESC
            """
        )
        return list(cursor.fetchall())

    def get_event(self, event_id: str) -> sqlite3.Row | None:
        cursor = self.connection.execute(
            """
            SELECT id, created_at, source, event_type, title, summary, body, raw_payload, is_read, options, user_choice
            FROM events
            WHERE id = ?
            """,
            (event_id,),
        )
        return cursor.fetchone()

    def set_user_choice(self, event_id: str, choice: str) -> None:
        self.connection.execute(
            "UPDATE events SET user_choice = ?, is_read = 1 WHERE id = ?",
            (choice, event_id),
        )
        self.connection.commit()

    def get_user_choice(self, event_id: str) -> str | None:
        cursor = self.connection.execute(
            "SELECT user_choice FROM events WHERE id = ?",
            (event_id,),
        )
        row = cursor.fetchone()
        return row["user_choice"] if row else None

    def mark_read(self, event_id: str) -> None:
        self.connection.execute("UPDATE events SET is_read = 1 WHERE id = ?", (event_id,))
        self.connection.commit()

    def mark_all_read(self) -> None:
        self.connection.execute("UPDATE events SET is_read = 1 WHERE is_read = 0")
        self.connection.commit()

    def unread_count(self) -> int:
        cursor = self.connection.execute("SELECT COUNT(*) FROM events WHERE is_read = 0")
        result = cursor.fetchone()
        return int(result[0]) if result else 0

    def trim_history(self) -> None:
        self.connection.execute(
            """
            DELETE FROM events
            WHERE id NOT IN (
                SELECT id FROM events
                ORDER BY datetime(created_at) DESC, rowid DESC
                LIMIT ?
            )
            """,
            (self.max_history_items,),
        )
        self.connection.commit()
