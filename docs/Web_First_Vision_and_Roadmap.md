# Web-First AIPPT 产品愿景与技术路径 (Web-First Vision & Roadmap)

## 0. 核心决策 (Decision)
我们采用 **"Web First, PPT Compatible" (Web 优先，兼容 PPT)** 的战略。
虽然最终交付形式可以是 PPTX，但**创作体验**和**演示内核**必须基于现代 Web 技术重构。
这意味着我们不是在复刻 PowerPoint，而是在创造一个**“互动思想画布” (Interactive Thought Canvas)**。

---

## 1. 为什么选择 Web 核？(Why Web Core)

### 1.1 突破传统 PPT 的物理限制
*   **流式排版 (Fluid Layout):** 利用 Flexbox/Grid 实现内容自动适应容器，解决“文字溢出文本框”的排版难题。
*   **无限画布 (Infinite Canvas):** 预留 ZUI (Zoomable UI) 接口，未来可实现 Prezi 式的层级缩放演示。
*   **活数据 (Live Data):** 图表不是死图，而是 ECharts/Recharts 组件，可连接 API 实时更新数据。

### 1.2 重新定义演示体验
*   **非线性探索:** 点击图表下钻 (Drill-down) 查看详情，而非翻页。
*   **双向互动:** 内置投票、问卷、评论功能，让听众参与演示。
*   **异步讲解:** 每一页可嵌入 Loom 式的圆形头像视频讲解，或由 AI 数字人代讲。

---

## 2. Phase 1 技术架构调整 (Architecture Refinement)

### 2.1 双模引擎设计
*   **Editor Mode (Web):** 基于 React + Canvas (Konva/Fabric) 的富文本编辑器。支持拖拽、组件化、响应式布局。
*   **Export Mode (PPTX):** 降维打击。编写转换器 (Converter)，将 Web 组件映射为 PPTX XML。
    *   *难点:* Flex 布局 -> 绝对坐标转换算法。
    *   *策略:* 优先保证 Web 体验，PPTX 导出作为“快照”备份。

### 2.2 核心组件
1.  **React Editor:** 所见即所得 (WYSIWYG) 编辑器。
2.  **Smart Components:** 智能组件库（如：自动变色的 SWOT 分析图、可交互的增长曲线图）。
3.  **PPT-DSL (JSON):** 依然作为中间层协议，描述页面结构。
4.  **Renderer Service:** 后端服务，负责将 JSON 转换为 .pptx 文件下载。

---

## 3. MVP 阶段目标 (MVP Goals)
**聚焦：“Web 编辑器 + PPTX 导出”**
1.  **Web 体验:** 用户在浏览器中通过自然语言指令生成 PPT，并能通过拖拽微调布局。
2.  **兼容性:** 能够完美导出为 .pptx 文件，在 Office 中打开不乱码、不错位。
3.  **预留接口:** 架构设计上预留 WebSocket 和 API 接口，为未来 Phase 2/3 的“实时数据”和“多人协作”打地基。

---

## 4. 风险与对策
*   **转换失真:** Web 的 CSS 特效（阴影、渐变、动画）在 PPT 中可能不支持。
    *   *对策:* 建立**“功能白名单”**。编辑器只允许使用 PPT 能兼容的样式子集。对于不支持的高级特效，导出时自动光栅化为图片。
*   **性能问题:** 浏览器渲染大量图表可能卡顿。
    *   *对策:* 使用 Canvas 渲染图表，而非大量 DOM 节点。
