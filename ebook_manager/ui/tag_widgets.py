from typing import List, Optional, Dict
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLineEdit, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QFrame, QCompleter, QMenu, QAbstractItemView,
    QSizePolicy, QStyledItemDelegate, QStyle, QStyleOptionViewItem,
)
from PyQt6.QtCore import Qt, pyqtSignal, QEvent, QSize, QRect, QPoint
from PyQt6.QtGui import (
    QIcon, QKeyEvent, QColor, QPainter, QBrush, QPen, QFont, QMouseEvent,
)

from ..tags import TagManager


class TagLineEdit(QLineEdit):
    tag_added = pyqtSignal(str)

    def __init__(self, tag_manager: Optional[TagManager] = None, parent=None):
        super().__init__(parent)
        self._tag_manager = tag_manager
        self._completer = None
        self._placeholder_text = "输入标签，按回车添加"
        self.setPlaceholderText(self._placeholder_text)
        self._init_completer()
        self.textChanged.connect(self._on_text_changed)
        self.installEventFilter(self)

    def set_tag_manager(self, tag_manager: TagManager):
        self._tag_manager = tag_manager
        self._update_completer()

    def _init_completer(self):
        self._completer = QCompleter([], self)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.setCompleter(self._completer)

    def _update_completer(self):
        if not self._tag_manager:
            return
        all_tags = [t.name for t in self._tag_manager.get_all_tags()]
        history = self._tag_manager.get_history_suggestions(20)
        all_tags.extend(history)
        all_tags = list(dict.fromkeys(all_tags))
        model = self._completer.model()
        model.setStringList(all_tags)

    def _on_text_changed(self, text: str):
        if self._tag_manager and "," in text:
            parts = [p.strip() for p in text.split(",") if p.strip()]
            if len(parts) > 1:
                for p in parts[:-1]:
                    self.tag_added.emit(p)
                self.setText(parts[-1] if parts[-1] else "")

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.KeyPress and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Comma):
            text = self.text().strip()
            if text:
                self.tag_added.emit(text)
                self.clear()
            return True
        return super().eventFilter(obj, event)

    def refresh_suggestions(self):
        self._update_completer()

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() == Qt.Key.Key_Tab and self._completer.popup().isVisible():
            indexes = self._completer.popup().selectedIndexes()
            if indexes:
                self.setText(indexes[0].data())
                self._completer.popup().hide()
                return
        super().keyPressEvent(event)


class TagChip(QFrame):
    remove_clicked = pyqtSignal(str)
    clicked = pyqtSignal(str)

    def __init__(self, tag_name: str, color: str = "#4a9eff", show_remove: bool = True, parent=None):
        super().__init__(parent)
        self._tag_name = tag_name
        self._color = color
        self._show_remove = show_remove
        self._init_ui()
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)

        self._label = QLabel(self._tag_name)
        self._label.setStyleSheet(f"color: {self._color}; font-weight: 500;")
        layout.addWidget(self._label)

        if self._show_remove:
            self._remove_btn = QPushButton("×")
            self._remove_btn.setFixedSize(18, 18)
            self._remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._remove_btn.setStyleSheet(f"""
                QPushButton {{
                    border: none;
                    border-radius: 9px;
                    background: {self._color};
                    color: white;
                    font-size: 14px;
                    font-weight: bold;
                    padding: 0;
                }}
                QPushButton:hover {{
                    background: #ff6b6b;
                }}
            """)
            self._remove_btn.clicked.connect(lambda: self.remove_clicked.emit(self._tag_name))
            layout.addWidget(self._remove_btn)

        self.setStyleSheet(f"""
            TagChip {{
                background: {self._color}22;
                border: 1px solid {self._color}66;
                border-radius: 14px;
            }}
            TagChip:hover {{
                background: {self._color}33;
            }}
        """)

        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        width = self._label.sizeHint().width() + 24
        if self._show_remove:
            width += 22
        return QSize(width, 28)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self._tag_name)
        super().mousePressEvent(event)

    def get_tag_name(self) -> str:
        return self._tag_name


