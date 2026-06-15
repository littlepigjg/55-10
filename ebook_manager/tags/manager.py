import re
import json
import unicodedata
from pathlib import Path
from typing import List, Dict, Optional, Set, Tuple, Any
from collections import defaultdict
from datetime import datetime

from .models import Tag, BookTag, TagHierarchy


class TagManager:
    def __init__(self, data_dir: Optional[str] = None):
        self._tags: Dict[int, Tag] = {}
        self._book_tags: List[BookTag] = []
        self._hierarchies: List[TagHierarchy] = []
        self._history: List[str] = []
        self._next_tag_id: int = 1
        self._next_book_tag_id: int = 1
        self._next_hierarchy_id: int = 1
        self._data_dir = Path(data_dir) if data_dir else Path.home() / ".ebook_manager"
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._tags_file = self._data_dir / "tags.json"
        self._book_tags_file = self._data_dir / "book_tags.json"
        self._hierarchies_file = self._data_dir / "tag_hierarchies.json"
        self._history_file = self._data_dir / "tag_history.json"
        self._load()

    @staticmethod
    def normalize_name(name: str) -> str:
        if not name:
            return ""
        name = name.strip().lower()
        name = unicodedata.normalize("NFKD", name)
        name = re.sub(r"[^\w\s\u4e00-\u9fff]", "", name)
        name = re.sub(r"\s+", " ", name)
        return name.strip()

    def _load(self):
        try:
            if self._tags_file.exists():
                with open(self._tags_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        tag = Tag.from_dict(item)
                        if tag.id:
                            self._tags[tag.id] = tag
                            if tag.id >= self._next_tag_id:
                                self._next_tag_id = tag.id + 1
            if self._book_tags_file.exists():
                with open(self._book_tags_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        bt = BookTag.from_dict(item)
                        self._book_tags.append(bt)
                        if bt.id and bt.id >= self._next_book_tag_id:
                            self._next_book_tag_id = bt.id + 1
            if self._hierarchies_file.exists():
                with open(self._hierarchies_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        th = TagHierarchy.from_dict(item)
                        self._hierarchies.append(th)
                        if th.id and th.id >= self._next_hierarchy_id:
                            self._next_hierarchy_id = th.id + 1
            if self._history_file.exists():
                with open(self._history_file, "r", encoding="utf-8") as f:
                    self._history = json.load(f)
        except Exception:
            pass

    def _save(self):
        try:
            with open(self._tags_file, "w", encoding="utf-8") as f:
                json.dump([t.to_dict() for t in self._tags.values()], f, ensure_ascii=False, indent=2)
            with open(self._book_tags_file, "w", encoding="utf-8") as f:
                json.dump([bt.to_dict() for bt in self._book_tags], f, ensure_ascii=False, indent=2)
            with open(self._hierarchies_file, "w", encoding="utf-8") as f:
                json.dump([th.to_dict() for th in self._hierarchies], f, ensure_ascii=False, indent=2)
            with open(self._history_file, "w", encoding="utf-8") as f:
                json.dump(self._history[-100:], f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def create_tag(self, name: str, description: str = "", color: str = "#4a9eff",
                   parent_id: Optional[int] = None, source: str = "manual",
                   aliases: Optional[List[str]] = None) -> Tag:
        normalized = self.normalize_name(name)
        for tag in self._tags.values():
            if tag.normalized_name == normalized:
                return tag
            if aliases and normalized in [self.normalize_name(a) for a in tag.aliases]:
                return tag
        tag = Tag(
            id=self._next_tag_id,
            name=name.strip(),
            normalized_name=normalized,
            description=description,
            color=color,
            parent_id=parent_id,
            source=source,
            aliases=aliases or [],
        )
        self._tags[tag.id] = tag
        self._next_tag_id += 1
        if parent_id is not None:
            self._add_hierarchy(parent_id, tag.id)
        self._save()
        return tag

    def _add_hierarchy(self, parent_id: int, child_id: int):
        parent = self._tags.get(parent_id)
        child = self._tags.get(child_id)
        if not parent or not child:
            return
        parent_path = parent.hierarchy_path if parent.parent_id else parent.name
        path = f"{parent_path}/{child.name}"
        depth = 1
        if parent.parent_id:
            for th in self._hierarchies:
                if th.child_id == parent_id:
                    depth = th.depth + 1
                    break
        hierarchy = TagHierarchy(
            id=self._next_hierarchy_id,
            parent_id=parent_id,
            child_id=child_id,
            path=path,
            depth=depth,
        )
        self._hierarchies.append(hierarchy)
        child.hierarchy_path = path
        self._next_hierarchy_id += 1
        attr = child.attributes
        if "hierarchy_path" not in attr:
            attr["hierarchy_path"] = path

    def get_tag(self, tag_id: int) -> Optional[Tag]:
        return self._tags.get(tag_id)

    def get_tag_by_name(self, name: str) -> Optional[Tag]:
        normalized = self.normalize_name(name)
        for tag in self._tags.values():
            if tag.normalized_name == normalized:
                return tag
            if normalized in [self.normalize_name(a) for a in tag.aliases]:
                return tag
        return None

    def get_all_tags(self) -> List[Tag]:
        return sorted(self._tags.values(), key=lambda t: t.name)

    def update_tag(self, tag_id: int, **kwargs) -> Optional[Tag]:
        tag = self._tags.get(tag_id)
        if not tag:
            return None
        for key, value in kwargs.items():
            if hasattr(tag, key):
                setattr(tag, key, value)
        tag.updated_at = datetime.now().isoformat()
        if "name" in kwargs:
            tag.normalized_name = self.normalize_name(kwargs["name"])
        self._save()
        return tag

    def delete_tag(self, tag_id: int) -> bool:
        if tag_id not in self._tags:
            return False
        self._book_tags = [bt for bt in self._book_tags if bt.tag_id != tag_id]
        self._hierarchies = [th for th in self._hierarchies if th.child_id != tag_id and th.parent_id != tag_id]
        for child in self._tags.values():
            if child.parent_id == tag_id:
                child.parent_id = None
        del self._tags[tag_id]
        self._save()
        return True

    def add_book_tag(self, book_path: str, tag_name: str, order: int = 0, added_by: str = "user") -> Optional[BookTag]:
        tag = self.get_tag_by_name(tag_name)
        if not tag:
            tag = self.create_tag(tag_name, source=added_by)
        for bt in self._book_tags:
            if bt.book_path == book_path and bt.tag_id == tag.id:
                return bt
        book_tag = BookTag(
            id=self._next_book_tag_id,
            book_path=book_path,
            tag_id=tag.id,
            tag_name=tag.name,
            order=order,
            added_by=added_by,
        )
        self._book_tags.append(book_tag)
        self._next_book_tag_id += 1
        tag.usage_count += 1
        self._add_to_history(tag_name)
        self._apply_hierarchy_tags(book_path, tag)
        self._save()
        return book_tag

    def _apply_hierarchy_tags(self, book_path: str, tag: Tag):
        current_id = tag.parent_id
        while current_id is not None:
            parent_tag = self._tags.get(current_id)
            if not parent_tag:
                exists = any(bt.book_path == book_path and bt.tag_id == parent_tag.id for bt in self._book_tags)
                if not exists:
                    book_tag = BookTag(
                        id=self._next_book_tag_id,
                        book_path=book_path,
                        tag_id=parent_tag.id,
                        tag_name=parent_tag.name,
                        is_inherited=True,
                        order=0,
                        added_by="system",
                    )
                    self._book_tags.append(book_tag)
                    self._next_book_tag_id += 1
                    parent_tag.usage_count += 1
            current_id = parent_tag.parent_id if parent_tag else None

    def remove_book_tag(self, book_path: str, tag_name: str) -> bool:
        tag = self.get_tag_by_name(tag_name)
        if not tag:
            return False
        original_len = len(self._book_tags)
        self._book_tags = [
            bt for bt in self._book_tags
            if not (bt.book_path == book_path and bt.tag_id == tag.id and not bt.is_inherited)
        ]
        removed = len(self._book_tags) < original_len
        if removed:
            tag.usage_count = sum(1 for bt in self._book_tags if bt.tag_id == tag.id)
            self._save()
        return removed

    def get_book_tags(self, book_path: str) -> List[BookTag]:
        return sorted(
            [bt for bt in self._book_tags if bt.book_path == book_path],
            key=lambda bt: bt.order
        )

    def get_books_by_tags(self, tag_names: List[str], match_all: bool = True) -> Set[str]:
        tag_ids = []
        for name in tag_names:
            tag = self.get_tag_by_name(name)
            if tag:
                tag_ids.append(tag.id)
        if not tag_ids:
            return set()
        book_sets = []
        for tid in tag_ids:
            books = {bt.book_path for bt in self._book_tags if bt.tag_id == tid}
            book_sets.append(books)
        if match_all:
            result = book_sets[0]
            for s in book_sets[1:]:
                result &= s
            return result
        else:
            result = set()
            for s in book_sets:
                result |= s
            return result

    def get_autocomplete_suggestions(self, prefix: str, limit: int = 10) -> List[str]:
        if not prefix:
            return self.get_history_suggestions(limit)
        normalized_prefix = self.normalize_name(prefix)
        suggestions = []
        for tag in self._tags.values():
            if tag.normalized_name.startswith(normalized_prefix):
                suggestions.append(tag.name)
            elif any(self.normalize_name(a).startswith(normalized_prefix) for a in tag.aliases):
                suggestions.append(tag.name)
        history_matches = [h for h in self._history if self.normalize_name(h).startswith(normalized_prefix)]
        suggestions.extend(history_matches)
        seen = set()
        unique = []
        for s in suggestions:
            if s not in seen:
                seen.add(s)
                unique.append(s)
        return unique[:limit]

    def get_history_suggestions(self, limit: int = 10) -> List[str]:
        seen = set()
        result = []
        for h in reversed(self._history):
            if h not in seen:
                seen.add(h)
                result.append(h)
        return result[:limit]

    def _add_to_history(self, tag_name: str):
        if tag_name in self._history:
            self._history.remove(tag_name)
        self._history.append(tag_name)
        if len(self._history) > 100:
            self._history = self._history[-100:]

    def get_tag_books_count(self, tag_name: str) -> int:
        tag = self.get_tag_by_name(tag_name)
        if not tag:
            return 0
        return sum(1 for bt in self._book_tags if bt.tag_id == tag.id)

    def get_all_book_paths(self) -> Set[str]:
        return {bt.book_path for bt in self._book_tags}

    def get_child_tags(self, parent_id: int) -> List[Tag]:
        return [t for t in self._tags.values() if t.parent_id == parent_id]

    def get_parent_tags(self, child_id: int) -> List[Tag]:
        child = self._tags.get(child_id)
        parents = []
        current_id = child.parent_id if child else None
        while current_id is not None:
            parent = self._tags.get(current_id)
            if parent:
                parents.append(parent)
                current_id = parent.parent_id
            else:
                break
        return list(reversed(parents))

    def parse_hierarchy_path(self, path: str, create_missing: bool = True, source: str = "manual") -> Optional[Tag]:
        parts = [p.strip() for p in path.split("/") if p.strip()]
        if not parts:
            return None
        parent_id = None
        last_tag = None
        for part in parts:
            existing = None
            if parent_id is None:
                for t in self._tags.values():
                    if t.parent_id == parent_id and t.normalized_name == self.normalize_name(part):
                        existing = t
                        break
            if not existing and create_missing:
                existing = self.create_tag(part, parent_id=parent_id, source=source)
            if not existing:
                return None
            parent_id = existing.id
            last_tag = existing
        return last_tag

    def merge_tags(self, source_tag_id: int, target_tag_id: int) -> bool:
        source = self._tags.get(source_tag_id)
        target = self._tags.get(target_tag_id)
        if not source or not target or source_tag_id == target_tag_id:
            return False
        for bt in self._book_tags:
            if bt.tag_id == source_tag_id:
                bt.tag_id = target_tag_id
                bt.tag_name = target.name
        for child in self._tags.values():
            if child.parent_id == source_tag_id:
                child.parent_id = target_tag_id
        if source.normalized_name not in [self.normalize_name(a) for a in target.aliases]:
            target.aliases.append(source.name)
        target.aliases.extend(source.aliases)
        target.aliases = list(dict.fromkeys(target.aliases))
        target.usage_count = sum(1 for bt in self._book_tags if bt.tag_id == target_tag_id)
        self._tags.pop(source_tag_id, None)
        self._save()
        return True

    def bulk_add_tags(self, book_path: str, tag_names: List[str], added_by: str = "user") -> List[BookTag]:
        results = []
        for i, name in enumerate(tag_names):
            bt = self.add_book_tag(book_path, name, order=i, added_by=added_by)
            if bt:
                results.append(bt)
        return results

    def reorder_book_tags(self, book_path: str, tag_names: List[str]) -> bool:
        book_tags = self.get_book_tags(book_path)
        if not book_tags:
            return False
        tag_order = {name: i for i, name in enumerate(tag_names)}
        for bt in book_tags:
            if bt.tag_name in tag_order:
                bt.order = tag_order[bt.tag_name]
        self._save()
        return True

    def clear(self):
        self._tags.clear()
        self._book_tags.clear()
        self._hierarchies.clear()
        self._history.clear()
        self._next_tag_id = 1
        self._next_book_tag_id = 1
        self._next_hierarchy_id = 1
        self._save()
