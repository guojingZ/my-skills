# 工具与验证边界

## 使用
`figlib.py` 是保留许可的原库，可把本目录 scripts 加入 Python 搜索路径，然后 `from figlib import Canvas, Box, set_theme`。以具体学术图意组织图元而不是套五个申报书模板。Canvas.check() 是预检查，返回可定位的问题；字体近似与文本分组仍需渲染。

示例（已有 Matplotlib，不自动添依赖）：
```python
import matplotlib
matplotlib.use("Agg")
from cn_plot_style import configure, save_exact
configure()
import matplotlib.pyplot as plt
fig, ax = plt.subplots()
ax.plot([1,2,3], [2,4,5])
ax.set(xlabel="序号", ylabel="测试量")
save_exact(fig, "figure", width_mm=145, height_mm=85)
```
优先在项目指定字体下调用 configure(font_paths=[...])。无合适 CJK 字体时可传现有字体文件；本机字体不打包、不自动下载。缺字警告升级为异常。save_exact 不使用 tight bbox 改变物理尺寸，布局应由绘图方调好。

SVG 实渲示例：
```
python scripts/check_svg_layout.py path/to/figure.svg --width-mm 145 --out path/to/qa --chrome "C:/Program Files/Google/Chrome/Application/chrome.exe"
```
输出彩色原宽、目标宽彩/灰和 JSON。自动文字越界及重叠检测在1200 CSS px参考宽度执行，目标宽度截图供人工检查，不代表该尺寸二次几何检测或纸面验收。仅渲染本人生成或经检查的可信本地SVG；来源不明的外部SVG先查脚本、事件属性和外部引用。本工具不承担通用不可信文件隔离。默认屏幕换算96 CSS px/in，截图不是纸面证明。SVG文字框是浏览器实际边框，允许指定小量相交容差，不把大量重叠自动豁免。对于有意叠字或多行 `tspan` 复核实际渲染；工具只筛查、不能形式化保证全图视觉和专业关系。撤掉相交/跨框线或说明真实必要例外；SVG 不要依赖外链字体或图片。

## 上游来源
- [grant-figures-skill](https://github.com/th3ee-pop/grant-figures-skill/tree/4ddfa20827693bb4ea6d1796e4f3b05f991bfead) / MIT：`scripts/figlib.py` 原文件逐字节保留，SHA256 C4A55B5B4D8BBD86625DFC8C7FDCFF8701F14C6F27B421A98EE0F6756B6467A0，原许可证见 licenses。
- [academic-diagram-skill](https://github.com/plbbl/academic-diagram-skill/tree/501efb0208bf865897079fa05844c249f0736077) / MIT：参考图意/构图分工的思路，未复制图鉴或外部图。
- [academic-figure](https://github.com/HututuWorks/academic-figure/tree/d801c029352f806ec9231fab9935e858f6e8d6ce) / Apache-2.0：参考数据图与验证思路，未复制模板、资料或代码；本 Skill 的字体和实渲脚本独立编写。
- 其他路线 Draw.io、自动流程图可选，不是默认；坐标/连线校验通过不保证条件分支的业务语义。已测试的项目小样留在项目/隔离实验环境，不随 Skill 分发。
