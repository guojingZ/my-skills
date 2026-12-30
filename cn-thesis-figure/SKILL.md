---
name: cn-thesis-figure
description: Design, redraw and verify publication figures for Chinese engineering theses and journals, especially technical relationship diagrams, process evidence and quantitative charts. Use for 学位论文图件、科研流程图、知识关系图、结果分布图、中文字体及缩印检查; not for presentation slides, dashboards or general project diagrams.
---

# 中文工科学位论文 / 期刊图件

按图件最终用途和读者选择表达：同一研究项目的论文图、项目维护图与汇报图不必使用相同图形语言。先读目标章节、实际数据或来源位置、期刊/学校图件要求和作者认可的参考图。用一句话明确图回答的研究问题，再决定哪种图形关系最省文字。不要把段落直接拆成框、编号和箭头；图与表、正文分工，图内保留关系、单位、条件和必要图例。学术蓝、白底、低饱和辅助色是可选的视觉起点，不是强制模板。

- 工序：按实际路线、计量边界或输入输出选择路径图、局部线稿或时间/状态示意；没有实测时间轴时不画成精确曲线。
- 证据与本体：用来源位置、对应对象、关系边和范围表示知识形成过程。不同方案、批次或量义不得凭版面相近而合并；没有依据的实体/关系不画成事实。
- 定量：先确定分母、单位、样本/统计版本及已实现/候选范围，再选择数据图。避免用数量分布冒充质量、准确率；合计和组成项不相加，独立分母不互换。
- 图件以作者认可的版宽、易编辑源和实际用途为准。复杂关系有明显不同表达方式时可提供两个候选；无实质差异不凑数。图号及标题原则上交正文题注，项目图与论文图不要混用。

## 可复用工具（按需）
- 关系图可手写 SVG；`scripts/figlib.py` 仅为可选的 MIT 图元与几何检查库，原作者许可见 `licenses/grant-figures-LICENSE.txt`。支持坐标箭头和预检查，缺字体时的近似量测不能替代实渲。见 [使用说明](references/tools.md)。
- 数据图使用 Matplotlib 等可复算方式。可调用 `scripts/cn_plot_style.py` 的字体和指定物理版宽导出，依赖现有 Matplotlib/Pillow 及本机合适 CJK 字体；缺字必须失败而非输出方框。依项目选择宋/黑体与西文字体，保留 SVG 可编辑文本。
- `scripts/check_svg_layout.py` 使用已可用的 Playwright Chromium 或现有 Chrome，对 SVG 实际彩/灰缩印并量测文字越界、相交。无浏览器即诚实报告，不能假称通过；不默认安装全局依赖。工具不检查全部线字几何交叉、不验证专业语义，须人工逐路径核对。

交付前看原宽和实际目标宽度彩/灰缩印，按项目要求检查可编辑文字、字体、箭头起落、条件分支、边界、线穿字、图例和来源，说明未检内容（例如 Word/PDF 实排或纸印）。图形编码不只依赖颜色；不要为了检查零警告牺牲语义。只改用户指定图件，源数据、图号及正文经授权再更改。优先保留一份权威源，预览文件按项目约定处理。