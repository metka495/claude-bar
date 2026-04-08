from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QMargins, QPropertyAnimation, QTimer, Qt, QRect
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

# 事件类型 → (图标, 背景色, 边框色)
THEME_MAP: dict[str, tuple[str, str, str]] = {
    "Stop":              ("✅", "rgba(30, 90, 50, 210)",  "rgba(60, 180, 90, 60)"),
    "task_complete":     ("✅", "rgba(30, 90, 50, 210)",  "rgba(60, 180, 90, 60)"),
    "Notification":      ("🔔", "rgba(40, 42, 54, 220)",  "rgba(255, 255, 255, 25)"),
    "ask":               ("❓", "rgba(30, 50, 110, 210)",  "rgba(80, 140, 255, 60)"),
    "PermissionRequest": ("🔐", "rgba(100, 60, 20, 210)", "rgba(255, 180, 50, 60)"),
    "permission":        ("🔐", "rgba(100, 60, 20, 210)", "rgba(255, 180, 50, 60)"),
    "error":             ("❌", "rgba(100, 25, 25, 210)",  "rgba(255, 80, 80, 60)"),
    "StopFailure":       ("❌", "rgba(100, 25, 25, 210)",  "rgba(255, 80, 80, 60)"),
}

DEFAULT_THEME = ("🔔", "rgba(40, 42, 54, 220)", "rgba(255, 255, 255, 25)")


def _theme_for(event_type: str) -> tuple[str, str, str]:
    return THEME_MAP.get(event_type, DEFAULT_THEME)

BTN_STYLE = """
    QPushButton {{
        background: rgba(255, 255, 255, {normal});
        color: #d0d0da;
        border: none;
        border-radius: 7px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background: rgba(255, 255, 255, {hover});
        color: #ffffff;
    }}
"""

BTN_ACCENT_STYLE = """
    QPushButton {{
        background: rgba(120, 90, 255, {normal});
        color: #e0e0f0;
        border: none;
        border-radius: 7px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton:hover {{
        background: rgba(120, 90, 255, {hover});
        color: #ffffff;
    }}
"""


