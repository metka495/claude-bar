#!/usr/bin/env python3
"""Claude Bar hook: forwards Claude hook events to the local claude-bar app.

Supports multiple hook events via CLAUDE_BAR_HOOK_EVENT env var.
Reads JSON from stdin, enriches it, POSTs to local claude-bar.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from uuid import uuid4


def _make_title(payload: dict, hook_event: str) -> str:
    if payload.get("title"):
        return str(payload["title"])
    labels = {
        "Stop": "会话已完成",
        "Notification": "Claude 通知",
        "PermissionRequest": "需要权限确认",
        "StopFailure": "会话异常终止",
    }
    return labels.get(hook_event, "Claude 事件")


def _make_summary(payload: dict, hook_event: str) -> str:
    if payload.get("summary"):
        return str(payload["summary"])
    msg = payload.get("message") or ""
    if msg:
        line = msg.strip().split("\n")[0]
        return line[:200] if len(line) > 200 else line
    labels = {
        "Stop": "Claude 已完成当前会话，可继续操作。",
        "Notification": "收到一条新的 Claude 通知。",
        "PermissionRequest": "Claude 需要你的确认才能继续。",
        "StopFailure": "会话因错误终止，请查看详情。",
    }
    return labels.get(hook_event, "Claude 触发了一个事件。")


def main() -> int:
    hook_event = os.environ.get("CLAUDE_BAR_HOOK_EVENT", "Stop")

    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        payload = {}

    event = {
        "event_id": payload.get("event_id") or str(uuid4()),
        "event_type": hook_event,
        "title": _make_title(payload, hook_event),
        "summary": _make_summary(payload, hook_event),
        "body": payload.get("body") or payload.get("message") or "",
        "timestamp": payload.get("timestamp") or datetime.now(timezone.utc).isoformat(),
        "source": "claude-hook",
        "metadata": {
            "cwd": os.getcwd(),
            "session_id": payload.get("session_id"),
            "transcript_path": payload.get("transcript_path"),
            "hook_event_name": hook_event,
        },
    }

    secret = os.environ.get("CLAUDE_BAR_SHARED_SECRET", "")
    if secret:
        event["secret"] = secret

    port = os.environ.get("CLAUDE_BAR_PORT", "45871")
    url = f"http://127.0.0.1:{port}/events"
    data = json.dumps(event).encode("utf-8")
    request = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=1.5):
            return 0
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
