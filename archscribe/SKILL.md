---
name: archscribe
description: 分析项目架构、代码调用、业务流程、Skill 机制、团队分工和多 Agent 交接，绘制有依据的系统全景、泳道、分支循环图。支持可编辑 Excalidraw、PNG、SVG、手绘架构图、交互 HTML 和按需 GIF/MP4。个人项目使用，不用于学位论文图件。
---

# Project Atlas · Archscribe

先用一句话说明读者要弄清的关系。简单问题可以直接用文字回答。要求制图时，默认给一张专业蓝白静态图、可编辑源及保留 evidence/unknowns 的 JSON spec（重新生成与追溯）。按最终读者与用途选择图形语言；同一项目的论文、汇报和维护图可使用不同方法。

## 从事实到关系

1. 先看现行入口和本次授权。项目从 README 追到调用入口、数据读写和测试。Skill 核对触发描述、指令、脚本和实际产物，分清收藏、部署、发现、调用和验证。业务与团队按承办人、输入、交付物、接收方、审批条件和退回理由梳理。
2. 给节点稳定 ID。逐条写出「谁把什么交给谁，何时发生」，区分调用、数据传递、审批和依赖。把来源章节、函数或运行记录记入 spec 的 evidence，注明哪些只是约定、哪些已经实测。冲突或缺证放入 unknowns，并在图注或交付中指出影响。只在关键缺口改变流程时追问。勿从目录顺序推导执行顺序，勿把自测画成独验。
3. 使用脱敏名称。无授权不放入真实路径、账号、企业数据或私有原文。不要为制图执行待分析的外部操作、部署技能或启动额外 Agent。

## 按问题选图

- 全局有哪些组成部分，输入如何汇聚到核心和输出？用 panorama。先对照模板内置的判断和回路，事实不符就换 graph。
- 谁接手哪份成果？用 swimlane，一行一个角色，显式写 connections。避免自动串联并行职责。参见 [交接](assets/examples/atlas-handoff.json)。
- 哪些分支可以并行，失败回到哪一步？用 graph。判断写条件，真实回退用 kind=loop，普通分流无需补回路。参见 [Skill 验证](assets/examples/atlas-skill.json) 和 [织衡积累](assets/examples/atlas-knowledge.json)。

只在视角改变理解时比较两种布局。标题点明范围，节点用短动词或对象名，图标保持克制。字段、容量和旧样例见 [格式参考](references/spec-format.md)。

## 生成与核验

从本目录执行，使用具备依赖的隔离 Python。将示例路径和输出目录替换为当前任务的路径，产物放在中央库外。

```powershell
python -X utf8 scripts/doctor.py
$spec = 'assets/examples/atlas-skill.json'
$out = Join-Path $env:TEMP 'atlas-preview'
python -X utf8 scripts/render_animated_diagram.py --spec $spec --outdir $out --validate-only
python -X utf8 scripts/render_animated_diagram.py --spec $spec --outdir $out --basename diagram --formats png,svg,excalidraw --strict-formats --check
```

基础依赖见 requirements.txt，浏览器另需 requirements-browser.txt 和 Chromium，Windows 可回退到常规安装的 Chrome。doctor 的 ok 仅表示基础依赖；按需核对 capabilities 中 base_ok、browser_ok、publish_ok，SVG 默认路径需要可用浏览器。缺浏览器可显式用 --renderer pillow --icon-engine pillow --formats png,excalidraw，并披露缺少 SVG。缺字体先检查 assets/fonts，罕见字需实看。未授权不全局安装。

省略 style 采用 atlas。旧暗色用 --style default 或 neon，暖纸用 paper。需要交互再加 html，需要演示时间顺序再加 gif 或 mp4，MP4 需要 ffmpeg。--formats 会替换默认清单。

逐条回查来源、节点、箭头方向和条件。要求校验 ok，打开 PNG 和 SVG 核对中英文、换行、线穿节点、箭头、裁切和留白。读回 Excalidraw 的文本与箭头，图标和字体可有差异。先简化措辞和调整布局，再缩小字体。报告输出路径、未决项、降级和实际验证范围。
