# Phase 1: The Re-styler 架构设计与技术规范

## 1. 核心目标 (Objective)
**“给一段凌乱的文字，还一个大师级的排版。”**
本阶段的核心不是“生成内容”，而是“渲染形式”。我们要建立一套 **Prompt-to-PPTX** 的工业级流水线。

---

## 2. 核心挑战与解决方案 (The Problem & Solution)

### 挑战：为什么现在的 AI PPT 很丑？
1.  **直接生成 XML:** LLM 不擅长生成几万行的 XML 结构，容易出错且无法调试。
2.  **死板模板:** 大多数竞品只是把文字填空到一个写死的 PPT 模板里，字多了就溢出，字少了就空。

### 解决方案：PPT-DSL 中间层架构
我们要定义一套 **JSON 中间态协议 (Domain Specific Language)**。

**流程：**
User Input -> **Designer Agent** -> **PPT-DSL (JSON)** -> **Renderer (Python)** -> PPTX File

---

## 3. 系统组件设计 (System Components)

### 3.1 The Input Layer (输入层)
*   **Raw Text:** 用户的一段话、大纲列表、或 Markdown。
*   **Style Context:** 用户选择的风格（简约/科技/复古）或上传的 Logo/配色。

### 3.2 The Designer Agent (设计师大脑)
*   **职责：** 不负责写文件，只负责**做决定**。
*   **Prompt 策略：**
    *   **Content Structuring:** 把长文本拆解为 Key Points。
    *   **Layout Selection:** 决定这一页是用 `Title Only`，还是 `Text & Image`，还是 `Comparison`。
    *   **Visual Direction:** 决定配图关键词（如 "team meeting, professional, blue tone"）。
*   **Output:** 输出标准化的 PPT-DSL JSON。

### 3.3 The PPT-DSL Protocol (协议层)
```json
{
  "slides": [
    {
      "layout": "Title_Content_Image_Right",
      "title": "Q3 增长策略",
      "content": [
        "核心增长点在于企业级市场",
        "预计带来 30% 营收提升"
      ],
      "visuals": {
        "image_keyword": "growth chart abstract",
        "position": "right"
      },
      "notes": "演讲时强调 30% 这个数字"
    }
  ],
  "theme": {
    "primary_color": "#0055FF",
    "font_family": "Microsoft YaHei"
  }
}
```

### 3.4 The Renderer Engine (渲染引擎)
*   **技术栈选型：** Python (`python-pptx`)。
*   **核心逻辑：**
    *   **Template Matching:** 拥有一个高质量的 PPT 母版库（Master Slides）。
    *   **Auto-Layout:** 动态计算文本框大小，如果字数过多，自动缩小字号或分拆页面。
    *   **Asset Injection:** 调用 Unsplash/Pexels API 获取高清图并插入。

---

## 4. MVP 功能清单 (Feature List)

### P0 (必须有)
1.  **Markdown 转 PPT:** 支持由 Markdown 大纲直接生成 PPT。
2.  **智能配图:** 根据每页内容自动搜索并插入高质量图片。
3.  **基础排版引擎:** 自动对齐、统一字体、应用预设主题（3-5套）。
4.  **导出 PPTX:** 生成原生可编辑文件。

### P1 (应该有)
1.  **局部重绘:** 用户修改 JSON 中的某个字段，重新渲染单页。
2.  **自定义主题:** 用户上传 Logo 和主色值。

---

## 5. 风险与对策
*   **幻觉风险:** Agent 生成的内容不符合事实。
    *   *对策:* Phase 1 侧重“重绘”，尽量只使用用户提供的文本，不做发散生成。
*   **排版崩坏:** 文字溢出文本框。
    *   *对策:* 在 Renderer 中写死“字数检查逻辑”，超过一定字数自动截断或缩小字号。