class ToastWidget(QFrame):
    def __init__(
        self,
        on_view: Callable[[str], None],
        on_mark_read: Callable[[str], None],
        on_choice: Callable[[str, str], None],
        on_hidden: Callable[[], None] | None = None,
        duration_ms: int = 10000,
    ) -> None:
        super().__init__()
        self._on_view = on_view
        self._on_mark_read = on_mark_read
        self._on_choice = on_choice
        self._on_hidden = on_hidden
        self._event_id = ""
        self._duration_ms = duration_ms
        self._has_options = False
        self._is_showing = False
        self._auto_close_timer = QTimer(self)
        self._auto_close_timer.setSingleShot(True)
        self._auto_close_timer.timeout.connect(self._slide_out)

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 3)
        shadow.setColor(Qt.GlobalColor.black)

        self._card = QFrame()
        self._card.setObjectName("card")
        self._card.setGraphicsEffect(shadow)

        self._card_layout = QVBoxLayout(self._card)
        self._card_layout.setContentsMargins(QMargins(22, 16, 22, 14))
        self._card_layout.setSpacing(8)

        header = QHBoxLayout()
        header.setSpacing(10)
        self._icon_label = QLabel("🔔")
        self._icon_label.setFixedWidth(26)
        self._icon_label.setStyleSheet("font-size: 18px; background: transparent; border: none;")
        self.title_label = QLabel()
        self.title_label.setStyleSheet(
            "color: #f0f0f5; font-size: 14px; font-weight: 600; background: transparent; border: none;"
        )
        header.addWidget(self._icon_label)
        header.addWidget(self.title_label, 1)
        self._card_layout.addLayout(header)

        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        self.summary_label.setFixedWidth(400)
        self.summary_label.setStyleSheet(
            "color: #b0b0c0; font-size: 13px; background: transparent; border: none;"
        )
        self._card_layout.addWidget(self.summary_label)

        self._button_row = QHBoxLayout()
        self._button_row.setSpacing(8)
        self._card_layout.addLayout(self._button_row)
        self._buttons: list[QPushButton] = []

        outer = QVBoxLayout(self)
        outer.setContentsMargins(QMargins(0, 0, 0, 0))
        outer.addWidget(self._card)

        self._anim = QPropertyAnimation(self, b"geometry")
        self._anim.setDuration(280)

    def _clear_buttons(self) -> None:
        for btn in self._buttons:
            self._button_row.removeWidget(btn)
            btn.deleteLater()
        self._buttons.clear()

    def _add_button(self, text: str, callback: Callable[[], None], accent: bool = False) -> None:
        btn = QPushButton(text)
        style = BTN_ACCENT_STYLE if accent else BTN_STYLE
        btn.setStyleSheet(style.format(normal="18", hover="35"))
        btn.clicked.connect(callback)
        self._button_row.addWidget(btn)
        self._buttons.append(btn)

    def show_event(
        self,
        event_id: str,
        title: str,
        summary: str,
        event_type: str = "",
        options: list[dict[str, str]] | None = None,
    ) -> None:
        self._auto_close_timer.stop()
        self._anim.stop()

        self._event_id = event_id
        self._has_options = bool(options and len(options) > 0)
        self._is_showing = True
        self.title_label.setText(title)
        self.summary_label.setText(summary)

        icon, bg, border = _theme_for(event_type)
        self._icon_label.setText(icon)
        self._card.setStyleSheet(
            f"""
            QFrame#card {{
                background: {bg};
                border: 1px solid {border};
                border-radius: 14px;
            }}
            """
        )

        self._clear_buttons()

        if options:
            for i, opt in enumerate(options):
                label = opt.get("label", f"选项 {i + 1}")
                value = str(opt.get("value", label))
                accent = opt.get("accent", "").lower() in ("true", "1", "yes")

                def _make_cb(v: str) -> Callable[[], None]:
                    def cb() -> None:
                        self._handle_choice(v)
                    return cb

                self._add_button(label, _make_cb(value), accent=accent)
            self._add_button("忽略", lambda: self._handle_choice("__ignore__"))
        else:
            self._add_button("查看", lambda: self._handle_view())
            self._add_button("已读", lambda: self._handle_mark_read())
            close = QPushButton("关闭")
            close.setStyleSheet(BTN_STYLE.format(normal="18", hover="35"))
            close.clicked.connect(self._slide_out)
            self._button_row.addStretch(1)
            self._button_row.addWidget(close)
            self._buttons.append(close)

        self.adjustSize()

        screen = QGuiApplication.primaryScreen()
        available = screen.availableGeometry() if screen else self.geometry()
        margin_top = 10
        final_x = available.x() + (available.width() - self.width()) // 2
        final_y = available.y() + margin_top

        if not self.isVisible():
            start_rect = QRect(final_x, final_y - self.height(), self.width(), self.height())
            self._anim.setStartValue(start_rect)
            self._anim.setEndValue(QRect(final_x, final_y, self.width(), self.height()))
            self.setGeometry(start_rect)
            self._anim.start()
        else:
            self.setGeometry(final_x, final_y, self.width(), self.height())

        if not options:
            self._auto_close_timer.start(self._duration_ms)

        self.show()
        self.raise_()

    def _slide_out(self) -> None:
        screen = QGuiApplication.primaryScreen()
        available = screen.availableGeometry() if screen else self.geometry()

        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(QRect(self.x(), available.y() - self.height(), self.width(), self.height()))
        try:
            self._anim.finished.disconnect(self.hide)
        except RuntimeError:
            pass
        self._anim.finished.connect(self.hide)
        self._anim.start()

    def _handle_view(self) -> None:
        self.hide()
        self._on_view(self._event_id)

    def _handle_mark_read(self) -> None:
        self.hide()
        self._on_mark_read(self._event_id)

    def _handle_choice(self, value: str) -> None:
        self.hide()
        self._on_choice(self._event_id, value)

    def hideEvent(self, event) -> None:
        super().hideEvent(event)
        self._is_showing = False
        if self._on_hidden:
            self._on_hidden()

    def has_options(self) -> bool:
        return self._has_options
