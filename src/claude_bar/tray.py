from __future__ import annotations

from collections.abc import Callable

from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon


class TrayController:
    def __init__(
        self,
        icon: QIcon,
        open_history: Callable[[], None],
        mark_all_read: Callable[[], None],
        quit_app: Callable[[], None],
    ) -> None:
        self.tray = QSystemTrayIcon(icon)
        self.menu = QMenu()
        self.open_action = QAction("Open History")
        self.read_action = QAction("Mark All Read")
        self.quit_action = QAction("Quit")

        self.open_action.triggered.connect(open_history)
        self.read_action.triggered.connect(mark_all_read)
        self.quit_action.triggered.connect(quit_app)

        self.menu.addAction(self.open_action)
        self.menu.addAction(self.read_action)
        self.menu.addSeparator()
        self.menu.addAction(self.quit_action)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self._on_activated)
        self._open_history = open_history

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._open_history()

    def show(self) -> None:
        self.tray.show()

    def update_unread(self, count: int) -> None:
        suffix = f" ({count} unread)" if count else ""
        self.tray.setToolTip(f"Claude Bar{suffix}")
