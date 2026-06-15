import re
import math
from typing import List, Dict, Tuple, Optional, Set
from collections import defaultdict, Counter


class TagSimilarity:
    def __init__(self):
        self._char_ngram_size = 2
        self._stop_words = self._load_stop_words()

    def _load_stop_words(self) -> Set[str]:
        return {
            "小说", "图书", "书籍", "book", "books", "the", "a", "an",
            "的", "和", "与", "及", "以及", "is", "are", "was", "were",
        }

    def _char_ngrams(self, text: str, n: int = 2) -> List[str]:
        text = text.lower()
        text = re.sub(r"[^\w\u4e00-\u9fff]", "", text)
        if len(text) < n:
            return [text] if text else []
        return [text[i:i+n] for i in range(len(text) - n + 1)]

    def _word_tokens(self, text: str) -> List[str]:
        text = text.lower()
        words = re.findall(r"[\w\u4e00-\u9fff]+", text)
        return [w for w in words if w not in self._stop_words and len(w) > 0]

    def cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        intersection = set(vec1.keys()) & set(vec2.keys())
        if not intersection:
            return 0.0
        dot_product = sum(vec1[x] * vec2[x] for x in intersection)
        norm1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
        norm2 = math.sqrt(sum(v ** 2 for v in vec2.values()))
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return dot_product / (norm1 * norm2)

    def _get_vector(self, text: str, use_ngrams: bool = True) -> Dict[str, float]:
        if use_ngrams:
            features = self._char_ngrams(text, self._char_ngram_size)
        else:
            features = self._word_tokens(text)
        counts = Counter(features)
        total = sum(counts.values())
        if total == 0:
            return {}
        return {k: v / total for k, v in counts.items()}

    def calculate_similarity(self, tag1: str, tag2: str) -> float:
        if not tag1 or not tag2:
            return 0.0
        if tag1.lower() == tag2.lower():
            return 1.0
        t1 = tag1.lower().strip()
        t2 = tag2.lower().strip()
        if t1 in t2 or t2 in t1:
            return 0.85
        ngram_vec1 = self._get_vector(tag1, use_ngrams=True)
        ngram_vec2 = self._get_vector(tag2, use_ngrams=True)
        ngram_sim = self.cosine_similarity(ngram_vec1, ngram_vec2)
        word_vec1 = self._get_vector(tag1, use_ngrams=False)
        word_vec2 = self._get_vector(tag2, use_ngrams=False)
        word_sim = self.cosine_similarity(word_vec1, word_vec2)
        combined = (ngram_sim * 0.6) + (word_sim * 0.4)
        if self._is_translation_pair(tag1, tag2):
            combined = max(combined, 0.9)
        return min(combined, 1.0)

    def _is_translation_pair(self, tag1: str, tag2: str) -> bool:
        translations = {
            "科幻": ["science fiction", "scifi", "sci-fi", "sci fi"],
            "小说": ["novel", "fiction", "story"],
            "悬疑": ["mystery", "thriller", "suspense"],
            "编程": ["programming", "coding", "program"],
            "历史": ["history", "historical"],
            "哲学": ["philosophy", "philosophical"],
            "文学": ["literature", "literary"],
            "传记": ["biography", "autobiography"],
            "经济": ["economy", "economics", "economic"],
            "政治": ["politics", "political"],
            "心理": ["psychology", "psychological"],
            "艺术": ["art", "arts", "artistic"],
            "科学": ["science", "scientific"],
            "技术": ["technology", "technical", "tech"],
            "数学": ["mathematics", "math", "maths"],
            "物理": ["physics", "physical"],
            "化学": ["chemistry", "chemical"],
            "生物": ["biology", "biological"],
            "计算机": ["computer", "computing"],
            "互联网": ["internet", "web", "online"],
        }
        t1 = tag1.lower().strip()
        t2 = tag2.lower().strip()
        for cn, en_list in translations.items():
            if t1 == cn and t2 in en_list:
                return True
            if t2 == cn and t1 in en_list:
                return True
        return False

    def find_similar_tags(self, target_tag: str, all_tags: List[str], threshold: float = 0.7, limit: int = 10) -> List[Tuple[str, float]]:
        results = []
        for tag in all_tags:
            if tag == target_tag:
                continue
            sim = self.calculate_similarity(target_tag, tag)
            if sim >= threshold:
                results.append((tag, sim))
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]

    def find_duplicate_groups(self, tags: List[str], threshold: float = 0.75) -> List[List[Tuple[str, float]]]:
        groups = []
        visited = set()
        tag_list = list(tags)
        for i, tag in enumerate(tag_list):
            if tag in visited:
                continue
            group = [(tag, 1.0)]
            visited.add(tag)
            for j in range(i + 1, len(tag_list)):
                other = tag_list[j]
                if other in visited:
                    continue
                sim = self.calculate_similarity(tag, other)
                if sim >= threshold:
                    group.append((other, sim))
                    visited.add(other)
            if len(group) > 1:
                groups.append(group)
        return groups

    def suggest_merges(self, tags: List[str], book_tag_counts: Optional[Dict[str, int]] = None, threshold: float = 0.75) -> List[Dict]:
        duplicate_groups = self.find_duplicate_groups(tags, threshold)
        suggestions = []
        for group in duplicate_groups:
            if book_tag_counts:
                target = max(group, key=lambda x: book_tag_counts.get(x[0], 0))[0]
            else:
                target = max(group, key=lambda x: len(x[0]))[0]
            sources = [t for t, _ in group if t != target]
            avg_sim = sum(s for _, s in group) / len(group)
            suggestions.append({
                "target": target,
                "sources": sources,
                "all_tags": [t for t, _ in group],
                "average_similarity": avg_sim,
                "confidence": "high" if avg_sim > 0.9 else "medium" if avg_sim > 0.8 else "low",
            })
        return suggestions
