from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class Tag:
    id: Optional[int] = None
    name: str = ""
    normalized_name: str = ""
    description: str = ""
    color: str = "#4a9eff"
    parent_id: Optional[int] = None
    source: str = "manual"
    usage_count: int = 0
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    aliases: List[str] = field(default_factory=list)
    attributes: Dict[str, Any] = field(default_factory=dict)

    @property
    def hierarchy_path(self) -> str:
        return self.attributes.get("hierarchy_path", self.name)

    @hierarchy_path.setter
    def hierarchy_path(self, value: str):
        self.attributes["hierarchy_path"] = value

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "normalized_name": self.normalized_name,
            "description": self.description,
            "color": self.color,
            "parent_id": self.parent_id,
            "source": self.source,
            "usage_count": self.usage_count,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "aliases": self.aliases,
            "attributes": self.attributes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Tag":
        return cls(
            id=d.get("id"),
            name=d.get("name", ""),
            normalized_name=d.get("normalized_name", ""),
            description=d.get("description", ""),
            color=d.get("color", "#4a9eff"),
            parent_id=d.get("parent_id"),
            source=d.get("source", "manual"),
            usage_count=d.get("usage_count", 0),
            created_at=d.get("created_at", datetime.now().isoformat()),
            updated_at=d.get("updated_at", datetime.now().isoformat()),
            aliases=d.get("aliases", []),
            attributes=d.get("attributes", {}),
        )


@dataclass
class BookTag:
    id: Optional[int] = None
    book_path: str = ""
    tag_id: int = 0
    tag_name: str = ""
    is_inherited: bool = False
    order: int = 0
    added_at: str = field(default_factory=lambda: datetime.now().isoformat())
    added_by: str = "user"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "book_path": self.book_path,
            "tag_id": self.tag_id,
            "tag_name": self.tag_name,
            "is_inherited": self.is_inherited,
            "order": self.order,
            "added_at": self.added_at,
            "added_by": self.added_by,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "BookTag":
        return cls(
            id=d.get("id"),
            book_path=d.get("book_path", ""),
            tag_id=d.get("tag_id", 0),
            tag_name=d.get("tag_name", ""),
            is_inherited=d.get("is_inherited", False),
            order=d.get("order", 0),
            added_at=d.get("added_at", datetime.now().isoformat()),
            added_by=d.get("added_by", "user"),
        )


@dataclass
class TagHierarchy:
    id: Optional[int] = None
    parent_id: Optional[int] = None
    child_id: int = 0
    path: str = ""
    depth: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "parent_id": self.parent_id,
            "child_id": self.child_id,
            "path": self.path,
            "depth": self.depth,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TagHierarchy":
        return cls(
            id=d.get("id"),
            parent_id=d.get("parent_id"),
            child_id=d.get("child_id", 0),
            path=d.get("path", ""),
            depth=d.get("depth", 0),
        )
