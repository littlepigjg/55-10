import re
import os
from pathlib import Path
from typing import List, Dict, Optional, Set, Tuple
from collections import defaultdict


class AutoTagger:
    def __init__(self):
        self._keyword_maps = self._build_keyword_maps()
        self._language_map = self._build_language_map()
        self._format_map = self._build_format_map()

    def _build_keyword_maps(self) -> Dict[str, List[str]]:
        return {
            "编程": [
                "python", "java", "c++", "c#", "javascript", "js", "golang", "go",
                "rust", "ruby", "php", "swift", "kotlin", "typescript", "scala",
                "程序", "代码", "算法", "数据结构", "编程", "开发", "软件",
                "计算机", "电脑", "网络", "操作系统", "数据库", "前端", "后端",
                "架构", "设计模式", "人工智能", "机器学习", "深度学习", "ai",
                "数据分析", "大数据", "云计算", "分布式", "微服务", "docker",
            ],
            "科幻": [
                "科幻", "科学幻想", "scifi", "sci-fi", "science fiction",
                "三体", "基地", "银河帝国", "机器人", "太空", "宇宙",
                "时间旅行", "平行宇宙", "赛博朋克", "cyberpunk",
            ],
            "悬疑": [
                "悬疑", "推理", "侦探", "mystery", "thriller", "suspense",
                "犯罪", "侦探小说", "福尔摩斯", "探案", "谋杀", "破案",
            ],
            "历史": [
                "历史", "通史", "古代史", "近代史", "现代史", "history",
                "historical", "战国", "秦汉", "三国", "唐宋", "明清",
                "罗马", "希腊", "埃及", "拜占庭", "文艺复兴", "工业革命",
            ],
            "哲学": [
                "哲学", "philosophy", "philosophical",
                "存在主义", "唯心主义", "唯物主义", "辩证法",
                "尼采", "康德", "黑格尔", "苏格拉底", "柏拉图", "亚里士多德",
            ],
            "文学": [
                "文学", "literature", "literary",
                "散文", "诗歌", "戏剧", "小说", "novel", "fiction",
                "文集", "选集", "全集", "文选",
            ],
            "经济": [
                "经济", "economics", "economy", "economic",
                "金融", "finance", "投资", "investment", "股票", "股市",
                "货币", "银行", "宏观", "微观", "市场", "资本", "价值",
            ],
            "心理": [
                "心理", "心理学", "psychology", "psychological",
                "精神分析", "弗洛伊德", "荣格", "认知", "行为", "情绪",
                "人格", "社会心理", "发展心理", "教育心理",
            ],
            "艺术": [
                "艺术", "art", "arts", "artistic",
                "绘画", "painting", "雕塑", "sculpture", "音乐", "music",
                "建筑", "architecture", "电影", "film", "movie", "摄影",
                "photography", "设计", "design", "美学", "aesthetics",
            ],
            "传记": [
                "传记", "biography", "autobiography",
                "自传", "生平", "回忆录", "memoir", "名人传",
            ],
            "政治": [
                "政治", "politics", "political",
                "政府", "国家", "制度", "民主", "自由", "法治",
                "意识形态", "马克思", "列宁", "毛泽东", "资本主义", "社会主义",
            ],
            "社会": [
                "社会", "society", "social",
                "社会学", "人类学", "文化", "文明", "民族", "种族",
                "性别", "阶级", "阶层", "流动性",
            ],
            "科学": [
                "科学", "science", "scientific",
                "物理", "physics", "化学", "chemistry", "生物", "biology",
                "数学", "mathematics", "数学", "math", "天文", "宇宙学",
                "地理", "地质学", "进化", "量子", "相对论",
            ],
            "技术": [
                "技术", "technology", "technical", "tech",
                "工程", "engineering", "机械", "电子", "电气", "通信",
                "半导体", "芯片", "集成电路", "纳米", "生物技术",
            ],
            "医学": [
                "医学", "medicine", "medical",
                "健康", "health", "疾病", "disease", "治疗", "treatment",
                "药物", "drug", "中医", "西医", "内科", "外科", "神经",
            ],
            "教育": [
                "教育", "education", "educational",
                "学习", "learning", "教学", "teaching", "课程", "curriculum",
                "学校", "大学", "中学", "小学", "幼儿园", "培训",
            ],
            "儿童": [
                "儿童", "孩子", "kids", "children", "child",
                "童话", "fairy tale", "寓言", "fable", "故事", "story",
                "绘本", "图画书", "少儿", "青少年", "young adult",
            ],
            "管理": [
                "管理", "management", "manage",
                "领导力", "leadership", "团队", "team", "组织", "organization",
                "战略", "strategy", "执行", "execution", "绩效", "performance",
                "项目管理", "project management", "敏捷", "agile", "scrum",
            ],
            "营销": [
                "营销", "marketing",
                "销售", "sales", "品牌", "brand", "广告", "advertising",
                "推广", "promotion", "渠道", "channel", "定价", "pricing",
                "市场调研", "market research", "消费者", "consumer",
            ],
        }

    def _build_language_map(self) -> Dict[str, List[str]]:
        return {
            "中文": ["zh", "chinese", "中文", "汉语", "简体", "繁体", "中"],
            "英文": ["en", "english", "英文", "英语", "美语", "英"],
            "日文": ["ja", "japanese", "日文", "日语", "日"],
            "韩文": ["ko", "korean", "韩文", "韩语", "韩"],
            "法文": ["fr", "french", "法文", "法语", "法"],
            "德文": ["de", "german", "德文", "德语", "德"],
            "西班牙文": ["es", "spanish", "西班牙文", "西班牙语", "西"],
            "俄文": ["ru", "russian", "俄文", "俄语", "俄"],
        }

    def _build_format_map(self) -> Dict[str, List[str]]:
        return {
            "电子书": ["epub", "mobi", "azw", "azw3", "pdf", "txt", "doc", "docx"],
            "PDF": ["pdf"],
            "EPUB": ["epub"],
            "MOBI": ["mobi", "azw", "azw3"],
        }

    def infer_tags_from_filename(self, file_path: str) -> List[str]:
        tags = []
        path = Path(file_path)
        filename = path.stem.lower()
        ext = path.suffix.lstrip(".").lower()
        for tag, keywords in self._keyword_maps.items():
            for kw in keywords:
                if kw.lower() in filename:
                    if tag not in tags:
                        tags.append(tag)
                    break
        for tag, exts in self._format_map.items():
            if ext in exts and tag not in tags:
                tags.append(tag)
        return tags

    def infer_tags_from_metadata(self, title: str = "", author: str = "", description: str = "", language: str = "") -> List[str]:
        tags = []
        text = " ".join(filter(None, [title, author, description])).lower()
        for tag, keywords in self._keyword_maps.items():
            for kw in keywords:
                if kw.lower() in text:
                    if tag not in tags:
                        tags.append(tag)
                    break
        lang = language.lower().strip() if language else ""
        if lang:
            for tag, langs in self._language_map.items():
                if lang in langs and tag not in tags:
                    tags.append(tag)
                    break
        return tags

    def infer_tags(self, file_path: str, metadata: Optional[Dict] = None) -> List[str]:
        tags = []
        tags.extend(self.infer_tags_from_filename(file_path))
        if metadata:
            meta_tags = self.infer_tags_from_metadata(
                title=metadata.get("title", ""),
                author=metadata.get("author", ""),
                description=metadata.get("description", ""),
                language=metadata.get("language", ""),
            )
            tags.extend(meta_tags)
        seen = set()
        unique = []
        for t in tags:
            if t not in seen:
                seen.add(t)
                unique.append(t)
        return unique

    def bulk_infer_tags(self, books: List[Dict]) -> Dict[str, List[str]]:
        results = {}
        for book in books:
            file_path = book.get("file_path", "")
            metadata = {
                "title": book.get("title", ""),
                "author": book.get("author", ""),
                "description": book.get("description", ""),
                "language": book.get("language", ""),
            }
            tags = self.infer_tags(file_path, metadata)
            if file_path:
                results[file_path] = tags
        return results

    def suggest_tag_for_text(self, text: str, limit: int = 5) -> List[Tuple[str, float]]:
        text_lower = text.lower()
        scores: Dict[str, int] = defaultdict(int)
        for tag, keywords in self._keyword_maps.items():
            for kw in keywords:
                if kw.lower() in text_lower:
                    scores[tag] += 1
        results = [(tag, score / len(keywords)) for tag, score in scores.items() if score > 0]
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]

    def add_custom_keyword(self, tag: str, keyword: str):
        if tag not in self._keyword_maps:
            self._keyword_maps[tag] = []
        if keyword not in self._keyword_maps[tag]:
            self._keyword_maps[tag].append(keyword.lower())

    def remove_keyword(self, tag: str, keyword: str) -> bool:
        if tag in self._keyword_maps:
            kw_lower = keyword.lower()
            if kw_lower in self._keyword_maps[tag]:
                self._keyword_maps[tag].remove(kw_lower)
                return True
        return False

    def get_all_keywords(self) -> Dict[str, List[str]]:
        return dict(self._keyword_maps)

    def get_tags_for_category(self, category: str) -> List[str]:
        return list(self._keyword_maps.get(category, []))
