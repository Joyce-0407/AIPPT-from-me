"""
Scene Classifier Agent
识别用户内容对应的场景，加载对应的 Scene Profile
"""
import json
import re
from typing import Optional
from services.llm_client import LLMClient
from models.dsl import SceneProfile, ClassifyResponse, Confidence

SCENE_LABELS = {
    "keynote": "演讲/发布会（极简视觉冲击）",
    "professional_report": "职场汇报/商业提案（逻辑+数据，结论先行）",
    "research_report": "行研报告/分析报告（信息密度高，数据严谨）",
    "academic_defense": "论文答辩/学术报告（IMRAD结构，严谨可追溯）",
    "training_course": "培训课件/知识分享（渐进式，有节奏感）",
}

KEYWORD_MAP: dict[str, list[str]] = {
    "academic_defense": [
        "答辩", "毕业", "学位", "论文", "研究生", "导师", "开题",
        "毕设", "硕士", "博士", "学术", "文献综述", "实验结果",
    ],
    "keynote": [
        "发布会", "演讲", "路演", "keynote", "ted", "大会",
        "融资", "pitch", "investor", "产品发布", "launch",
    ],
    "research_report": [
        "行研", "研报", "研究报告", "市场分析报告", "白皮书",
        "行业报告", "深度报告", "投研", "策略报告", "分析报告",
    ],
    "professional_report": [
        "汇报", "提案", "周报", "月报", "复盘", "工作总结",
        "季报", "竞品分析", "述职", "项目汇报", "经营分析",
    ],
    "training_course": [
        "培训", "课件", "教学", "课程", "内训", "学习",
        "教程", "知识分享", "讲义", "授课",
    ],
}

SYSTEM_PROMPT = """你是演示文稿场景分析专家。根据用户的输入，判断最合适的 Scene Profile。

可选 Scene（只能选其中一个）：
- keynote：演讲/发布会，信息极简，视觉冲击为主
- professional_report：职场汇报/商业提案，逻辑+数据平衡，结论先行
- research_report：行研/分析报告，信息密度高，数据严谨，来源标注
- academic_defense：论文答辩/学术报告，结构严谨，IMRAD 框架
- training_course：培训课件，渐进式，有节奏感，布鲁姆教育目标

请输出如下 JSON，不包含任何其他文字：
{
  "detected_scene": "scene_id",
  "confidence": "high|medium|low",
  "detection_basis": "识别依据（一句话，中文）",
  "alternative_scene": "次选 scene_id 或 null"
}"""


def _keyword_detect(text: str) -> Optional[SceneProfile]:
    text_lower = text.lower()
    for scene, keywords in KEYWORD_MAP.items():
        if any(kw in text_lower for kw in keywords):
            return scene  # type: ignore
    return None


class SceneClassifier:
    def __init__(self, client: LLMClient):
        self.client = client

    async def classify(self, content: str, user_intent: Optional[str] = None) -> ClassifyResponse:
        keyword_match = _keyword_detect(f"{user_intent or ''} {content}")
        user_message = (
            f"用户意图描述：{user_intent or '（未提供）'}\n\n"
            f"内容摘要（前500字）：\n{content[:500]}"
        )

        raw = await self.client.chat(SYSTEM_PROMPT, user_message, max_tokens=256)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(match.group() if match else raw)

        detected: SceneProfile = data["detected_scene"]
        confidence: Confidence = data.get("confidence", "medium")
        if keyword_match and keyword_match == detected:
            confidence = "high"

        return ClassifyResponse(
            detected_scene=detected,
            confidence=confidence,
            detection_basis=data.get("detection_basis", ""),
            alternative_scene=data.get("alternative_scene") or None,
        )