class TagListWidget(QWidget):
    tags_changed = pyqtSignal(list)
    tag_clicked = pyqtSignal(str)

    def __init__(self, tag_manager: Optional[TagManager] = None, parent=None):
        super().__init__(parent)
        self._tag_manager = tag_manager
        self._tags: List[str] = []
        self._tag_colors: Dict[str, str] = {}
        self._init_ui()
        self.setAcceptDrops(True)
        self._drag_start_pos: Optional[QPoint] = None
        self._dragged_chip: Optional[TagChip] = None

    def _init_ui(self):
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.setMinimumHeight(36)
        self._empty_label = QLabel("暂无标签，点击上方输入框添加")
        self._empty_label.setStyleSheet("color: #999; font-style: italic;")
        self._layout.addWidget(self._empty_label)
        self._update_visible()

    def set_tag_manager(self, tag_manager: TagManager):
        self._tag_manager = tag_manager

    def set_tags(self, tags: List[str]):
        self._tags = list(tags)
        self._rebuild_chips()
        self.tags_changed.emit(self._tags)

    def get_tags(self) -> List[str]:
        return list(self._tags)

    def add_tag(self, tag_name: str):
        tag_name = tag_name.strip()
        if not tag_name or tag_name in self._tags:
            return
        self._tags.append(tag_name)
        if self._tag_manager:
            tag = self._tag_manager.get_tag_by_name(tag_name)
            if tag:
                self._tag_colors[tag_name] = tag.color
        self._add_chip(tag_name)
        self._update_visible()
        self.tags_changed.emit(self._tags)

    def remove_tag(self, tag_name: str):
        if tag_name in self._tags:
            self._tags.remove(tag_name)
            self._tag_colors.pop(tag_name, None)
            self._rebuild_chips()
            self.tags_changed.emit(self._tags)

    def clear_tags(self):
        self._tags.clear()
        self._tag_colors.clear()
        self._rebuild_chips()

    def _add_chip(self, tag_name: str):
        color = self._tag_colors.get(tag_name, "#4a9eff")
        chip = TagChip(tag_name, color)
        chip.remove_clicked.connect(self.remove_tag)
        chip.clicked.connect(self.tag_clicked.emit)
        chip.installEventFilter(self)
        for i in range(self._layout.count() - 1):
            item = self._layout.itemAt(i)
            if item and item.widget():
                self._layout.removeItem(item)
        for t in self._tags:
            c = self._tag_colors.get(t, "#4a9eff")
            new_chip = TagChip(t, c)
            new_chip.remove_clicked.connect(self.remove_tag)
            new_chip.clicked.connect(self.tag_clicked.emit)
            new_chip.installEventFilter(self)
            self._layout.insertWidget(self._layout.count() - 1, new_chip)

    def _rebuild_chips(self):
        while self._layout.count() > 1:
            item = self._layout.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        for tag_name in self._tags:
            color = self._tag_colors.get(tag_name, "#4a9eff")
            chip = TagChip(tag_name, color)
            chip.remove_clicked.connect(self.remove_tag)
            chip.clicked.connect(self.tag_clicked.emit)
            chip.installEventFilter(self)
            self._layout.insertWidget(self._layout.count() - 1, chip)
        self._update_visible()

    def _update_visible(self):
        self._empty_label.setVisible(len(self._tags) == 0)

    def eventFilter(self, obj, event):
        if isinstance(obj, TagChip):
            if event.type() == QEvent.Type.MouseButtonPress:
                if event.button() == Qt.MouseButton.LeftButton:
                    self._drag_start_pos = event.globalPosition().toPoint()
                    self._dragged_chip = obj
            elif event.type() == QEvent.Type.MouseMove:
                if self._drag_start_pos and self._dragged_chip:
                    diff = event.globalPosition().toPoint() - self._drag_start_pos
                    if diff.manhattanLength() > 10:
                        self._start_drag(self._dragged_chip)
                        return True
            elif event.type() == QEvent.Type.MouseButtonRelease:
                self._drag_start_pos = None
                self._dragged_chip = None
        return super().eventFilter(obj, event)

    def _start_drag(self, chip: TagChip):
        from PyQt6.QtGui import QDrag, QPixmap
        from PyQt6.QtCore import QMimeData
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(chip.get_tag_name())
        drag.setMimeData(mime)
        pixmap = QPixmap(chip.size())
        chip.render(pixmap)
        drag.setPixmap(pixmap)
        result = drag.exec(Qt.DropAction.MoveAction)
        if result == Qt.DropAction.MoveAction:
            target_pos = self.mapFromGlobal(drag.target().mapToGlobal(QPoint(0, 0))) if hasattr(drag, 'target') else self.mapFromGlobal(QCursor.pos())
            self._reorder_tags(chip.get_tag_name(), target_pos)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        if event.mimeData().hasText():
            tag_name = event.mimeData().text()
            pos = event.position().toPoint()
            self._reorder_tags(tag_name, pos)
            event.acceptProposedAction()

    def _reorder_tags(self, dragged_tag: str, drop_pos: QPoint):
        if dragged_tag not in self._tags:
            return
        old_index = self._tags.index(dragged_tag)
        new_index = 0
        for i in range(self._layout.count() - 1):
            item = self._layout.itemAt(i)
            if item and item.widget():
                widget = item.widget()
                widget_rect = widget.geometry()
                if drop_pos.x() < widget_rect.center().x():
                    new_index = i
                    break
                else:
                    new_index = i + 1
        if new_index != old_index:
            if new_index > old_index:
                new_index -= 1
            self._tags.pop(old_index)
            self._tags.insert(new_index, dragged_tag)
            self._rebuild_chips()
            self.tags_changed.emit(self._tags)


class TagInputWidget(QWidget):
    tags_changed = pyqtSignal(list)
    tag_clicked = pyqtSignal(str)

    def __init__(self, tag_manager: Optional[TagManager] = None, parent=None):
        super().__init__(parent)
        self._tag_manager = tag_manager
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._tag_edit = TagLineEdit(self._tag_manager)
        self._tag_edit.tag_added.connect(self._on_tag_added)
        layout.addWidget(self._tag_edit)

        self._tag_list = TagListWidget(self._tag_manager)
        self._tag_list.tags_changed.connect(self.tags_changed)
        self._tag_list.tag_clicked.connect(self.tag_clicked)
        layout.addWidget(self._tag_list)

    def set_tag_manager(self, tag_manager: TagManager):
        self._tag_manager = tag_manager
        self._tag_edit.set_tag_manager(tag_manager)
        self._tag_list.set_tag_manager(tag_manager)

    def set_tags(self, tags: List[str]):
        self._tag_list.set_tags(tags)

    def get_tags(self) -> List[str]:
        return self._tag_list.get_tags()

    def add_tag(self, tag_name: str):
        self._tag_list.add_tag(tag_name)

    def clear(self):
        self._tag_edit.clear()
        self._tag_list.clear_tags()

    def refresh_suggestions(self):
        self._tag_edit.refresh_suggestions()

    def _on_tag_added(self, tag_name: str):
        self.add_tag(tag_name)
        self.refresh_suggestions()
