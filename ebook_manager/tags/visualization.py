import os
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from collections import Counter

try:
    from wordcloud import WordCloud
    WORDCLOUD_AVAILABLE = True
except ImportError:
    WORDCLOUD_AVAILABLE = False


class TagCloudGenerator:
    def __init__(self, font_path: Optional[str] = None):
        self._font_path = font_path or self._find_chinese_font()
        self._default_colors = [
            "#4a9eff", "#ff6b6b", "#4ecdc4", "#45b7d1", "#96ceb4",
            "#ffeaa7", "#dfe6e9", "#fd79a8", "#a29bfe", "#00b894",
            "#e17055", "#0984e3", "#6c5ce7", "#00cec9", "#fab1a0",
        ]

    def _find_chinese_font(self) -> Optional[str]:
        possible_fonts = [
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/msyh.ttf",
            "C:/Windows/Fonts/simhei.ttf",
            "C:/Windows/Fonts/simsun.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        ]
        for font_path in possible_fonts:
            if os.path.exists(font_path):
                return font_path
        return None

    def _color_func(self, word, font_size, position, orientation, random_state, **kwargs):
        import random
        if random_state is not None:
            return self._default_colors[random_state.randint(0, len(self._default_colors))]
        return random.choice(self._default_colors)

    def generate(self, tag_counts: Dict[str, int], output_path: Optional[str] = None,
                 width: int = 800, height: int = 600,
                 max_font_size: int = 120, min_font_size: int = 12,
                 background_color: str = "white") -> Optional[str]:
        if not WORDCLOUD_AVAILABLE:
            return None
        if not tag_counts:
            return None
        wordcloud_params = {
            "width": width,
            "height": height,
            "background_color": background_color,
            "max_font_size": max_font_size,
            "min_font_size": min_font_size,
            "max_words": 200,
            "color_func": self._color_func,
            "prefer_horizontal": 0.9,
            "collocations": False,
            "relative_scaling": 0.5,
        }
        if self._font_path:
            wordcloud_params["font_path"] = self._font_path
        try:
            wc = WordCloud(**wordcloud_params)
            wc.generate_from_frequencies(tag_counts)
            if output_path is None:
                temp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                output_path = temp_file.name
                temp_file.close()
            wc.to_file(output_path)
            return output_path
        except Exception:
            return None

    def generate_from_tags(self, tags: List[str], output_path: Optional[str] = None, **kwargs) -> Optional[str]:
        tag_counts = dict(Counter(tags))
        return self.generate(tag_counts, output_path, **kwargs)

    def generate_html(self, tag_counts: Dict[str, int], min_size: int = 12, max_size: int = 48) -> str:
        if not tag_counts:
            return "<p>No tags available</p>"
        max_count = max(tag_counts.values())
        min_count = min(tag_counts.values())
        range_count = max_count - min_count if max_count != min_count else 1
        html_parts = ['<div class="tag-cloud" style="text-align: center; padding: 20px;">']
        for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True):
            normalized = (count - min_count) / range_count
            font_size = min_size + normalized * (max_size - min_size)
            color_idx = int(normalized * (len(self._default_colors) - 1))
            color = self._default_colors[color_idx]
            opacity = 0.6 + normalized * 0.4
            html_parts.append(
                f'<span class="tag-cloud-item" style="display: inline-block; margin: 5px; '
                f'font-size: {font_size:.1f}px; color: {color}; opacity: {opacity:.2f}; '
                f'cursor: pointer; transition: all 0.3s;" data-tag="{tag}" data-count="{count}">'
                f'{tag} <small>({count})</small></span>'
            )
        html_parts.append('</div>')
        return "\n".join(html_parts)

    def generate_svg(self, tag_counts: Dict[str, int], width: int = 800, height: int = 600) -> str:
        import math
        import random
        if not tag_counts:
            return f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg"></svg>'
        max_count = max(tag_counts.values())
        min_count = min(tag_counts.values())
        range_count = max_count - min_count if max_count != min_count else 1
        svg_parts = [f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">']
        svg_parts.append(f'<rect width="100%" height="100%" fill="white"/>')
        tags_sorted = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
        placed = []
        for tag, count in tags_sorted[:100]:
            normalized = (count - min_count) / range_count
            font_size = 12 + normalized * 80
            angle = random.uniform(-30, 30) if normalized < 0.7 else 0
            text_length = len(tag) * font_size * 0.6
            x = random.uniform(text_length, width - text_length)
            y = random.uniform(font_size, height - font_size)
            color_idx = int(normalized * (len(self._default_colors) - 1))
            color = self._default_colors[color_idx]
            collision = False
            for px, py, pw, ph in placed:
                if (x < px + pw and x + text_length > px and y < py + ph and y + font_size > py):
                    collision = True
                    break
            if not collision:
                placed.append((x, y, text_length, font_size))
                svg_parts.append(
                    f'<text x="{x:.1f}" y="{y + font_size:.1f}" '
                    f'font-size="{font_size:.1f}" fill="{color}" '
                    f'font-family="Microsoft YaHei, SimHei, sans-serif" '
                    f'transform="rotate({angle:.1f} {x:.1f} {y:.1f})" '
                    f'data-tag="{tag}" data-count="{count}" style="cursor: pointer;">'
                    f'{tag}</text>'
                )
        svg_parts.append('</svg>')
        return "\n".join(svg_parts)

    def get_wordcloud_available(self) -> bool:
        return WORDCLOUD_AVAILABLE
