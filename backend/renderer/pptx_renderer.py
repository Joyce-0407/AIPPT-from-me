"""
PPTX Renderer
将 PPT-DSL JSON 渲染为真实的 .pptx 文件
"""
import io
import httpx
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from lxml import etree

from models.dsl import PPTDSL, Slide
from renderer.themes import THEMES, SCENE_THEME_MAP, OVERFLOW_RULES, hex_to_rgb

# 幻灯片尺寸：16:9 宽屏
SLIDE_WIDTH = Inches(13.33)
SLIDE_HEIGHT = Inches(7.5)

# 安全边距
MARGIN = Inches(0.6)
CONTENT_TOP = Inches(1.5)
CONTENT_HEIGHT = Inches(5.5)


class PPTXRenderer:

    def render(self, dsl: PPTDSL) -> bytes:
        prs = Presentation()
        prs.slide_width = SLIDE_WIDTH
        prs.slide_height = SLIDE_HEIGHT

        scene = dsl.meta.scene_profile
        theme_name = dsl.theme.preset if dsl.theme.preset in THEMES else SCENE_THEME_MAP.get(scene, "professional_slate")
        theme = THEMES[theme_name]
        overflow = OVERFLOW_RULES.get(scene, OVERFLOW_RULES["professional_report"])

        for slide_data in dsl.slides:
            self._render_slide(prs, slide_data, theme, overflow, scene, dsl.theme)

        buf = io.BytesIO()
        prs.save(buf)
        return buf.getvalue()

    def _render_slide(self, prs, slide: Slide, theme: dict, overflow: dict, scene: str, dsl_theme):
        layout = prs.slide_layouts[6]  # 空白布局
        sl = prs.slides.add_slide(layout)

        # 背景色
        bg_color = hex_to_rgb(
            dsl_theme.primary_color if slide.page_type == "cover" and scene == "keynote"
            else theme["bg_color"]
        )
        self._set_background(sl, bg_color)

        # 封面页特殊处理
        if slide.page_type == "cover":
            self._render_cover(sl, slide, theme, scene, dsl_theme)
            return

        # 顶部色条（professional/research/academic 场景）
        if scene in ("professional_report", "research_report", "academic_defense"):
            self._add_top_bar(sl, theme)

        # 标题
        title_text = self._truncate(slide.title, overflow["title_max_chars"])
        title_box = sl.shapes.add_textbox(
            MARGIN, Inches(0.25),
            SLIDE_WIDTH - MARGIN * 2, Inches(0.9)
        )
        self._set_text(
            title_box.text_frame, title_text,
            size=theme["title_size"],
            bold=theme["title_bold"],
            color=hex_to_rgb(dsl_theme.primary_color),
            font=theme["font_zh"],
        )

        # 判断布局类型，决定内容区域
        has_image = (
            slide.visuals and slide.visuals.image_url
            and slide.layout in ("title_content_image_right", "split_visual_text")
        )
        has_chart = slide.chart is not None

        if has_image:
            self._render_image_right_layout(sl, slide, theme, overflow, dsl_theme)
        elif has_chart:
            self._render_chart_layout(sl, slide, theme, dsl_theme)
        elif slide.table:
            self._render_table_layout(sl, slide, theme, dsl_theme)
        else:
            self._render_text_layout(sl, slide, theme, overflow, dsl_theme)

        # 演讲备注
        if slide.speaker_notes:
            sl.notes_slide.notes_text_frame.text = slide.speaker_notes

        # 数据来源页脚（research/academic 场景）
        if slide.sources and scene in ("research_report", "academic_defense"):
            self._add_source_footer(sl, slide.sources, theme)

        # training_course 进度条（简化版：底部彩色条）
        if scene == "training_course":
            self._add_progress_bar(sl, dsl_theme)

    def _render_cover(self, sl, slide: Slide, theme: dict, scene: str, dsl_theme):
        """封面页渲染"""
        is_dark = scene == "keynote"
        text_color = hex_to_rgb("#FFFFFF") if is_dark else hex_to_rgb(theme["title_color"])
        sub_color = hex_to_rgb("#AAAAAA") if is_dark else hex_to_rgb("#666666")

        # 主标题
        title_box = sl.shapes.add_textbox(
            MARGIN, Inches(2.2),
            SLIDE_WIDTH - MARGIN * 2, Inches(2.0)
        )
        tf = title_box.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        run = p.add_run()
        run.text = slide.title
        run.font.size = Pt(40)
        run.font.bold = True
        run.font.color.rgb = text_color
        run.font.name = theme["font_zh"]

        # 副标题
        if slide.subtitle:
            sub_box = sl.shapes.add_textbox(
                MARGIN, Inches(4.4),
                SLIDE_WIDTH - MARGIN * 2, Inches(0.7)
            )
            self._set_text(
                sub_box.text_frame, slide.subtitle,
                size=Pt(20), bold=False, color=sub_color,
                font=theme["font_zh"], align=PP_ALIGN.CENTER,
            )

        # 底部装饰线
        line = sl.shapes.add_connector(
            1,  # MSO_CONNECTOR.STRAIGHT
            MARGIN, Inches(5.2),
            SLIDE_WIDTH - MARGIN, Inches(5.2),
        )
        line.line.color.rgb = hex_to_rgb(dsl_theme.primary_color if not is_dark else "#444444")
        line.line.width = Pt(1)

    def _render_text_layout(self, sl, slide: Slide, theme: dict, overflow: dict, dsl_theme):
        """纯文字布局"""
        if not slide.content:
            return

        body_box = sl.shapes.add_textbox(
            MARGIN, CONTENT_TOP,
            SLIDE_WIDTH - MARGIN * 2, CONTENT_HEIGHT
        )
        tf = body_box.text_frame
        tf.word_wrap = True

        for i, item in enumerate(slide.content):
            text = self._truncate(item.text, overflow["point_max_chars"])
            indent = "    " * (item.level - 1)
            bullet = "• " if item.level == 1 else "◦ "

            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()

            p.space_before = Pt(6)
            run = p.add_run()
            run.text = f"{indent}{bullet}{text}"

            size = theme["body_size"]
            if item.highlight:
                run.font.bold = True
                run.font.color.rgb = hex_to_rgb(dsl_theme.accent_color)
            else:
                run.font.color.rgb = hex_to_rgb(theme["body_color"])

            run.font.size = size
            run.font.name = theme["font_zh"]

    def _render_image_right_layout(self, sl, slide: Slide, theme: dict, overflow: dict, dsl_theme):
        """左文右图布局"""
        content_width = SLIDE_WIDTH / 2 - MARGIN - Inches(0.2)

        # 左侧文字
        body_box = sl.shapes.add_textbox(
            MARGIN, CONTENT_TOP, content_width, CONTENT_HEIGHT
        )
        tf = body_box.text_frame
        tf.word_wrap = True

        for i, item in enumerate(slide.content):
            text = self._truncate(item.text, overflow["point_max_chars"])
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.space_before = Pt(8)
            run = p.add_run()
            run.text = f"• {text}"
            run.font.size = theme["body_size"]
            run.font.color.rgb = hex_to_rgb(
                dsl_theme.accent_color if item.highlight else theme["body_color"]
            )
            run.font.name = theme["font_zh"]

        # 右侧图片
        img_left = SLIDE_WIDTH / 2 + Inches(0.1)
        img_top = CONTENT_TOP
        img_width = SLIDE_WIDTH / 2 - MARGIN - Inches(0.1)
        img_height = CONTENT_HEIGHT

        image_url = slide.visuals.image_url if slide.visuals else None
        if image_url:
            try:
                import httpx
                response = httpx.get(image_url, timeout=5.0)
                if response.status_code == 200:
                    img_stream = io.BytesIO(response.content)
                    sl.shapes.add_picture(img_stream, img_left, img_top, img_width, img_height)
                    return
            except Exception:
                pass

        # fallback：灰色占位矩形
        placeholder = sl.shapes.add_shape(1, img_left, img_top, img_width, img_height)
        placeholder.fill.solid()
        placeholder.fill.fore_color.rgb = RGBColor(0xE0, 0xE0, 0xE0)
        placeholder.line.fill.background()

    def _render_chart_layout(self, sl, slide: Slide, theme: dict, dsl_theme):
        """图表布局（简化版：显示 insight 文字 + 图表占位）"""
        chart = slide.chart

        # 图表占位矩形
        chart_box = sl.shapes.add_shape(
            1,  # MSO_SHAPE_TYPE.RECTANGLE
            MARGIN, CONTENT_TOP,
            SLIDE_WIDTH - MARGIN * 2 - Inches(2.8), CONTENT_HEIGHT - Inches(0.5)
        )
        chart_box.fill.solid()
        chart_box.fill.fore_color.rgb = hex_to_rgb("#F0F4FA")
        chart_box.line.color.rgb = hex_to_rgb(dsl_theme.primary_color)

        # 图表类型标注
        chart_label_box = sl.shapes.add_textbox(
            MARGIN + Inches(0.2), CONTENT_TOP + Inches(0.2),
            Inches(3), Inches(0.5)
        )
        self._set_text(
            chart_label_box.text_frame,
            f"[{chart.chart_type.upper()} CHART]",
            size=Pt(12), bold=False,
            color=hex_to_rgb("#888888"),
            font=theme["font_en"],
        )

        # Insight 文字框（右侧）
        if chart.insight:
            insight_box = sl.shapes.add_textbox(
                SLIDE_WIDTH - Inches(2.6), CONTENT_TOP,
                Inches(2.2), CONTENT_HEIGHT - Inches(0.5)
            )
            tf = insight_box.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            run = p.add_run()
            run.text = chart.insight
            run.font.size = Pt(13)
            run.font.color.rgb = hex_to_rgb(theme["body_color"])
            run.font.name = theme["font_zh"]

        # 来源
        if chart.data_source:
            src_box = sl.shapes.add_textbox(
                MARGIN, SLIDE_HEIGHT - Inches(0.4),
                SLIDE_WIDTH - MARGIN * 2, Inches(0.3)
            )
            self._set_text(
                src_box.text_frame, f"数据来源：{chart.data_source}",
                size=Pt(10), bold=False,
                color=hex_to_rgb("#888888"),
                font=theme["font_zh"],
            )

    def _render_table_layout(self, sl, slide: Slide, theme: dict, dsl_theme):
        """表格布局"""
        table_data = slide.table
        if not table_data or not table_data.headers:
            return

        rows = len(table_data.rows) + 1
        cols = len(table_data.headers)

        table = sl.shapes.add_table(
            rows, cols,
            MARGIN, CONTENT_TOP,
            SLIDE_WIDTH - MARGIN * 2,
            CONTENT_HEIGHT - Inches(0.5)
        ).table

        # 表头
        for j, header in enumerate(table_data.headers):
            cell = table.cell(0, j)
            cell.text = header
            cell.fill.solid()
            cell.fill.fore_color.rgb = hex_to_rgb(dsl_theme.primary_color)
            for para in cell.text_frame.paragraphs:
                for run in para.runs:
                    run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
                    run.font.bold = True
                    run.font.size = Pt(13)
                    run.font.name = theme["font_zh"]

        # 表格内容
        for i, row in enumerate(table_data.rows):
            for j, cell_val in enumerate(row):
                cell = table.cell(i + 1, j)
                cell.text = str(cell_val)
                if i % 2 == 1:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = RGBColor(0xF5, 0xF7, 0xFA)
                for para in cell.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.size = Pt(12)
                        run.font.name = theme["font_zh"]

    def _add_top_bar(self, sl, theme: dict):
        """顶部装饰色条"""
        bar = sl.shapes.add_shape(1, 0, 0, SLIDE_WIDTH, Inches(0.08))
        bar.fill.solid()
        bar.fill.fore_color.rgb = hex_to_rgb(theme["primary_color"])
        bar.line.fill.background()

    def _add_source_footer(self, sl, sources, theme: dict):
        """数据来源脚注"""
        text = "来源：" + " | ".join(sources[:3])
        box = sl.shapes.add_textbox(
            MARGIN, SLIDE_HEIGHT - Inches(0.35),
            SLIDE_WIDTH - MARGIN * 2, Inches(0.28)
        )
        self._set_text(
            box.text_frame, text,
            size=Pt(9), bold=False,
            color=hex_to_rgb("#888888"),
            font=theme["font_zh"],
        )

    def _add_progress_bar(self, sl, dsl_theme):
        """培训场景底部进度条"""
        bar = sl.shapes.add_shape(
            1, 0, SLIDE_HEIGHT - Inches(0.05),
            SLIDE_WIDTH, Inches(0.05)
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = hex_to_rgb(dsl_theme.primary_color)
        bar.line.fill.background()

    def _set_background(self, slide, color: RGBColor):
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = color

    def _set_text(
        self, text_frame, text: str,
        size: Pt = Pt(18), bold: bool = False,
        color: RGBColor = RGBColor(0, 0, 0),
        font: str = "Microsoft YaHei",
        align: PP_ALIGN = PP_ALIGN.LEFT,
    ):
        text_frame.word_wrap = True
        p = text_frame.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = text
        run.font.size = size
        run.font.bold = bold
        run.font.color.rgb = color
        run.font.name = font

    def _truncate(self, text: str, max_chars: int) -> str:
        if len(text) <= max_chars:
            return text
        return text[:max_chars - 1] + "…"
