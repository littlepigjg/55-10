from pathlib import Path
from typing import List

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QStatusBar, QMessageBox, QTabWidget, QLabel, QApplication,
    QFileDialog, QLineEdit, QPushButton, QHBoxLayout, QWidget,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QAction, QIcon

from ..models import BookMeta
from ..scanner import BookshelfScanner
from ..metadata_parser import MetadataParser
from ..metadata_editor import MetadataEditor
from ..network_source import NetworkSourceManager
from ..converter import FormatConverter
from ..tags import TagManager

from .scanner_panel import ScannerPanel
from .book_table import BookTableWidget
from .edit_panel import MetadataEditPanel
from .search_dialog import OnlineSearchDialog
from .convert_dialog import ConvertDialog
from .workers import ScanWorker, ParseWorker
from .tag_manager_dialog import TagManagerDialog
from .auto_tag_dialog import AutoTagDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("📚 电子书元数据管理器")
        self.setMinimumSize(1200, 700)

        self._books: list = []
        self._scanner = BookshelfScanner()
        self._parser = MetadataParser()
        self._editor = MetadataEditor()
        self._source_manager = NetworkSourceManager()
        self._converter = FormatConverter()
        self._tag_manager = TagManager()
        self._filter_tags: List[str] = []

        self._init_ui()
        self._init_menu()
        self._init_statusbar()

    def _init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(8, 8, 8, 8)

        self.scanner_panel = ScannerPanel()
        self.scanner_panel.scan_requested.connect(self._on_scan_requested)
        main_layout.addWidget(self.scanner_panel)

        filter_bar = QWidget()
        filter_layout = QHBoxLayout(filter_bar)
        filter_layout.setContentsMargins(0, 0, 0, 8)

        filter_layout.addWidget(QLabel("🏷️ 标签筛选:"))
        self._tag_filter_edit = QLineEdit()
        self._tag_filter_edit.setPlaceholderText("输入标签筛选书籍，多个标签用逗号分隔")
        self._tag_filter_edit.returnPressed.connect(self._apply_tag_filter)
        filter_layout.addWidget(self._tag_filter_edit, 1)

        self._apply_filter_btn = QPushButton("筛选")
        self._apply_filter_btn.clicked.connect(self._apply_tag_filter)
        filter_layout.addWidget(self._apply_filter_btn)

        self._clear_filter_btn = QPushButton("清除")
        self._clear_filter_btn.clicked.connect(self._clear_tag_filter)
        filter_layout.addWidget(self._clear_filter_btn)

        self._filter_status_label = QLabel("")
        filter_layout.addWidget(self._filter_status_label)

        main_layout.addWidget(filter_bar)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.book_table = BookTableWidget()
        self.book_table.selection_changed.connect(self._on_selection_changed)
        self.book_table.edit_requested.connect(self._on_edit_requested)
        self.book_table.convert_requested.connect(self._on_convert_requested)
        self.book_table.search_meta_requested.connect(self._on_search_meta_requested)
        splitter.addWidget(self.book_table)

        self.edit_panel = MetadataEditPanel(self._tag_manager)
        self.edit_panel.save_requested.connect(self._on_save_metadata)
        self.edit_panel.open_tag_manager_requested.connect(self._open_tag_manager)
        self.edit_panel.auto_tag_requested.connect(self._on_auto_tag_requested)
        splitter.addWidget(self.edit_panel)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 1)
        main_layout.addWidget(splitter)

        self.setStyleSheet("""
            QMainWindow { background: #f5f6fa; }
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 6px;
            }
            QTableWidget {
                border: 1px solid #ddd;
                border-radius: 4px;
                gridline-color: #eee;
                selection-background-color: #4a9eff33;
                selection-color: #000;
            }
            QTableWidget::item:hover { background: #f0f7ff; }
            QHeaderView::section {
                background: #fafafa;
                border: none;
                border-bottom: 2px solid #ddd;
                padding: 6px;
                font-weight: bold;
            }
            QLineEdit, QTextEdit, QComboBox {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QLineEdit:focus, QTextEdit:focus {
                border-color: #4a9eff;
            }
            QPushButton {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 4px 12px;
                background: white;
            }
            QPushButton:hover { background: #f0f7ff; border-color: #4a9eff; }
        """)

    def _init_menu(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件(&F)")
        import_action = QAction("导入文件(&I)...", self)
        import_action.triggered.connect(self._import_files)
        file_menu.addAction(import_action)

        import_dir_action = QAction("导入目录(&D)...", self)
        import_dir_action.triggered.connect(self._import_directory)
        file_menu.addAction(import_dir_action)

        file_menu.addSeparator()
        exit_action = QAction("退出(&Q)", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        edit_menu = menubar.addMenu("编辑(&E)")
        batch_edit_action = QAction("批量编辑(&B)", self)
        batch_edit_action.triggered.connect(lambda: self._on_edit_requested(self.book_table.get_selected_books()))
        edit_menu.addAction(batch_edit_action)

        search_meta_action = QAction("在线搜索元数据(&S)", self)
        search_meta_action.triggered.connect(lambda: self._on_search_meta_requested(self.book_table.get_selected_books()))
        edit_menu.addAction(search_meta_action)

        tool_menu = menubar.addMenu("工具(&T)")
        convert_action = QAction("格式转换(&C)...", self)
        convert_action.triggered.connect(lambda: self._on_convert_requested(self.book_table.get_selected_books()))
        tool_menu.addAction(convert_action)

        tag_manage_action = QAction("🏷️ 标签管理(&M)...", self)
        tag_manage_action.triggered.connect(self._open_tag_manager)
        tool_menu.addAction(tag_manage_action)

        auto_tag_action = QAction("🤖 批量自动打标签(&A)...", self)
        auto_tag_action.triggered.connect(lambda: self._on_auto_tag_requested(self._books))
        tool_menu.addAction(auto_tag_action)

        calibre_status = QAction("Calibre 状态检查", self)
        calibre_status.triggered.connect(self._check_calibre)
        tool_menu.addAction(calibre_status)

        help_menu = menubar.addMenu("帮助(&H)")
        about_action = QAction("关于(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _init_statusbar(self):
        self.statusBar().showMessage("就绪")

    def _on_scan_requested(self, directories: list, recursive: bool):
        self.statusBar().showMessage("正在扫描目录...")
        self._scan_worker = ScanWorker(directories, recursive)
        self._scan_worker.progress.connect(self.scanner_panel.on_scan_progress)
        self._scan_worker.finished_signal.connect(self._on_scan_finished)
        self._scan_worker.start()

    def _on_scan_finished(self, files: list):
        self.scanner_panel.on_scan_complete(len(files))
        if not files:
            self.statusBar().showMessage("未找到电子书文件")
            return
        self.statusBar().showMessage(f"扫描到 {len(files)} 个文件，正在解析元数据...")
        self._parse_worker = ParseWorker(files)
        self._parse_worker.progress.connect(
            lambda c, t, p: self.statusBar().showMessage(f"解析中 {c}/{t}: {Path(p).name}")
        )
        self._parse_worker.finished_signal.connect(self._on_parse_finished)
        self._parse_worker.start()

    def _on_parse_finished(self, books: list):
        self._books = books
        self.book_table.load_books(books)
        self.statusBar().showMessage(f"已加载 {len(books)} 本电子书")

    def _on_selection_changed(self, selected: list):
        self.edit_panel.set_books(selected)
        self.statusBar().showMessage(f"已选择 {len(selected)} 本")

    def _on_edit_requested(self, books: list):
        if books:
            self.edit_panel.set_books(books)

    def _on_save_metadata(self, books: list, changes: dict):
        self._editor.apply_batch(books, changes)
        for book in books:
            if book.file_format == "epub":
                self._editor.save_epub_metadata(book)
        self._refresh_book_table()
        self.statusBar().showMessage(f"已更新 {len(books)} 本书的元数据")

    def _on_convert_requested(self, books: list):
        if not books:
            books = self.book_table.get_selected_books()
        if not books:
            QMessageBox.information(self, "提示", "请先选择要转换的书籍")
            return
        dialog = ConvertDialog(books, self._converter, self)
        dialog.exec()

    def _import_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择电子书文件", "",
            "电子书 (*.epub *.mobi *.pdf);;所有文件 (*)"
        )
        if files:
            self._parse_and_add(files)

    def _import_directory(self):
        d = QFileDialog.getExistingDirectory(self, "选择电子书目录")
        if d:
            files = self._scanner.scan_directory(d)
            if files:
                self._parse_and_add(files)

    def _parse_and_add(self, files: list):
        existing_paths = {b.file_path for b in self._books}
        new_files = [f for f in files if f not in existing_paths]
        if not new_files:
            self.statusBar().showMessage("文件已存在于列表中")
            return
        parser = MetadataParser()
        for f in new_files:
            try:
                book = parser.parse(f)
                self._books.append(book)
            except Exception:
                self._books.append(BookMeta(file_path=f, file_format=Path(f).suffix.lstrip("."), title=Path(f).stem))
        self.book_table.load_books(self._books)
        self.statusBar().showMessage(f"已导入 {len(new_files)} 本电子书")

    def _check_calibre(self):
        if self._converter.is_calibre_available:
            QMessageBox.information(self, "Calibre 状态", "✅ Calibre (ebook-convert) 已安装且可用")
        else:
            QMessageBox.warning(
                self, "Calibre 状态",
                "❌ 未检测到 Calibre\n\n格式转换功能需要 Calibre 支持。\n"
                "请从 https://calibre-ebook.com 下载安装，\n"
                "并确保 ebook-convert 在系统 PATH 中。"
            )

    def _show_about(self):
        QMessageBox.about(
            self, "关于",
            "📚 电子书元数据管理器 v1.0\n\n"
            "支持 EPUB/MOBI/PDF 元数据编辑与格式转换\n"
            "元数据来源: 豆瓣读书、OpenLibrary\n"
            "格式转换依赖: Calibre (ebook-convert)\n"
            "智能标签系统: 自动分类、标签云、相似度合并"
        )

    def _open_tag_manager(self):
        dialog = TagManagerDialog(self._tag_manager, self)
        dialog.tags_modified.connect(self._on_tags_modified)
        dialog.exec()

    def _on_tags_modified(self):
        self._refresh_book_table()
        self.edit_panel.refresh_suggestions()

    def _on_auto_tag_requested(self, books: list):
        if not books:
            QMessageBox.information(self, "提示", "请先选择书籍")
            return
        dialog = AutoTagDialog(books, self._tag_manager, self)
        dialog.tags_applied.connect(self._on_auto_tags_applied)
        dialog.exec()

    def _on_auto_tags_applied(self, applied_tags: dict):
        for book_path, tags in applied_tags.items():
            for book in self._books:
                if book.file_path == book_path:
                    book.tags = tags
                    break
        self._refresh_book_table()
        self.edit_panel.refresh_suggestions()

    def _apply_tag_filter(self):
        text = self._tag_filter_edit.text().strip()
        if not text:
            self._clear_tag_filter()
            return
        tag_names = [t.strip() for t in text.split(",") if t.strip()]
        self._filter_tags = tag_names
        matching_books = self._tag_manager.get_books_by_tags(tag_names, match_all=True)
        if not matching_books:
            matching_books = self._tag_manager.get_books_by_tags(tag_names, match_all=False)
        filtered = [b for b in self._books if b.file_path in matching_books]
        for book in self._books:
            book_tags = [bt.tag_name for bt in self._tag_manager.get_book_tags(book.file_path)]
            if any(t.lower() in [bt.lower() for bt in book_tags] for t in tag_names):
                if book not in filtered:
                    filtered.append(book)
        self.book_table.load_books(filtered)
        self._filter_status_label.setText(f"找到 {len(filtered)} 本匹配的书籍")

    def _clear_tag_filter(self):
        self._filter_tags = []
        self._tag_filter_edit.clear()
        self._filter_status_label.clear()
        self.book_table.load_books(self._books)

    def _refresh_book_table(self):
        if self._filter_tags:
            self._apply_tag_filter()
        else:
            self.book_table.load_books(self._books)

    def _on_search_meta_requested(self, books: list):
        if not books:
            QMessageBox.information(self, "提示", "请先选择书籍")
            return
        dialog = OnlineSearchDialog(books, self._source_manager, self)
        if dialog.exec() == OnlineSearchDialog.DialogCode.Accepted:
            data = dialog.get_selected_data()
            if data:
                overwrite = QMessageBox.question(
                    self,
                    "确认",
                    "是否用搜索结果覆盖已有元数据？\n选\"是\"覆盖全部，选\"否\"仅填充空字段",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel,
                )
                if overwrite == QMessageBox.StandardButton.Cancel:
                    return
                for book in books:
                    self._editor.merge_from_source(book, data, overwrite=(overwrite == QMessageBox.StandardButton.Yes))
                    if "tags" in data and data["tags"]:
                        for tag in data["tags"]:
                            self._tag_manager.add_book_tag(book.file_path, tag, added_by="douban")
                    if book.file_format == "epub":
                        self._editor.save_epub_metadata(book)
                self._refresh_book_table()
                self.statusBar().showMessage(f"已从在线源填充 {len(books)} 本书的元数据")
