"""
PPT-DSL Pydantic Models
PPT 领域专用语言的数据结构定义
"""
from __future__ import annotations
from typing import Literal, Optional
from pydantic import BaseModel, Field


# ─── 枚举类型 ──────────────────────────────────────────────

SceneProfile = Literal[
    "keynote",
    "professional_report",
    "research_report",
    "academic_defense",
    "training_course",
]

DensityOverride = Literal["minimal", "light", "medium", "dense", "full"]

ChartType = Literal[
    "bar", "line", "pie", "scatter", "waterfall", "combo"
]

TableStyle = Literal["standard", "three_line", "comparison"]

DiagramType = Literal[
    "flow", "org_chart", "swot", "matrix_2x2", "timeline", "pyramid", "venn"
]

ImagePosition = Literal["right", "left", "full", "background", "top"]

ContentItemType = Literal["bullet", "numbered", "tip", "warning", "note", "hypothesis"]

Confidence = Literal["high", "medium", "low"]


# ─── 内容块 ──────────────────────────────────────────────

class ContentItem(BaseModel):
    text: str
    level: int = Field(default=1, ge=1, le=3)
    type: ContentItemType = "bullet"
    highlight: bool = False
    source_ref: Optional[str] = None


class ChartData(BaseModel):
    chart_type: ChartType
    data_source: Optional[str] = None
    data: list = Field(default_factory=list)
    x_label: Optional[str] = None
    y_label: Optional[str] = None
    highlight_point: Optional[str] = None
    insight: Optional[str] = None


class TableData(BaseModel):
    style: TableStyle = "standard"
    headers: list[str] = Field(default_factory=list)
    rows: list[list] = Field(default_factory=list)
    caption: Optional[str] = None
    source: Optional[str] = None


class VisualSpec(BaseModel):
    image_keyword: Optional[str] = None
    image_style: Literal["photo", "illustration", "icon", "diagram"] = "photo"
    image_position: ImagePosition = "right"
    image_url: Optional[str] = None   # Renderer 填充


class DiagramSpec(BaseModel):
    type: DiagramType
    nodes: list[dict] = Field(default_factory=list)
    connections: list[dict] = Field(default_factory=list)


class QualityFlags(BaseModel):
    confidence: Confidence = "high"
    needs_user_review: bool = False
    review_reason: Optional[str] = None


# ─── 单页 Slide ──────────────────────────────────────────────

class Slide(BaseModel):
    slide_id: int
    page_type: str
    density_override: Optional[DensityOverride] = None
    layout: str
    title: str
    subtitle: Optional[str] = None
    content: list[ContentItem] = Field(default_factory=list)
    chart: Optional[ChartData] = None
    table: Optional[TableData] = None
    visuals: Optional[VisualSpec] = None
    diagram: Optional[DiagramSpec] = None
    speaker_notes: Optional[str] = None
    sources: list[str] = Field(default_factory=list)
    quality_flags: QualityFlags = Field(default_factory=QualityFlags)


# ─── 主题 ──────────────────────────────────────────────

class Theme(BaseModel):
    preset: str = "professional_slate"
    primary_color: str = "#1A56DB"
    secondary_color: str = "#E8F0FE"
    accent_color: str = "#E8372C"
    font_family_zh: str = "Microsoft YaHei"
    font_family_en: str = "Helvetica Neue"
    logo_url: Optional[str] = None


# ─── 文档元数据 ──────────────────────────────────────────────

class DocMeta(BaseModel):
    scene_profile: SceneProfile
    title: str
    audience: Optional[str] = None
    total_slides: int = 0
    language: str = "zh-CN"
    author: Optional[str] = None
    organization: Optional[str] = None
    date: Optional[str] = None


# ─── 完整 DSL ──────────────────────────────────────────────

class PPTDSL(BaseModel):
    meta: DocMeta
    theme: Theme
    slides: list[Slide]


# ─── Storyline Card ──────────────────────────────────────────────

class NarrativeNode(BaseModel):
    role: str
    section_title: str
    key_point: str
    slide_count: int = 1
    source_from_input: Optional[str] = None
    confidence: Confidence = "high"


class StorylineCard(BaseModel):
    scene_profile: SceneProfile
    storyline_framework: str
    core_message: str
    estimated_slides: int
    narrative_arc: list[NarrativeNode]
    flags: dict = Field(default_factory=dict)


# ─── API 请求/响应模型 ──────────────────────────────────────────────

class GenerateRequest(BaseModel):
    content: str = Field(..., min_length=10, description="用户输入的原始文本内容")
    scene_profile: Optional[SceneProfile] = None   # 不填则自动识别
    user_intent: Optional[str] = None
    audience: Optional[str] = None
    key_emphasis: Optional[str] = None


class ClassifyResponse(BaseModel):
    detected_scene: SceneProfile
    confidence: Confidence
    detection_basis: str
    alternative_scene: Optional[SceneProfile] = None


class GenerateResponse(BaseModel):
    task_id: str
    storyline: StorylineCard
    dsl: Optional[PPTDSL] = None
    pptx_url: Optional[str] = None
    status: Literal["storyline_ready", "generating", "done", "error"] = "storyline_ready"
