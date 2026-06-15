import csv
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from collections import Counter, defaultdict
from datetime import datetime

from .models import Tag, BookTag


class TagStatistics:
    def __init__(self, tags: Dict[int, Tag], book_tags: List[BookTag]):
        self._tags = tags
        self._book_tags = book_tags

    def get_top_tags(self, limit: int = 50) -> List[Tuple[str, int]]:
        tag_counts = Counter()
        for bt in self._book_tags:
            if bt.tag_name:
                tag_counts[bt.tag_name] += 1
        return tag_counts.most_common(limit)

    def get_tag_distribution(self) -> Dict[str, Dict]:
        distribution = {}
        for tag_id, tag in self._tags.items():
            count = sum(1 for bt in self._book_tags if bt.tag_id == tag_id)
            inherited_count = sum(1 for bt in self._book_tags if bt.tag_id == tag_id and bt.is_inherited)
            distribution[tag.name] = {
                "total": count,
                "inherited": inherited_count,
                "direct": count - inherited_count,
                "color": tag.color,
                "source": tag.source,
                "parent_id": tag.parent_id,
            }
        return distribution

    def get_books_without_tags(self, all_book_paths: List[str]) -> List[str]:
        tagged_books = {bt.book_path for bt in self._book_tags}
        return [p for p in all_book_paths if p not in tagged_books]

    def get_books_tag_count_distribution(self) -> Dict[int, int]:
        book_tag_counts = defaultdict(int)
        for bt in self._book_tags:
            if not bt.is_inherited:
                book_tag_counts[bt.book_path] += 1
        distribution = Counter(book_tag_counts.values())
        return dict(sorted(distribution.items()))

    def get_tags_by_source(self) -> Dict[str, int]:
        source_counts = Counter()
        for tag in self._tags.values():
            source_counts[tag.source] += 1
        return dict(source_counts)

    def get_hierarchy_stats(self) -> Dict:
        root_tags = [t for t in self._tags.values() if t.parent_id is None]
        child_tags = [t for t in self._tags.values() if t.parent_id is not None]
        depth_distribution = Counter()
        for tag in child_tags:
            depth = self._get_tag_depth(tag.id)
            depth_distribution[depth] += 1
        return {
            "total_tags": len(self._tags),
            "root_tags": len(root_tags),
            "child_tags": len(child_tags),
            "max_depth": max(depth_distribution.keys()) if depth_distribution else 0,
            "depth_distribution": dict(depth_distribution),
        }

    def _get_tag_depth(self, tag_id: int) -> int:
        depth = 0
        current_id = tag_id
        while current_id is not None:
            tag = self._tags.get(current_id)
            if not tag or tag.parent_id is None:
                break
            current_id = tag.parent_id
            depth += 1
        return depth

    def get_similarity_report(self, similarity_calculator, threshold: float = 0.8) -> List[Dict]:
        tag_names = [t.name for t in self._tags.values()]
        return similarity_calculator.suggest_merges(
            tag_names,
            book_tag_counts={t.name: sum(1 for bt in self._book_tags if bt.tag_id == t.id) for t in self._tags.values()},
            threshold=threshold,
        )

    def get_tag_cooccurrence(self, tag_name: str, limit: int = 10) -> List[Tuple[str, int]]:
        target_tag = next((t for t in self._tags.values() if t.name == tag_name), None)
        if not target_tag:
            return []
        books_with_tag = {bt.book_path for bt in self._book_tags if bt.tag_id == target_tag.id}
        cooccurrence = Counter()
        for bt in self._book_tags:
            if bt.book_path in books_with_tag and bt.tag_id != target_tag.id:
                cooccurrence[bt.tag_name] += 1
        return cooccurrence.most_common(limit)

    def export_to_csv(self, output_path: str) -> bool:
        try:
            with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["标签名称", "使用次数", "直接添加", "继承", "来源", "颜色", "父标签"])
                distribution = self.get_tag_distribution()
                for tag_name, stats in sorted(distribution.items(), key=lambda x: x[1]["total"], reverse=True):
                    parent_name = ""
                    if stats["parent_id"]:
                        parent = self._tags.get(stats["parent_id"])
                        if parent:
                            parent_name = parent.name
                    writer.writerow([
                        tag_name,
                        stats["total"],
                        stats["direct"],
                        stats["inherited"],
                        stats["source"],
                        stats["color"],
                        parent_name,
                    ])
            return True
        except Exception:
            return False

    def export_to_json(self, output_path: str) -> bool:
        try:
            data = {
                "export_date": datetime.now().isoformat(),
                "total_tags": len(self._tags),
                "total_book_tags": len(self._book_tags),
                "top_tags": self.get_top_tags(50),
                "distribution": self.get_tag_distribution(),
                "hierarchy_stats": self.get_hierarchy_stats(),
                "source_distribution": self.get_tags_by_source(),
            }
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception:
            return False

    def generate_report(self) -> str:
        distribution = self.get_tag_distribution()
        top_tags = self.get_top_tags(10)
        hierarchy_stats = self.get_hierarchy_stats()
        source_stats = self.get_tags_by_source()
        tag_count_dist = self.get_books_tag_count_distribution()

        lines = ["=" * 50, "📊 标签统计报表", "=" * 50, ""]
        lines.append(f"📌 总标签数: {len(self._tags)}")
        lines.append(f"📚 总标签使用次数: {len(self._book_tags)}")
        lines.append(f"📁 来源分布: {source_stats}")
        lines.append("")
        lines.append("🌳 层级结构统计:")
        lines.append(f"   根标签: {hierarchy_stats['root_tags']}")
        lines.append(f"   子标签: {hierarchy_stats['child_tags']}")
        lines.append(f"   最大深度: {hierarchy_stats['max_depth']}")
        lines.append("")
        lines.append("🏆 热门标签 TOP10:")
        for i, (name, count) in enumerate(top_tags, 1):
            lines.append(f"   {i:2d}. {name}: {count} 本")
        lines.append("")
        lines.append("📖 每本书标签数量分布:")
        for tag_count, book_count in sorted(tag_count_dist.items()):
            lines.append(f"   {tag_count} 个标签: {book_count} 本书")
        lines.append("")
        lines.append("=" * 50)
        return "\n".join(lines)
