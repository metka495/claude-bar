from __future__ import annotations

import json
import sys
from collections import deque
from pathlib import Path

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication, QStyle, QSystemTrayIcon

from .config import ensure_runtime_dirs, load_config
from .detail_window import DetailWindow
from .hooks_server import HookServerController
from .models import NotificationEvent
from .storage import Storage
from .toast import ToastWidget
from .tray import TrayController


class EventBridge(QObject):
    payload_received = Signal(dict)


class ClaudeBarApp:
    def __init__(self, qt_app: QApplication) -> None:
        self.qt_app = qt_app
        self.config = load_config()
        ensure_runtime_dirs(self.config)
        self.storage = Storage(Path(self.config.database_path), self.config.max_history_items)
        self.bridge = EventBridge()
        self.bridge.payload_received.connect(self.handle_payload)

        icon = self._build_icon()
        self.detail_window = DetailWindow(self.mark_read)
        self.detail_window.list_widget.currentItemChanged.connect(self._render_selected_item)
        self.toast = ToastWidget(self.open_event, self.mark_read, self.handle_choice, self._check_toast_queue)
        self._toast_queue: deque[tuple[str, str, str, str, list]] = deque()
        self.tray = TrayController(icon, self.open_history, self.mark_all_read, self.quit)
        self.tray.show()
        self.refresh_ui()

        self.server = HookServerController(
            self.config.host,
            self.config.port,
            lambda payload: self.bridge.payload_received.emit(payload),
            self.storage.get_user_choice,
        )
        self.server.start()

    def _build_icon(self) -> QIcon:
        return self.qt_app.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxInformation)

    def handle_payload(self, payload: dict) -> None:
        try:
            if self.config.shared_secret and payload.get("secret") != self.config.shared_secret:
                raise ValueError("invalid shared secret")

            event = NotificationEvent.from_payload(payload)
            self.storage.add_event(event, payload)
            stored = self.storage.get_event(event.event_id)
            self.refresh_ui()
            if stored is not None:
                options = json.loads(stored["options"]) if stored["options"] else []
                self._enqueue_toast(stored["id"], stored["title"], stored["summary"], stored["event_type"], options)
        except Exception as exc:
            self.tray.tray.showMessage("Claude Bar", f"处理事件失败: {exc}", QSystemTrayIcon.MessageIcon.Warning)

    def refresh_ui(self) -> None:
        events = self.storage.list_events()
        self.detail_window.refresh_events(events)
        self.tray.update_unread(self.storage.unread_count())

    def _enqueue_toast(self, event_id: str, title: str, summary: str, event_type: str, options: list) -> None:
        if self.toast.isVisible():
            self._toast_queue.append((event_id, title, summary, event_type, options))
        else:
            self.toast.show_event(event_id, title, summary, event_type, options)

    def _check_toast_queue(self) -> None:
        if self._toast_queue and not self.toast.isVisible():
            event_id, title, summary, event_type, options = self._toast_queue.popleft()
            self.toast.show_event(event_id, title, summary, event_type, options)

    def open_history(self) -> None:
        self.refresh_ui()
        self.detail_window.show()
        self.detail_window.raise_()
        self.detail_window.activateWindow()

    def open_event(self, event_id: str) -> None:
        event = self.storage.get_event(event_id)
        if event is None:
            return
        if self.config.mark_read_on_detail_open and not bool(event["is_read"]):
            self.storage.mark_read(event_id)
            event = self.storage.get_event(event_id)
        self.refresh_ui()
        if event is not None:
            self.detail_window.open_event(event)

    def handle_choice(self, event_id: str, choice: str) -> None:
        self.storage.set_user_choice(event_id, choice)
        self.refresh_ui()

    def _render_selected_item(self, current, previous) -> None:
        if current is None:
            return
        event_id = current.data(Qt.ItemDataRole.UserRole)
        event = self.storage.get_event(event_id)
        if event is not None:
            self.detail_window.render_selected_event(event)

    def mark_read(self, event_id: str) -> None:
        self.storage.mark_read(event_id)
        self.refresh_ui()

    def mark_all_read(self) -> None:
        self.storage.mark_all_read()
        self.refresh_ui()

    def quit(self) -> None:
        if getattr(self, "server", None) is not None:
            self.server.stop()
            self.server = None
        self.qt_app.quit()


def run() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    QGuiApplication.setApplicationDisplayName("Claude Bar")
    controller = ClaudeBarApp(app)
    return app.exec()
