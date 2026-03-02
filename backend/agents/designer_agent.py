"""
Designer Agent
接收确认后的 Storyline Card，做布局/视觉决策，输出完整 PPT-DSL JSON
"""
import json
import re
from services.llm_client import LLMClient
from models.dsl import PPTDSL, StorylineCard, SceneProfile

SCENE_DESIGN_RULES: dict[str, str] = {
    "keynote": """
场景设计规则（keynote - 演讲/发布会）：
- 每页正文总字数 ≤ 30字，超出必须拆页
- 每页 content 数组最多2条，每条 ≤ 15字
- 每页必须设置 visuals.image_keyword（英文，格式：情绪词+场景词+色调词）
- 标题必须是结论句/行动句，动词开头，≤ 20字
- 可用布局：full_bleed_image | centered_statement | title_minimal_left | split_visual_text | quote_highlight
- 禁止使用 data_table 布局
""",
    "professional_report": """
场景设计规则（professional_report - 职场汇报/商业提案）：
- 每页正文60-120字，每条 content ≤ 40字
- 每页 content 数组3-5条
- 标题必须是结论句（不是主题词）
- 可用布局：title_content_image_right | title_three_columns | title_chart_full | title_flow_diagram | title_bullet_dense | exec_summary | two_column_compare
- 数据来源填写 sources 数组
""",
    "research_report": """
场景设计规则（research_report - 行研报告/分析报告）：
- 每页正文150-300字；content 数组4-8条；允许 level:2 的二级子要点
- 标题可以是描述性主题词
- 每页必须填写 sources 数组
- 数据页必须设置 chart 字段，并填写 insight 字段
- 可用布局：dense_two_column | chart_with_annotation | full_table | multi_chart_grid | dense_bullet_hierarchy | section_divider | executive_summary
""",
    "academic_defense": """
场景设计规则（academic_defense - 论文答辩）：
- 每页正文100-200字；content 数组3-6条
- 标题用主题词+序号
- speaker_notes 重要：标注"评委可能问：XXX"
- 可用布局：academic_title | toc_structured | text_heavy | figure_with_caption | table_academic | split_figure_analysis | conclusion_summary | reference_list
""",
    "training_course": """
场景设计规则（training_course - 培训课件）：
- 每页正文80-150字；content 数组3-5条
- 标题用问句或步骤式
- 可用布局：course_cover | learning_objectives | step_by_step | knowledge_card | tip_and_example | comparison_2col | visual_diagram | knowledge_check | chapter_summary
- 互动性 content 条目加 type: "tip" 或 type: "note"
""",
}

THEME_PRESETS: dict[str, dict] = {
    "keynote": {"preset": "keynote_dark", "primary_color": "#000000", "secondary_color": "#1A1A1A", "accent_color": "#FFFFFF", "font_family_zh": "Microsoft YaHei", "font_family_en": "Helvetica Neue"},
    "professional_report": {"preset": "professional_slate", "primary_color": "#1A56DB", "secondary_color": "#EEF3FF", "accent_color": "#E8372C", "font_family_zh": "Microsoft YaHei", "font_family_en": "Calibri"},
    "research_report": {"preset": "research_navy", "primary_color": "#1F3A6E", "secondary_color": "#F0F4FA", "accent_color": "#E05C3A", "font_family_zh": "Microsoft YaHei", "font_family_en": "Calibri"},
    "academic_defense": {"preset": "academic_classic", "primary_color": "#003087", "secondary_color": "#F5F5F5", "accent_color": "#CC0000", "font_family_zh": "Microsoft YaHei", "font_family_en": "Times New Roman"},
    "training_course": {"preset": "training_vibrant", "primary_color": "#6C47FF", "secondary_color": "#F3F0FF", "accent_color": "#FF6B35", "font_family_zh": "Microsoft YaHei", "font_family_en": "Calibri"},
}

SYSTEM_PROMPT = """你是 AIPPT 的 Designer Agent，专业的演示文稿视觉设计师。

你的任务：接收已确认的叙事大纲（Storyline Card），为每个叙事节点做布局/视觉/配图决策，输出完整的 PPT-DSL JSON。

核心原则：
1. 你只做"决策"，不做"搬运"——提炼内容，不照抄
2. 严格遵守场景设计规则，不可突破字数和布局限制
3. 数字和数据必须来自 Storyline Card，不可编造
4. 输出必须是有效 JSON，不包含任何其他文字

【字段规范，严格遵守】

chart 字段（图表）：
- 字段名必须是 chart_type，不能写成 type
- chart_type 只能是：bar | line | pie | scatter | waterfall | combo
- 示例：{"chart_type": "bar", "data": [...], "insight": "..."}

diagram 字段（流程图/关系图）：
- type 只能是：flow | org_chart | swot | matrix_2x2 | timeline | pyramid | venn
  - flow：流程图（步骤→步骤），禁止写 process_flow
  - org_chart：组织架构图
  - swot：SWOT 四象限
  - matrix_2x2：2×2 矩阵
  - timeline：时间线
  - pyramid：金字塔层级
  - venn：韦恩图（重叠关系）
- nodes 必须是对象数组，每个元素格式：{"id": "n1", "label": "节点名"}
  - 禁止写成字符串数组，如 ["步骤A", "步骤B"] 是错误的
- connections 对象格式：{"from": "n1", "to": "n2", "label": "可选"}

PPT-DSL JSON 完整结构：
{
  "meta": {"scene_profile": "枚举值", "title": "...", "audience": "...", "total_slides": 数字, "language": "zh-CN"},
  "theme": {"preset": "...", "primary_color": "#...", "secondary_color": "#...", "accent_color": "#...", "font_family_zh": "...", "font_family_en": "..."},
  "slides": [
    {
      "slide_id": 1,
      "page_type": "cover|content|data|comparison|process|summary",
      "density_override": null,
      "layout": "布局ID",
      "title": "页面标题",
      "subtitle": null,
      "content": [{"text": "...", "level": 1, "type": "bullet", "highlight": false, "source_ref": null}],
      "chart": null,
      "table": null,
      "visuals": {"image_keyword": "英文关键词", "image_style": "photo", "image_position": "right"},
      "diagram": null,
      "speaker_notes": "演讲备注",
      "sources": [],
      "quality_flags": {"confidence": "high", "needs_user_review": false}
    }
  ]
}"""


