#!/usr/bin/env python3
"""PreToolUse hook for AskUserQuestion: sends options to claude-bar toast,
blocks until user selects, then returns choice to Claude and skips the
terminal prompt entirely."""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from uuid import uuid4


POLL_INTERVAL = 0.5
MAX_WAIT = 120


def _post_event(event: dict, port: str) -> bool:
    url = f"http://127.0.0.1:{port}/events"
    data = json.dumps(event, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=1.5):
            return True
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        return False


def _poll_choice(event_id: str, port: str) -> str | None:
    url = f"http://127.0.0.1:{port}/choice?event_id={event_id}"
    deadline = time.time() + MAX_WAIT
    while time.time() < deadline:
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=1) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("answered"):
                    return data.get("choice")
        except Exception:
            return None
        time.sleep(POLL_INTERVAL)
    return None


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool_input = payload.get("tool_input") or {}
    questions = tool_input.get("questions") or []
    if not questions:
        return 0

    q = questions[0]
    title = q.get("header") or q.get("question") or "Claude 需要你的选择"
    summary = q.get("question") or "请选择一个选项。"

    options = []
    for opt in q.get("options") or []:
        label = opt.get("label") or str(opt)
        options.append({"label": label, "value": label})

    if not options:
        return 0

    event_id = str(uuid4())
    event = {
        "event_id": event_id,
        "event_type": "ask",
        "title": title,
        "summary": summary,
        "body": summary,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source": "claude-hook",
        "options": options,
    }

    port = os.environ.get("CLAUDE_BAR_PORT", "45871")

    # send to claude-bar
    if not _post_event(event, port):
        return 0

    # block until user chooses on toast
    choice = _poll_choice(event_id, port)

    if choice:
        result = {
            "decision": "block",
            "reason": f"用户已在 Claude Bar 上选择了：{choice}",
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "additionalContext": f"用户在 Claude Bar 通知卡片上选择了「{choice}」，请直接使用这个选择继续，不要再询问用户。",
            },
        }
        json.dump(result, sys.stdout, ensure_ascii=False)
        sys.stdout.write("\n")
    else:
        # timeout or error — let AskUserQuestion proceed normally
        pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
