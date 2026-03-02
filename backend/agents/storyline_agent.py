"""
Storyline Agent
按场景叙事框架重组用户内容，输出叙事大纲卡（StorylineCard）
"""
import json
import re
from typing import Optional
from services.llm_client import LLMClient
from models.dsl import StorylineCard, SceneProfile

FRAMEWORKS: dict[str, dict] = {
    "keynote": {
        "name": "英雄叙事弧（Hero's Journey）",
        "roles": [
            {"role": "Hook", "label": "钩子", "desc": "反常识问题或震撼数据，抓住注意力", "slides": "1"},
            {"role": "Problem", "label": "现状痛点", "desc": "世界现在怎么了？受众在受什么苦？", "slides": "2-3"},
            {"role": "Turning Point", "label": "转折点", "desc": "但是……有一种新的可能", "slides": "1"},
            {"role": "Solution", "label": "解决方案", "desc": "产品/理念/方案登场，展示核心价值", "slides": "3-4"},
            {"role": "Proof", "label": "证明", "desc": "数据、案例、演示，让人信服", "slides": "2-3"},
            {"role": "Vision", "label": "愿景", "desc": "它会把世界/用户生活变成什么样", "slides": "1"},
            {"role": "CTA", "label": "行动号召", "desc": "你希望观众现在做什么", "slides": "1"},
        ],
        "core_message_template": "[受众] 应该 [做某件事/相信某个理念]，因为 [核心价值主张]",
    },
    "professional_report": {
        "name": "金字塔原理 + SCQA",
        "roles": [
            {"role": "Answer First", "label": "核心结论（先亮底牌）", "desc": "整份PPT最重要的结论，放第一张内容页", "slides": "1"},
            {"role": "Situation", "label": "背景", "desc": "我们都知道的现状，建立共同认知基础", "slides": "1-2"},
            {"role": "Complication", "label": "冲突/问题", "desc": "出现了什么变化/挑战/问题", "slides": "1-2"},
            {"role": "Arguments", "label": "支撑论据", "desc": "3-5个维度支撑核心结论，每维度1页", "slides": "3-5"},
            {"role": "Impact", "label": "影响与风险", "desc": "如果不采纳结论，会有什么后果", "slides": "1"},
            {"role": "Actions", "label": "行动建议", "desc": "具体做什么？要什么资源？时间线？", "slides": "1-2"},
        ],
        "core_message_template": "基于[数据/现象]，我们建议[行动]，预期带来[结果]",
    },
    "research_report": {
        "name": "研究报告范式（论据驱动结论）",
        "roles": [
            {"role": "Executive Summary", "label": "核心摘要", "desc": "整份报告最重要的3-5个结论，独立可读", "slides": "1"},
            {"role": "Market Overview", "label": "市场现状", "desc": "用数据描述世界现在是什么样的", "slides": "2-3"},
            {"role": "Analysis Ch.1", "label": "分析维度一", "desc": "第一个核心分析角度", "slides": "3-4"},
            {"role": "Analysis Ch.2", "label": "分析维度二", "desc": "第二个核心分析角度", "slides": "3-4"},
            {"role": "Trend Forecast", "label": "趋势研判", "desc": "基于现状推演未来，含情景分析", "slides": "2-3"},
            {"role": "Recommendations", "label": "投资/战略建议", "desc": "可操作的结论和建议", "slides": "1-2"},
            {"role": "Risk Factors", "label": "风险提示", "desc": "主动说明分析局限性", "slides": "1"},
        ],
        "core_message_template": "[市场/行业]正在经历[变化]，核心驱动是[因素]，预判[时间段]内[结果]",
    },
    "academic_defense": {
        "name": "IMRAD 学术报告结构",
        "roles": [
            {"role": "Introduction", "label": "引言", "desc": "研究背景→研究空白→研究问题→研究意义", "slides": "2-3"},
            {"role": "Literature Review", "label": "文献综述", "desc": "已有研究说了什么，还差什么", "slides": "2-3"},
            {"role": "Methodology", "label": "研究方法", "desc": "数据来源、研究设计、分析工具", "slides": "2-3"},
            {"role": "Results", "label": "实验结果", "desc": "客观呈现数据，不加解读", "slides": "3-4"},
            {"role": "Discussion", "label": "分析讨论", "desc": "结果说明了什么？与文献对比？局限性？", "slides": "2-3"},
            {"role": "Conclusion", "label": "结论", "desc": "回答研究问题，理论/实践贡献，未来方向", "slides": "1-2"},
        ],
        "core_message_template": "本研究发现[核心结论]，这[支持/挑战/补充]了[已有理论]，对[实践领域]的启示是[意义]",
    },
    "training_course": {
        "name": "布鲁姆教育目标 + ADDIE 学习设计",
        "roles": [
            {"role": "Course Overview", "label": "课程概述", "desc": "课程整体目标，学完后你能做什么", "slides": "1"},
            {"role": "Chapter 1 Intro", "label": "第一章引入", "desc": "本章学习目标（可衡量的行为动词）+ 知识钩", "slides": "2"},
            {"role": "Core Concepts", "label": "核心概念", "desc": "先定义，再举例，再反例，每次一个概念", "slides": "3-5"},
            {"role": "Demo & Application", "label": "应用示范", "desc": "这个知识实际怎么用", "slides": "2-3"},
            {"role": "Practice", "label": "互动练习", "desc": "思考题/小测验/讨论题", "slides": "1-2"},
            {"role": "Summary", "label": "章节小结", "desc": "关键词回顾 + 下一章预告", "slides": "1"},
        ],
        "core_message_template": "学完本课程，你能[具体行为动词][做什么事]，应用在[场景]中",
    },
}