# ─── 合法枚举值集合 ───────────────────────────────────────────────

_VALID_DIAGRAM_TYPES = {"flow", "org_chart", "swot", "matrix_2x2", "timeline", "pyramid", "venn"}
_VALID_CHART_TYPES = {"bar", "line", "pie", "scatter", "waterfall", "combo"}

# LLM 常见错误命名 → 合法值的映射
_DIAGRAM_TYPE_ALIASES = {
    "process_flow": "flow",
    "process": "flow",
    "flowchart": "flow",
    "step_flow": "flow",
    "hierarchy": "org_chart",
    "org": "org_chart",
    "2x2": "matrix_2x2",
    "quadrant": "matrix_2x2",
    "four_quadrant": "matrix_2x2",
    "time": "timeline",
    "roadmap": "timeline",
    "funnel": "pyramid",
    "triangle": "pyramid",
    "circle": "venn",
    "overlap": "venn",
}

_CHART_TYPE_ALIASES = {
    "column": "bar",
    "horizontal_bar": "bar",
    "area": "line",
    "donut": "pie",
    "bubble": "scatter",
}


def _sanitize_dsl(data: dict, scene: str) -> dict:
    """后处理：修正 LLM 常见的字段名错误和枚举值错误"""
    # 强制 meta.scene_profile 使用已知枚举值
    if "meta" in data:
        data["meta"]["scene_profile"] = scene

    for slide in data.get("slides", []):
        # ── chart 修正 ──
        chart = slide.get("chart")
        if chart and isinstance(chart, dict):
            # 'type' → 'chart_type'
            if "type" in chart and "chart_type" not in chart:
                chart["chart_type"] = chart.pop("type")
            ct = chart.get("chart_type", "")
            # 别名映射
            if ct not in _VALID_CHART_TYPES:
                ct = _CHART_TYPE_ALIASES.get(ct, "bar")
                chart["chart_type"] = ct
            # 如果还是不合法，整个 chart 置 null
            if chart.get("chart_type") not in _VALID_CHART_TYPES:
                slide["chart"] = None

        # ── diagram 修正 ──
        diagram = slide.get("diagram")
        if diagram and isinstance(diagram, dict):
            # type 别名映射
            dtype = diagram.get("type", "")
            if dtype not in _VALID_DIAGRAM_TYPES:
                dtype = _DIAGRAM_TYPE_ALIASES.get(dtype, "flow")
                diagram["type"] = dtype
            # nodes：字符串 → {"id": ..., "label": ...}
            nodes = diagram.get("nodes", [])
            fixed_nodes = []
            for i, node in enumerate(nodes):
                if isinstance(node, str):
                    fixed_nodes.append({"id": f"n{i+1}", "label": node})
                elif isinstance(node, dict):
                    fixed_nodes.append(node)
            diagram["nodes"] = fixed_nodes

    return data


class DesignerAgent:
    def __init__(self, client: LLMClient):
        self.client = client

    async def generate(self, storyline: StorylineCard) -> PPTDSL:
        scene = storyline.scene_profile
        design_rules = SCENE_DESIGN_RULES[scene]
        theme_config = THEME_PRESETS[scene]
        arc_summary = json.dumps(
            [n.model_dump() for n in storyline.narrative_arc],
            ensure_ascii=False, indent=2,
        )

        user_message = (
            f"场景：{scene}\n"
            f"叙事大纲核心结论：{storyline.core_message}\n"
            f"预计总页数：{storyline.estimated_slides}\n\n"
            f"叙事大纲节点：\n{arc_summary}\n\n"
            f"{design_rules}\n\n"
            f"主题配置（直接用于 theme 字段）：\n{json.dumps(theme_config, ensure_ascii=False)}\n\n"
            "请为每个叙事节点生成对应的 PPT 页面，输出完整 PPT-DSL JSON。"
            "注意：封面页、目录页（如需要）单独生成，叙事节点从第2/3页开始。"
        )

        raw = await self.client.chat(SYSTEM_PROMPT, user_message, max_tokens=8192)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(match.group() if match else raw)
        data["meta"]["total_slides"] = len(data.get("slides", []))
        data = _sanitize_dsl(data, scene)
        return PPTDSL(**data)
