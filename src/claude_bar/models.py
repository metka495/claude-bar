from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import uuid


@dataclass(slots=True)
class AppConfig:
    host: str = "127.0.0.1"
    port: int = 45871
    shared_secret: str = ""
    toast_duration_ms: int = 10000
    mark_read_on_detail_open: bool = True
    max_history_items: int = 500
    start_minimized_to_tray: bool = True
    config_path: Path | None = None
    database_path: Path | None = None


@dataclass(slots=True)
class NotificationEvent:
    event_id: str
    created_at: str
    source: str
    event_type: str
    title: str
    summary: str
    body: str
    raw_payload: str
    is_read: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)
    options: list[dict[str, str]] = field(default_factory=list)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "NotificationEvent":
        title = str(payload.get("title", "")).strip()
        summary = str(payload.get("summary", "")).strip()
        if not title or not summary:
            raise ValueError("payload must include non-empty title and summary")

        body = str(payload.get("body") or summary)
        created_at = str(payload.get("timestamp") or datetime.now(timezone.utc).isoformat())
        event_id = str(payload.get("event_id") or uuid.uuid4())
        metadata = payload.get("metadata") or {}
        if not isinstance(metadata, dict):
            metadata = {"value": metadata}

        options = payload.get("options") or []
        if not isinstance(options, list):
            options = []
        options = [o for o in options if isinstance(o, dict) and o.get("label")]

        return cls(
            event_id=event_id,
            created_at=created_at,
            source=str(payload.get("source") or "claude-hook"),
            event_type=str(payload.get("event_type") or "notification"),
            title=title,
            summary=summary,
            body=body,
            raw_payload="",
            is_read=False,
            metadata=metadata,
            options=options,
        )
