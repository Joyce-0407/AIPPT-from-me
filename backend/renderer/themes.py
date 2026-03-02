"""
主题配色与字体规格
每个 Scene Profile 对应一套主题
"""
from pptx.util import Pt
from pptx.dml.color import RGBColor


def hex_to_rgb(hex_color: str) -> RGBColor:
    hex_color = hex_color.lstrip("#")
    r, g, b = int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
    return RGBColor(r, g, b)


THEMES: dict[str, dict] = {
    "keynote_dark": {
        "bg_color": "#0A0A0A",
        "title_color": "#FFFFFF",
        "body_color": "#E0E0E0",
        "accent_color": "#FFFFFF",
        "primary_color": "#FFFFFF",
        "title_size": Pt(40),
        "body_size": Pt(24),
        "title_bold": True,
        "font_zh": "Microsoft YaHei",
        "font_en": "Helvetica Neue",
    },
    "professional_slate": {
        "bg_color": "#FFFFFF",
        "title_color": "#1A1A1A",
        "body_color": "#333333",
        "accent_color": "#E8372C",
        "primary_color": "#1A56DB",
        "title_size": Pt(28),
        "body_size": Pt(18),
        "title_bold": True,
        "font_zh": "Microsoft YaHei",
        "font_en": "Calibri",
    },
    "research_navy": {
        "bg_color": "#FFFFFF",
        "title_color": "#1F3A6E",
        "body_color": "#1A1A1A",
        "accent_color": "#E05C3A",
        "primary_color": "#1F3A6E",
        "title_size": Pt(22),
        "body_size": Pt(14),
        "title_bold": True,
        "font_zh": "Microsoft YaHei",
        "font_en": "Calibri",
    },
    "academic_classic": {
        "bg_color": "#FFFFFF",
        "title_color": "#003087",
        "body_color": "#000000",
        "accent_color": "#CC0000",
        "primary_color": "#003087",
        "title_size": Pt(24),
        "body_size": Pt(16),
        "title_bold": True,
        "font_zh": "Microsoft YaHei",
        "font_en": "Times New Roman",
    },
    "training_vibrant": {
        "bg_color": "#FFFFFF",
        "title_color": "#1A1A1A",
        "body_color": "#333333",
        "accent_color": "#FF6B35",
        "primary_color": "#6C47FF",
        "title_size": Pt(28),
        "body_size": Pt(20),
        "title_bold": True,
        "font_zh": "Microsoft YaHei",
        "font_en": "Calibri",
    },
}

# 每个场景对应的默认主题
SCENE_THEME_MAP: dict[str, str] = {
    "keynote": "keynote_dark",
    "professional_report": "professional_slate",
    "research_report": "research_navy",
    "academic_defense": "academic_classic",
    "training_course": "training_vibrant",
}

# 字数溢出处理规则
OVERFLOW_RULES: dict[str, dict] = {
    "keynote": {
        "title_max_chars": 20,
        "point_max_chars": 15,
        "points_per_page_max": 2,
        "overflow_action": "split_page",
        "min_font_size": Pt(18),
    },
    "professional_report": {
        "title_max_chars": 35,
        "point_max_chars": 40,
        "points_per_page_max": 5,
        "overflow_action": "reduce_font",
        "min_font_size": Pt(14),
    },
    "research_report": {
        "title_max_chars": 50,
        "point_max_chars": 100,
        "points_per_page_max": 8,
        "overflow_action": "reduce_font",
        "min_font_size": Pt(10),
    },
    "academic_defense": {
        "title_max_chars": 40,
        "point_max_chars": 80,
        "points_per_page_max": 6,
        "overflow_action": "reduce_font",
        "min_font_size": Pt(12),
    },
    "training_course": {
        "title_max_chars": 30,
        "point_max_chars": 50,
        "points_per_page_max": 5,
        "overflow_action": "reduce_font",
        "min_font_size": Pt(14),
    },
}
