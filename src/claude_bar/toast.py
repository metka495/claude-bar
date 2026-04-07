from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QMargins, QPoint, QPropertyAnimation, QTimer, Qt, QRect
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QVBoxLayout


class ToastWidget(QFrame):
    def __init__(
        self,
        duration_ms: int,
        on_view: Callable[[str], None],
        on_mark_read: Callable[[str], None],
    ) -> None:
        super().__init__()
        self._duration_ms = duration_ms
        self._on_view = on_view
        self._on_mark_read = on_mark_read
        self._event_id = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._slide_out)

        self.setWindowFlags(
            Qt.WindowType.Tool
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        # shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 4)
        shadow.setColor(Qt.GlobalColor.black)

        # inner card
        self._card = QFrame()
        self._card.setObjectName("card")
        self._card.setGraphicsEffect(shadow)
        self._card.setStyleSheet(
            """
            QFrame#card {
                background: rgba(30, 30, 36, 220);
                border: 1px solid rgba(255, 255, 255, 25);
                border-radius: 16px;
            }
            """
        )

        card_layout = QVBoxLayout(self._card)
        card_layout.setContentsMargins(QMargins(20, 18, 20, 16))
        card_layout.setSpacing(10)

        # header row: icon + title
        header = QHBoxLayout()
        header.setSpacing(10)
        icon_label = QLabel("🔔")
        icon_label.setStyleSheet("font-size: 20px; background: transparent; border: none;")
        icon_label.setFixedWidth(28)
        self.title_label = QLabel()
        self.title_label.setObjectName("title")
        self.title_label.setStyleSheet(
            "color: #f0f0f5; font-size: 15px; font-weight: 600; background: transparent; border: none;"
        )
        header.addWidget(icon_label)
        header.addWidget(self.title_label, 1)
        card_layout.addLayout(header)

        # summary
        self.summary_label = QLabel()
        self.summary_label.setObjectName("summary")
        self.summary_label.setWordWrap(True)
        self.summary_label.setMaximumWidth(340)
        self.summary_label.setStyleSheet(
            "color: #a0a0b0; font-size: 13px; line-height: 1.4; background: transparent; border: none;"
        )
        card_layout.addWidget(self.summary_label)

        # buttons
        btn_style = """
            QPushButton {
                background: rgba(255, 255, 255, 18);
                color: #d0d0da;
                border: none;
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 12px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: rgba(255, 255, 255, 35);
                color: #ffffff;
            }
            QPushButton:pressed {
                background: rgba(255, 255, 255, 10);
            }
        """
        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        self.view_button = QPushButton("View")
        self.read_button = QPushButton("Mark Read")
        self.close_button = QPushButton("✕")
        self.close_button.setFixedWidth(34)
        for b in (self.view_button, self.read_button, self.close_button):
            b.setStyleSheet(btn_style)
        buttons.addWidget(self.view_button)
        buttons.addWidget(self.read_button)
        buttons.addStretch(1)
        buttons.addWidget(self.close_button)
        card_layout.addLayout(buttons)

        # wrap card in outer layout (transparent)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(QMargins(0, 0, 0, 0))
        outer.addWidget(self._card)

        self.view_button.clicked.connect(self._handle_view)
        self.read_button.clicked.connect(self._handle_mark_read)
        self.close_button.clicked.connect(self._slide_out)

        # slide animation
        self._anim = QPropertyAnimation(self, b"geometry")
        self._anim.setDuration(280)

    def show_event(self, event_id: str, title: str, summary: str) -> None:
        self._event_id = event_id
        self.title_label.setText(title)
        self.summary_label.setText(summary)
        self.adjustSize()

        screen = QGuiApplication.primaryScreen()
        available = screen.availableGeometry() if screen else self.geometry()
        margin_top = 12
        final_x = available.x() + (available.width() - self.width()) // 2
        final_y = available.y() + margin_top

        start_rect = QRect(final_x, available.y() - self.height(), self.width(), self.height())
        final_rect = QRect(final_x, final_y, self.width(), self.height())

        self._anim.stop()
        self._anim.setStartValue(start_rect)
        self._anim.setEndValue(final_rect)
        self.setGeometry(start_rect)
        self.show()
        self.raise_()
        self.activateWindow()
        self._anim.start()
        self._timer.start(self._duration_ms)

    def _slide_out(self) -> None:
        self._timer.stop()
        screen = QGuiApplication.primaryScreen()
        available = screen.availableGeometry() if screen else self.geometry()

        self._anim.stop()
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(QRect(self.x(), available.y() - self.height(), self.width(), self.height()))
        self._anim.finished.connect(self.hide)
        self._anim.start()

    def _handle_view(self) -> None:
        self._timer.stop()
        self.hide()
        self._on_view(self._event_id)

    def _handle_mark_read(self) -> None:
        self._timer.stop()
        self.hide()
        self._on_mark_read(self._event_id)

    def enterEvent(self, event) -> None:  # type: ignore[override]
        self._timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # type: ignore[override]
        if self.isVisible():
            self._timer.start(self._duration_ms)
        super().leaveEvent(event)
