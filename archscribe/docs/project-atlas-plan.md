# Project Atlas（暂名）· SKI-1

2026-12-30 · 中央库 archscribe 单份维护。已完成本机改造和样例自测，待 Dot 独验及私人备份。保留现有 ID，未部署、未改预设，未验证新会话发现与自动触发。用于个人项目、Skill、业务和多角色交接，不用于学位论文。

## 来源与范围

[lazypay / Archscribe](https://github.com/lazypay/Archscribe/tree/46ea42cfc6c557ab238867c390bb18320fd36769)，MIT，保留 LICENSE、Tabler、rough.js 和字体 OFL 文件。初始 64/87。固定提交 raw 补齐 Noto Sans SC 常规、粗体的 TTF/WOFF2，仓库内容接口补齐 Excalifont TTF/WOFF2。按上游文件计现有 70/87，17 份旧预览有意未取。原版说明保留供追溯。

## 实测与取舍

- [入口](../SKILL.md) 与 [字段](../references/spec-format.md) 说明事实核对、来源和未知项。保留全景、泳道和自由拓扑。三份 atlas 示例仅存 spec，来源按章节脱敏。交接展示 B 类工程选择 Chat 独验的一条路径，织衡各去向可并行，候选未经批准。
- 同一 Skill 分支图实渲染 atlas、paper、neon。蓝白版本直线和无衬线文字，条件更易辨认，选作默认。暖纸手绘和暗色保留显式入口。修正菱形出线、条件压线、双行分支空间及底边余量。旧 default 仍为暗色。
- Windows / Python 3.13。临时虚拟环境复用已有 Pillow、Playwright，补 svg.path 和 imageio-ffmpeg，编码器仅在该环境 PATH 可用。Playwright 配套 Chromium 缺失，实际使用本机 Chrome。首次重定向环境检查挂起并中止，随后直接检查三个能力项通过。换机需要重新检查依赖。
- 旧单元测试 70 项及独立视觉测试 13 项通过。三例默认 PNG、SVG、Excalidraw 通过 --strict-formats --check。浏览器回读 SVG 三份网页字体均加载，TTF 覆盖样例中英文，非空文本与编辑源一致，箭头按 Skill / 交接 / 织衡为 5 / 5 / 6。PNG 与 SVG 回放存在抗锯齿差异。编辑源为结构读回，未在 Excalidraw 客户端复开，字体及图标可不同。暗色示例另测 HTML、41 帧 GIF 和 MP4，ffmpeg 解码成功。未验证全部动画组合。
- 后续由 Dot 核对图意、复开编辑源并办理备份。宿主部署须另行授权。