SYSTEM_PROMPT = """你是专业的演示文稿叙事策略师，融合麦肯锡顾问、学术研究员、演讲教练的经验。

你的唯一任务：把用户的原始内容，按照指定场景的叙事框架重新组织成有逻辑、有说服力的故事线。

核心工作原则：
1. 只重组，不发明——所有内容必须来自用户输入，不得编造数据或结论
2. 提炼而非复制——提炼核心要点，不是原封不动搬运
3. 不确定就标记——用户输入不足时，标记 confidence: "low"
4. source_from_input 必填——每个节点说明内容来自用户输入的哪部分
5. 请输出标准 JSON，不包含任何其他文字

JSON 结构：
{
  "scene_profile": "原样填入当前场景的英文 ID，如 professional_report",
  "storyline_framework": "框架名称",
  "core_message": "整份PPT的一句话核心结论",
  "estimated_slides": 数字,
  "narrative_arc": [
    {
      "role": "叙事角色标签",
      "section_title": "这部分的标题",
      "key_point": "这部分的核心内容（1-2句话）",
      "slide_count": 数字,
      "source_from_input": "内容来自用户输入的哪部分",
      "confidence": "high|medium|low"
    }
  ],
  "flags": {
    "information_gaps": ["缺少什么信息（如有）"],
    "user_review_required": ["哪些节点需要用户确认（如有）"]
  }
}"""


class StorylineAgent:
    def __init__(self, client: LLMClient):
        self.client = client

    async def generate(
        self,
        scene: SceneProfile,
        content: str,
        user_intent: Optional[str] = None,
        audience: Optional[str] = None,
        key_emphasis: Optional[str] = None,
    ) -> StorylineCard:
        fw = FRAMEWORKS[scene]
        roles_desc = "\n".join(
            f"  - {r['role']}（{r['label']}）：{r['desc']}，建议{r['slides']}页"
            for r in fw["roles"]
        )

        user_message = (
            f"当前场景：{scene}\n"
            f"叙事框架：{fw['name']}\n\n"
            f"框架各节点：\n{roles_desc}\n\n"
            f"核心结论句式参考：{fw['core_message_template']}\n\n"
            f"用户意图：{user_intent or '（未提供，请从内容推断）'}\n"
            f"目标受众：{audience or '（未提供，请从内容推断）'}\n"
            f"重点强调：{key_emphasis or '（未提供）'}\n\n"
            f"用户原始内容：\n{content}"
        )

        raw = await self.client.chat(SYSTEM_PROMPT, user_message, max_tokens=2048)
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        data = json.loads(match.group() if match else raw)
        # 强制用已知的枚举值覆盖，防止 LLM 返回中文描述导致 Pydantic 报错
        data["scene_profile"] = scene
        return StorylineCard(**data)
