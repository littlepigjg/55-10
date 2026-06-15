from typing import List, Dict, Optional
from pathlib import Path

from PyQt6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QPushButton,
    QLabel, QListWidget, QListWidgetItem, QTreeWidget, QTreeWidgetItem,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QFileDialog,
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QGroupBox,
    QProgressDialog, QScrollArea, QGraphicsView, QGraphicsScene, QPixmap,
    QMenu, QAbstractItemView, QSplitter, QDialogButtonBox,
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QIcon, QColor, QAction, QCursor

from ..tags import TagManager, TagSimilarity, TagCloudGenerator, TagStatistics


class TagManagerDialog(QDialog):
    tags_modified = pyqtSignal()

    def __init__(self, tag_manager: TagManager, parent=None):
        super().__init__(parent)
        self._tag_manager = tag_manager
        self._similarity = TagSimilarity()
        self._cloud_generator = TagCloudGenerator()
        self._statistics = TagStatistics(tag_manager._tags, tag_manager._book_tags)
        self._init_ui()
        self.setWindowTitle("🏷️ 智能标签管理")
        self.resize(1000, 700)
        self._refresh_all()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        self._tabs = QTabWidget()

        self._tabs.addTab(self._create_browse_tab(), "浏览")
        self._tabs.addTab(self._create_cloud_tab(), "标签云")
        self._tabs.addTab(self._create_merge_tab(), "合并管理")
        self._tabs.addTab(self._create_hierarchy_tab(), "层级结构")
        self._tabs.addTab(self._create_stats_tab(), "统计报表")

        layout.addWidget(self._tabs)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Close
        )
        buttons.rejected.connect(self.accept)
        layout.addWidget(buttons)

    def _create_browse_tab(self) -> QWidget:
        widget = QWidget()
        layout = QHBoxLayout(widget)

        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        search_layout = QHBoxLayout()
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("搜索标签...")
        self._search_edit.textChanged.connect(self._filter_tags)
        search_layout.addWidget(self._search_edit)
        left_layout.addLayout(search_layout)

        self._tag_list = QListWidget()
        self._tag_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._tag_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tag_list.customContextMenuRequested.connect(self._tag_list_context_menu)
        left_layout.addWidget(self._tag_list)

        btn_layout = QHBoxLayout()
        add_btn = QPushButton("新增")
        add_btn.clicked.connect(self._add_new_tag)
        btn_layout.addWidget(add_btn)
        delete_btn = QPushButton("删除")
        delete_btn.clicked.connect(self._delete_selected_tags)
        btn_layout.addWidget(delete_btn)
        left_layout.addLayout(btn_layout)

        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        detail_group = QGroupBox("标签详情")
        detail_layout = QVBoxLayout(detail_group)

        form_layout = QWidget()
        form = QVBoxLayout(form_layout)
        form.setContentsMargins(0, 0, 0, 0)

        self._detail_name = QLineEdit()
        self._detail_name.setPlaceholderText("标签名称")
        form.addWidget(QLabel("名称:"))
        form.addWidget(self._detail_name)

        self._detail_color = QLineEdit()
        self._detail_color.setPlaceholderText("#4a9eff")
        form.addWidget(QLabel("颜色:"))
        form.addWidget(self._detail_color)

        self._detail_desc = QLineEdit()
        self._detail_desc.setPlaceholderText("标签描述")
        form.addWidget(QLabel("描述:"))
        form.addWidget(self._detail_desc)

        self._detail_aliases = QLineEdit()
        self._detail_aliases.setPlaceholderText("别名，用逗号分隔")
        form.addWidget(QLabel("别名:"))
        form.addWidget(self._detail_aliases)

        self._detail_parent = QComboBox()
        self._detail_parent.addItem("无", None)
        form.addWidget(QLabel("父标签:"))
        form.addWidget(self._detail_parent)

        detail_layout.addWidget(form_layout)

        save_btn = QPushButton("💾 保存修改")
        save_btn.clicked.connect(self._save_tag_details)
        detail_layout.addWidget(save_btn)

        right_layout.addWidget(detail_group)

        info_group = QGroupBox("使用信息")
        info_layout = QVBoxLayout(info_group)
        self._usage_label = QLabel("未选择标签")
        info_layout.addWidget(self._usage_label)
        self._books_label = QLabel("")
        info_layout.addWidget(self._books_label)
        right_layout.addWidget(info_group)

        right_layout.addStretch()

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter)

        self._tag_list.itemSelectionChanged.connect(self._on_tag_selected)

        return widget

    def _create_cloud_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        control_layout = QHBoxLayout()

        control_layout.addWidget(QLabel("最少使用次数:"))
        self._min_count = QSpinBox()
        self._min_count.setRange(0, 100)
        self._min_count.setValue(0)
        control_layout.addWidget(self._min_count)

        control_layout.addWidget(QLabel("最大标签数:"))
        self._max_tags = QSpinBox()
        self._max_tags.setRange(10, 500)
        self._max_tags.setValue(200)
        control_layout.addWidget(self._max_tags)

        self._cloud_type = QComboBox()
        self._cloud_type.addItems(["图片 (wordcloud)", "SVG", "HTML"])
        control_layout.addWidget(self._cloud_type)

        generate_btn = QPushButton("🔄 生成")
        generate_btn.clicked.connect(self._generate_tag_cloud)
        control_layout.addWidget(generate_btn)

        save_btn = QPushButton("💾 保存")
        save_btn.clicked.connect(self._save_tag_cloud)
        control_layout.addWidget(save_btn)

        control_layout.addStretch()
        layout.addLayout(control_layout)

        self._cloud_scroll = QScrollArea()
        self._cloud_scroll.setWidgetResizable(True)
        self._cloud_scroll.setBackgroundRole(1)
        layout.addWidget(self._cloud_scroll)

        self._cloud_label = QLabel("点击生成按钮生成标签云")
        self._cloud_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._cloud_label.setStyleSheet("color: #999; font-size: 14px;")
        self._cloud_scroll.setWidget(self._cloud_label)

        return widget

    def _create_merge_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        control_layout = QHBoxLayout()

        control_layout.addWidget(QLabel("相似度阈值:"))
        self._merge_threshold = QDoubleSpinBox()
        self._merge_threshold.setRange(0.5, 0.99)
        self._merge_threshold.setSingleStep(0.05)
        self._merge_threshold.setValue(0.8)
        control_layout.addWidget(self._merge_threshold)

        scan_btn = QPushButton("🔍 扫描重复标签")
        scan_btn.clicked.connect(self._scan_similar_tags)
        control_layout.addWidget(scan_btn)

        auto_merge_btn = QPushButton("✨ 一键智能合并")
        auto_merge_btn.clicked.connect(self._auto_merge_tags)
        control_layout.addWidget(auto_merge_btn)

        control_layout.addStretch()
        layout.addLayout(control_layout)

        self._merge_table = QTableWidget()
        self._merge_table.setColumnCount(5)
        self._merge_table.setHorizontalHeaderLabels(["主标签", "重复标签", "相似度", "置信度", "操作"])
        self._merge_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._merge_table)

        return widget

    def _create_hierarchy_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        control_layout = QHBoxLayout()

        add_path_btn = QPushButton("➕ 添加层级路径")
        add_path_btn.clicked.connect(self._add_hierarchy_path)
        control_layout.addWidget(add_path_btn)

        expand_all_btn = QPushButton("📂 展开全部")
        expand_all_btn.clicked.connect(lambda: self._hierarchy_tree.expandAll())
        control_layout.addWidget(expand_all_btn)

        collapse_all_btn = QPushButton("📁 折叠全部")
        collapse_all_btn.clicked.connect(lambda: self._hierarchy_tree.collapseAll())
        control_layout.addWidget(collapse_all_btn)

        control_layout.addStretch()
        layout.addLayout(control_layout)

        self._hierarchy_tree = QTreeWidget()
        self._hierarchy_tree.setHeaderLabels(["标签", "使用次数", "路径"])
        self._hierarchy_tree.setColumnWidth(0, 250)
        self._hierarchy_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._hierarchy_tree.customContextMenuRequested.connect(self._hierarchy_context_menu)
        layout.addWidget(self._hierarchy_tree)

        return widget

    def _create_stats_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        top_group = QGroupBox("热门标签 TOP50")
        top_layout = QVBoxLayout(top_group)

        self._top_table = QTableWidget()
        self._top_table.setColumnCount(3)
        self._top_table.setHorizontalHeaderLabels(["排名", "标签", "使用次数"])
        self._top_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        top_layout.addWidget(self._top_table)

        layout.addWidget(top_group, 1)

        bottom_group = QGroupBox("操作")
        bottom_layout = QHBoxLayout(bottom_group)

        export_csv_btn = QPushButton("📊 导出 CSV")
        export_csv_btn.clicked.connect(self._export_csv)
        bottom_layout.addWidget(export_csv_btn)

        export_json_btn = QPushButton("📄 导出 JSON")
        export_json_btn.clicked.connect(self._export_json)
        bottom_layout.addWidget(export_json_btn)

        show_report_btn = QPushButton("📋 显示报表")
        show_report_btn.clicked.connect(self._show_report)
        bottom_layout.addWidget(show_report_btn)

        bottom_layout.addStretch()
        layout.addWidget(bottom_group)

        return widget

    def _refresh_all(self):
        self._refresh_tag_list()
        self._refresh_hierarchy_tree()
        self._refresh_stats()
        self._refresh_parent_combobox()

    def _refresh_tag_list(self):
        filter_text = self._search_edit.text().lower() if hasattr(self, '_search_edit') else ""
        self._tag_list.clear()
        for tag in self._tag_manager.get_all_tags():
            if filter_text and filter_text not in tag.name.lower():
                continue
            item = QListWidgetItem(f"{tag.name} ({tag.usage_count})")
            item.setData(Qt.ItemDataRole.UserRole, tag.id)
            item.setForeground(QColor(tag.color))
            self._tag_list.addItem(item)

    def _refresh_parent_combobox(self):
        current_data = self._detail_parent.currentData() if hasattr(self, '_detail_parent') else None
        self._detail_parent.clear()
        self._detail_parent.addItem("无", None)
        for tag in self._tag_manager.get_all_tags():
            self._detail_parent.addItem(tag.name, tag.id)
        if current_data is not None:
            index = self._detail_parent.findData(current_data)
            if index >= 0:
                self._detail_parent.setCurrentIndex(index)

    def _refresh_hierarchy_tree(self):
        self._hierarchy_tree.clear()
        tags = self._tag_manager.get_all_tags()
        root_tags = [t for t in tags if t.parent_id is None]

        def add_children(parent_item, parent_id):
            children = [t for t in tags if t.parent_id == parent_id]
            for child in children:
                count = self._tag_manager.get_tag_books_count(child.name)
                child_item = QTreeWidgetItem([child.name, str(count), child.hierarchy_path])
                child_item.setData(0, Qt.ItemDataRole.UserRole, child.id)
                child_item.setForeground(0, QColor(child.color))
                parent_item.addChild(child_item)
                add_children(child_item, child.id)

        for root in root_tags:
            count = self._tag_manager.get_tag_books_count(root.name)
            root_item = QTreeWidgetItem([root.name, str(count), root.hierarchy_path])
            root_item.setData(0, Qt.ItemDataRole.UserRole, root.id)
            root_item.setForeground(0, QColor(root.color))
            self._hierarchy_tree.addTopLevelItem(root_item)
            add_children(root_item, root.id)

    def _refresh_stats(self):
        self._statistics = TagStatistics(self._tag_manager._tags, self._tag_manager._book_tags)
        top_tags = self._statistics.get_top_tags(50)
        self._top_table.setRowCount(len(top_tags))
        for i, (name, count) in enumerate(top_tags):
            self._top_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self._top_table.setItem(i, 1, QTableWidgetItem(name))
            self._top_table.setItem(i, 2, QTableWidgetItem(str(count)))

    def _filter_tags(self, text: str):
        self._refresh_tag_list()

    def _on_tag_selected(self):
        items = self._tag_list.selectedItems()
        if not items:
            self._detail_name.clear()
            self._detail_color.clear()
            self._detail_desc.clear()
            self._detail_aliases.clear()
            self._detail_parent.setCurrentIndex(0)
            self._usage_label.setText("未选择标签")
            self._books_label.setText("")
            return

        tag_id = items[0].data(Qt.ItemDataRole.UserRole)
        tag = self._tag_manager.get_tag(tag_id)
        if tag:
            self._detail_name.setText(tag.name)
            self._detail_color.setText(tag.color)
            self._detail_desc.setText(tag.description)
            self._detail_aliases.setText(", ".join(tag.aliases))
            index = self._detail_parent.findData(tag.parent_id)
            if index >= 0:
                self._detail_parent.setCurrentIndex(index)

            count = self._tag_manager.get_tag_books_count(tag.name)
            self._usage_label.setText(f"使用次数: {count}")
            books = self._tag_manager.get_books_by_tags([tag.name])
            self._books_label.setText(f"关联书籍: {len(books)} 本")

    def _tag_list_context_menu(self, pos):
        item = self._tag_list.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        edit_action = QAction("编辑", self)
        edit_action.triggered.connect(lambda: self._on_tag_selected())
        menu.addAction(edit_action)
        delete_action = QAction("删除", self)
        delete_action.triggered.connect(self._delete_selected_tags)
        menu.addAction(delete_action)
        menu.exec(self._tag_list.mapToGlobal(pos))

    def _hierarchy_context_menu(self, pos):
        item = self._hierarchy_tree.itemAt(pos)
        if not item:
            return
        menu = QMenu(self)
        add_child_action = QAction("添加子标签", self)
        add_child_action.triggered.connect(lambda: self._add_child_tag(item))
        menu.addAction(add_child_action)
        delete_action = QAction("删除标签", self)
        delete_action.triggered.connect(lambda: self._delete_hierarchy_tag(item))
        menu.addAction(delete_action)
        menu.exec(self._hierarchy_tree.mapToGlobal(pos))

    def _add_new_tag(self):
        from PyQt6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "新增标签", "请输入标签名称:")
        if ok and name.strip():
            tag = self._tag_manager.create_tag(name.strip())
            self._refresh_all()
            self.tags_modified.emit()

    def _add_child_tag(self, parent_item):
        from PyQt6.QtWidgets import QInputDialog
        parent_id = parent_item.data(0, Qt.ItemDataRole.UserRole)
        parent_tag = self._tag_manager.get_tag(parent_id)
        name, ok = QInputDialog.getText(self, "添加子标签", f"在 \"{parent_tag.name}\" 下添加子标签:")
        if ok and name.strip():
            tag = self._tag_manager.create_tag(name.strip(), parent_id=parent_id)
            self._refresh_all()
            self.tags_modified.emit()

    def _delete_selected_tags(self):
        items = self._tag_list.selectedItems()
        if not items:
            return
        if len(items) == 1:
            tag_id = items[0].data(Qt.ItemDataRole.UserRole)
            tag = self._tag_manager.get_tag(tag_id)
            reply = QMessageBox.question(
                self, "确认删除",
                f"确定要删除标签 \"{tag.name}\" 吗？\n这将移除所有书籍上的该标签。",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._tag_manager.delete_tag(tag_id)
                self._refresh_all()
                self.tags_modified.emit()
        else:
            reply = QMessageBox.question(
                self, "确认删除",
                f"确定要删除选中的 {len(items)} 个标签吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                for item in items:
                    tag_id = item.data(Qt.ItemDataRole.UserRole)
                    self._tag_manager.delete_tag(tag_id)
                self._refresh_all()
                self.tags_modified.emit()

    def _delete_hierarchy_tag(self, item):
        tag_id = item.data(0, Qt.ItemDataRole.UserRole)
        tag = self._tag_manager.get_tag(tag_id)
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除标签 \"{tag.name}\" 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._tag_manager.delete_tag(tag_id)
            self._refresh_all()
            self.tags_modified.emit()

    def _save_tag_details(self):
        items = self._tag_list.selectedItems()
        if not items:
            return
        tag_id = items[0].data(Qt.ItemDataRole.UserRole)
        name = self._detail_name.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "标签名称不能为空")
            return
        aliases = [a.strip() for a in self._detail_aliases.text().split(",") if a.strip()]
        parent_id = self._detail_parent.currentData()
        self._tag_manager.update_tag(
            tag_id,
            name=name,
            color=self._detail_color.text().strip() or "#4a9eff",
            description=self._detail_desc.text().strip(),
            aliases=aliases,
            parent_id=parent_id,
        )
        self._refresh_all()
        self.tags_modified.emit()
        QMessageBox.information(self, "成功", "标签信息已更新")

    def _add_hierarchy_path(self):
        from PyQt6.QtWidgets import QInputDialog
        path, ok = QInputDialog.getText(
            self, "添加层级路径",
            "请输入层级路径，用 / 分隔:\n例如: 文学/小说/悬疑"
        )
        if ok and path.strip():
            tag = self._tag_manager.parse_hierarchy_path(path.strip(), create_missing=True)
            if tag:
                self._refresh_all()
                self.tags_modified.emit()
                QMessageBox.information(self, "成功", f"已创建层级路径: {path}")

    def _scan_similar_tags(self):
        threshold = self._merge_threshold.value()
        tag_names = [t.name for t in self._tag_manager.get_all_tags()]
        book_counts = {t.name: self._tag_manager.get_tag_books_count(t.name) for t in self._tag_manager.get_all_tags()}
        suggestions = self._similarity.suggest_merges(tag_names, book_counts, threshold)
        self._merge_table.setRowCount(0)
        if not suggestions:
            QMessageBox.information(self, "扫描完成", "未发现相似标签")
            return
        self._merge_table.setRowCount(len(suggestions))
        for i, suggestion in enumerate(suggestions):
            self._merge_table.setItem(i, 0, QTableWidgetItem(suggestion["target"]))
            self._merge_table.setItem(i, 1, QTableWidgetItem(", ".join(suggestion["sources"])))
            sim_item = QTableWidgetItem(f"{suggestion['average_similarity']:.2%}")
            sim_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self._merge_table.setItem(i, 2, sim_item)
            conf_item = QTableWidgetItem(suggestion["confidence"])
            conf_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if suggestion["confidence"] == "high":
                conf_item.setForeground(QColor("#27ae60"))
            elif suggestion["confidence"] == "medium":
                conf_item.setForeground(QColor("#f39c12"))
            else:
                conf_item.setForeground(QColor("#e74c3c"))
            self._merge_table.setItem(i, 3, conf_item)
            btn_widget = QWidget()
            btn_layout = QHBoxLayout(btn_widget)
            btn_layout.setContentsMargins(2, 2, 2, 2)
            merge_btn = QPushButton("合并")
            merge_btn.setFixedWidth(60)
            merge_btn.clicked.connect(lambda _, s=suggestion: self._merge_suggestion(s))
            btn_layout.addWidget(merge_btn)
            skip_btn = QPushButton("忽略")
            skip_btn.setFixedWidth(60)
            skip_btn.clicked.connect(lambda _, row=i: self._merge_table.removeRow(row))
            btn_layout.addWidget(skip_btn)
            btn_layout.addStretch()
            self._merge_table.setCellWidget(i, 4, btn_widget)

    def _merge_suggestion(self, suggestion: Dict):
        target_tag = self._tag_manager.get_tag_by_name(suggestion["target"])
        if not target_tag:
            return
        for source_name in suggestion["sources"]:
            source_tag = self._tag_manager.get_tag_by_name(source_name)
            if source_tag:
                self._tag_manager.merge_tags(source_tag.id, target_tag.id)
        self._refresh_all()
        self._scan_similar_tags()
        self.tags_modified.emit()
        QMessageBox.information(self, "合并完成", f"已将 {len(suggestion['sources'])} 个标签合并到 \"{suggestion['target']}\"")

    def _auto_merge_tags(self):
        reply = QMessageBox.question(
            self, "智能合并",
            "这将自动合并所有高置信度的相似标签。是否继续？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        threshold = self._merge_threshold.value()
        tag_names = [t.name for t in self._tag_manager.get_all_tags()]
        book_counts = {t.name: self._tag_manager.get_tag_books_count(t.name) for t in self._tag_manager.get_all_tags()}
        suggestions = self._similarity.suggest_merges(tag_names, book_counts, threshold)
        merged_count = 0
        for suggestion in suggestions:
            if suggestion["confidence"] == "high":
                target_tag = self._tag_manager.get_tag_by_name(suggestion["target"])
                if target_tag:
                    for source_name in suggestion["sources"]:
                        source_tag = self._tag_manager.get_tag_by_name(source_name)
                        if source_tag:
                            self._tag_manager.merge_tags(source_tag.id, target_tag.id)
                            merged_count += 1
        if merged_count > 0:
            self._refresh_all()
            self.tags_modified.emit()
            QMessageBox.information(self, "完成", f"已自动合并 {merged_count} 个标签")
        else:
            QMessageBox.information(self, "完成", "没有可自动合并的标签")

    def _generate_tag_cloud(self):
        min_count = self._min_count.value()
        max_tags = self._max_tags.value()
        cloud_type = self._cloud_type.currentText()
        tag_counts = {}
        for tag in self._tag_manager.get_all_tags():
            count = self._tag_manager.get_tag_books_count(tag.name)
            if count >= min_count:
                tag_counts[tag.name] = count
        if not tag_counts:
            QMessageBox.information(self, "提示", "没有足够的标签数据生成标签云")
            return
        if max_tags < len(tag_counts):
            tag_counts = dict(sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:max_tags])

        if cloud_type == "图片 (wordcloud)":
            output_path = self._cloud_generator.generate(tag_counts, width=1000, height=700)
            if output_path:
                pixmap = QPixmap(output_path)
                self._cloud_label.setPixmap(pixmap)
                self._cloud_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            else:
                self._cloud_label.setText("wordcloud 库不可用，请先安装: pip install wordcloud")
                self._cloud_label.setStyleSheet("color: #e74c3c;")
        elif cloud_type == "SVG":
            svg = self._cloud_generator.generate_svg(tag_counts, width=1000, height=700)
            from PyQt6.QtSvgWidgets import QSvgWidget
            svg_widget = QSvgWidget()
            svg_widget.load(svg.encode("utf-8"))
            self._cloud_scroll.setWidget(svg_widget)
        elif cloud_type == "HTML":
            html = self._cloud_generator.generate_html(tag_counts)
            from PyQt6.QtWidgets import QTextBrowser
            browser = QTextBrowser()
            browser.setHtml(html)
            self._cloud_scroll.setWidget(browser)

    def _save_tag_cloud(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存标签云", "",
            "PNG 图片 (*.png);;SVG 文件 (*.svg);;HTML 文件 (*.html)"
        )
        if not file_path:
            return
        min_count = self._min_count.value()
        max_tags = self._max_tags.value()
        tag_counts = {}
        for tag in self._tag_manager.get_all_tags():
            count = self._tag_manager.get_tag_books_count(tag.name)
            if count >= min_count:
                tag_counts[tag.name] = count
        if max_tags < len(tag_counts):
            tag_counts = dict(sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:max_tags])
        if file_path.endswith(".png"):
            output = self._cloud_generator.generate(tag_counts, output_path=file_path, width=1200, height=800)
            if output:
                QMessageBox.information(self, "保存成功", f"标签云已保存到: {file_path}")
        elif file_path.endswith(".svg"):
            svg = self._cloud_generator.generate_svg(tag_counts, width=1200, height=800)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(svg)
            QMessageBox.information(self, "保存成功", f"标签云已保存到: {file_path}")
        elif file_path.endswith(".html"):
            html = self._cloud_generator.generate_html(tag_counts)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>标签云</title></head><body>{html}</body></html>")
            QMessageBox.information(self, "保存成功", f"标签云已保存到: {file_path}")

    def _export_csv(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "导出 CSV", "tag_statistics.csv", "CSV 文件 (*.csv)")
        if file_path:
            if self._statistics.export_to_csv(file_path):
                QMessageBox.information(self, "导出成功", f"统计数据已保存到: {file_path}")
            else:
                QMessageBox.warning(self, "导出失败", "导出 CSV 时出错")

    def _export_json(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "导出 JSON", "tag_statistics.json", "JSON 文件 (*.json)")
        if file_path:
            if self._statistics.export_to_json(file_path):
                QMessageBox.information(self, "导出成功", f"统计数据已保存到: {file_path}")
            else:
                QMessageBox.warning(self, "导出失败", "导出 JSON 时出错")

    def _show_report(self):
        report = self._statistics.generate_report()
        from PyQt6.QtWidgets import QTextEdit
        dialog = QDialog(self)
        dialog.setWindowTitle("标签统计报表")
        dialog.resize(600, 500)
        layout = QVBoxLayout(dialog)
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setPlainText(report)
        text_edit.setFontFamily("Consolas, Monospace")
        layout.addWidget(text_edit)
        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btn_box.rejected.connect(dialog.accept)
        layout.addWidget(btn_box)
        dialog.exec()
