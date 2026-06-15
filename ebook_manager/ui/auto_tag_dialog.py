from typing import List, Dict, Optional
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QTableWidget, QTableWidgetItem, QHeaderView, QCheckBox, QGroupBox,
    QProgressDialog, QDialogButtonBox, QLineEdit, QComboBox, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor

from ..tags import TagManager, AutoTagger
from ..models import BookMeta


class AutoTagDialog(QDialog):
    tags_applied = pyqtSignal(dict)

    def __init__(self, books: List[BookMeta], tag_manager: TagManager, parent=None):
        super().__init__(parent)
        self._books = books
        self._tag_manager = tag_manager
        self._auto_tagger = AutoTagger()
        self._inferred_tags: Dict[str, List[str]] = {}
        self._init_ui()
        self.setWindowTitle("🏷️ 批量自动打标签")
        self.resize(800, 600)
        self._infer_tags()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        options_group = QGroupBox("自动识别选项")
        options_layout = QHBoxLayout(options_group)

        self._cb_filename = QCheckBox("从文件名识别")
        self._cb_filename.setChecked(True)
        self._cb_filename.stateChanged.connect(self._infer_tags)
        options_layout.addWidget(self._cb_filename)

        self._cb_metadata = QCheckBox("从元数据识别")
        self._cb_metadata.setChecked(True)
        self._cb_metadata.stateChanged.connect(self._infer_tags)
        options_layout.addWidget(self._cb_metadata)

        self._cb_language = QCheckBox("根据语言打标签")
        self._cb_language.setChecked(True)
        self._cb_language.stateChanged.connect(self._infer_tags)
        options_layout.addWidget(self._cb_language)

        self._cb_format = QCheckBox("根据格式打标签")
        self._cb_format.setChecked(True)
        self._cb_format.stateChanged.connect(self._infer_tags)
        options_layout.addWidget(self._cb_format)

        options_layout.addStretch()
        layout.addWidget(options_group)

        preview_label = QLabel("预览（可手动调整，取消勾选的标签不会被应用）:")
        layout.addWidget(preview_label)

        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(["书名", "文件", "识别到的标签", "应用"])
        self._table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self._table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self._table, 1)

        summary_layout = QHBoxLayout()
        self._summary_label = QLabel("")
        summary_layout.addWidget(self._summary_label)
        summary_layout.addStretch()

        add_tag_label = QLabel("为所有书籍添加标签:")
        summary_layout.addWidget(add_tag_label)

        self._add_tag_edit = QLineEdit()
        self._add_tag_edit.setPlaceholderText("输入标签，按回车添加")
        self._add_tag_edit.returnPressed.connect(self._add_common_tag)
        summary_layout.addWidget(self._add_tag_edit)

        add_btn = QPushButton("添加")
        add_btn.clicked.connect(self._add_common_tag)
        summary_layout.addWidget(add_btn)

        layout.addLayout(summary_layout)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("✅ 应用标签")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self._apply_tags)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _infer_tags(self):
        self._inferred_tags.clear()
        progress = QProgressDialog("正在分析书籍...", "取消", 0, len(self._books), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)

        for i, book in enumerate(self._books):
            if progress.wasCanceled():
                break
            progress.setValue(i)
            progress.setLabelText(f"分析中: {book.title}")

            tags = []
            if self._cb_filename.isChecked():
                filename_tags = self._auto_tagger.infer_tags_from_filename(book.file_path)
                tags.extend(filename_tags)

            if self._cb_metadata.isChecked():
                meta_tags = self._auto_tagger.infer_tags_from_metadata(
                    title=book.title,
                    author=book.author,
                    description=book.description,
                    language=book.language if self._cb_language.isChecked() else "",
                )
                tags.extend(meta_tags)

            if self._cb_format.isChecked():
                fmt = book.file_format.lower()
                format_tags = []
                if fmt == "pdf":
                    format_tags.append("PDF")
                elif fmt in ["epub"]:
                    format_tags.append("EPUB")
                elif fmt in ["mobi", "azw", "azw3"]:
                    format_tags.append("MOBI")
                if format_tags:
                    format_tags.append("电子书")
                tags.extend(format_tags)

            unique = list(dict.fromkeys(tags))
            if unique:
                self._inferred_tags[book.file_path] = unique

        progress.setValue(len(self._books))
        self._refresh_table()

    def _refresh_table(self):
        self._table.setRowCount(0)
        self._table.setRowCount(len(self._books))

        total_tags = 0
        books_with_tags = 0

        for row, book in enumerate(self._books):
            title_item = QTableWidgetItem(book.title or Path(book.file_path).stem)
            self._table.setItem(row, 0, title_item)

            file_item = QTableWidgetItem(book.file_path)
            self._table.setItem(row, 1, file_item)

            tags = self._inferred_tags.get(book.file_path, [])
            tags_item = QTableWidgetItem(", ".join(tags) if tags else "未识别到标签")
            if not tags:
                tags_item.setForeground(QColor("#999"))
            self._table.setItem(row, 2, tags_item)

            apply_cb = QCheckBox()
            apply_cb.setChecked(len(tags) > 0)
            self._table.setCellWidget(row, 3, apply_cb)

            if tags:
                total_tags += len(tags)
                books_with_tags += 1

        self._summary_label.setText(
            f"共 {len(self._books)} 本书，识别到 {books_with_tags} 本书共 {total_tags} 个标签"
        )

    def _add_common_tag(self):
        tag_name = self._add_tag_edit.text().strip()
        if not tag_name:
            return
        for book in self._books:
            if book.file_path not in self._inferred_tags:
                self._inferred_tags[book.file_path] = []
            if tag_name not in self._inferred_tags[book.file_path]:
                self._inferred_tags[book.file_path].append(tag_name)
        self._add_tag_edit.clear()
        self._refresh_table()

    def _apply_tags(self):
        applied = {}
        for row, book in enumerate(self._books):
            apply_cb = self._table.cellWidget(row, 3)
            if apply_cb and apply_cb.isChecked():
                tags = self._inferred_tags.get(book.file_path, [])
                if tags:
                    for tag in tags:
                        self._tag_manager.add_book_tag(book.file_path, tag, added_by="auto")
                    applied[book.file_path] = tags

        if applied:
            self.tags_applied.emit(applied)
            QMessageBox.information(self, "完成", f"已为 {len(applied)} 本书添加标签")
            self.accept()
        else:
            QMessageBox.information(self, "提示", "没有选择要应用标签的书籍")
            self.reject()
