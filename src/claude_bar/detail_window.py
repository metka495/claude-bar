from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# 事件类型的中文标签
EVENT_TYPE_LABELS: dict[str, str] = {
    "Stop": "会话结束",
    "task_complete": "任务完成",
    "Notification": "通知",
    "PermissionRequest": "权限请求",
    "permission": "权限请求",
    "error": "错误",
    "StopFailure": "异常终止",
    "SessionStart": "会话开始",
}

DARK_STYLE = """
QWidget#detail-root {
    background: #1a1a22;
}
QListWidget {
    background: #22222c;
    border: none;
    border-right: 1px solid #2a2a36;
    outline: none;
    padding: 4px;
}
QListWidget::item {
    color: #d0d0da;
    padding: 12px 14px;
    border-bottom: 1px solid #2a2a36;
    border-radius: 6px;
    margin: 2px 4px;
}
QListWidget::item:selected {
    background: rgba(120, 90, 255, 40);
    color: #f0f0f5;
}
QListWidget::item:hover {
    background: rgba(255, 255, 255, 12);
}
QLabel#title {
    color: #f0f0f5;
    font-size: 22px;
    font-weight: 700;
}
QLabel#meta {
    color: #6a6a80;
    font-size: 12px;
}
QLabel#empty {
    color: #5a5a70;
    font-size: 16px;
}
QTextEdit#body {
    background: #22222c;
    color: #c8c8d6;
    border: 1px solid #2a2a36;
    border-radius: 10px;
    padding: 14px;
    font-size: 14px;
    selection-background-color: rgba(120, 90, 255, 60);
}
QPushButton#mark-read {
    background: rgba(120, 90, 255, 50);
    color: #d0d0e8;
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-size: 13px;
    font-weight: 500;
}
QPushButton#mark-read:hover {
    background: rgba(120, 90, 255, 80);
    color: #ffffff;
}
QPushButton#mark-read:disabled {
    background: rgba(255, 255, 255, 10);
    color: #4a4a5a;
}
"""


def _event_label(event_type: str) -> str:
    return EVENT_TYPE_LABELS.get(event_type, event_type)


class DetailWindow(QWidget):
    def __init__(self, on_mark_read) -> None:
        super().__init__()
        self._on_mark_read = on_mark_read
        self._current_event_id = ""
        self.setWindowTitle("Claude Bar — 通知历史")
        self.resize(960, 580)
        self.setObjectName("detail-root")
        self.setStyleSheet(DARK_STYLE)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # left: event list
        self.list_widget = QListWidget()
        self.list_widget.setMinimumWidth(300)
        self.list_widget.setMaximumWidth(360)
        self.list_widget.currentItemChanged.connect(self._on_selection_changed)
        root.addWidget(self.list_widget)

        # right: detail pane
        right = QWidget()
        right.setObjectName("right")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(28, 24, 28, 20)
        right_layout.setSpacing(8)

        self.title_label = QLabel("选择一条通知")
        self.title_label.setObjectName("title")
        self.title_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.title_label.setWordWrap(True)

        self.meta_label = QLabel("")
        self.meta_label.setObjectName("meta")
        self.meta_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.body_edit = QTextEdit()
        self.body_edit.setObjectName("body")
        self.body_edit.setReadOnly(True)
        self.body_edit.setPlaceholderText("消息内容将显示在这里...")

        actions = QHBoxLayout()
        self.mark_read_button = QPushButton("标记已读")
        self.mark_read_button.setObjectName("mark-read")
        self.mark_read_button.clicked.connect(self._mark_current_read)
        actions.addWidget(self.mark_read_button)
        actions.addStretch(1)

        right_layout.addWidget(self.title_label)
        right_layout.addWidget(self.meta_label)
        right_layout.addLayout(actions)
        right_layout.addWidget(self.body_edit, 1)

        root.addWidget(right, 1)

    def refresh_events(self, events) -> None:
        current_id = self._current_event_id
        self.list_widget.clear()
        selected_item = None

        for event in events:
            prefix = "● " if not event["is_read"] else "  "
            text = f"{prefix}{event['title']}\n{event['summary']}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, event["id"])
            item.setToolTip(event["created_at"])
            self.list_widget.addItem(item)
            if event["id"] == current_id:
                selected_item = item

        if selected_item is not None:
            self.list_widget.setCurrentItem(selected_item)
        elif self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)
        else:
            self._render_empty()

    def open_event(self, event) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        event_id = event["id"]
        for index in range(self.list_widget.count()):
            item = self.list_widget.item(index)
            if item.data(Qt.ItemDataRole.UserRole) == event_id:
                self.list_widget.setCurrentItem(item)
                return
        self._render_event(event)

    def _on_selection_changed(self, current, previous) -> None:
        if current is None:
            self._render_empty()
            return
        self._current_event_id = current.data(Qt.ItemDataRole.UserRole)

    def render_selected_event(self, event) -> None:
        self._render_event(event)

    def _render_event(self, event) -> None:
        self._current_event_id = event["id"]
        self.title_label.setText(event["title"])
        label = _event_label(event["event_type"])
        self.meta_label.setText(f"{event['created_at']}  ·  {label}  ·  {event['source']}")
        self.body_edit.setPlainText(event["body"])
        self.mark_read_button.setEnabled(not bool(event["is_read"]))

    def _render_empty(self) -> None:
        self._current_event_id = ""
        self.title_label.setText("暂无通知")
        self.meta_label.setText("")
        self.body_edit.clear()
        self.mark_read_button.setEnabled(False)

    def _mark_current_read(self) -> None:
        if self._current_event_id:
            self._on_mark_read(self._current_event_id)
