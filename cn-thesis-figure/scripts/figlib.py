# -*- coding: utf-8 -*-
"""grant-figures 绘图基础库：手写 SVG 的中文示意图图元、实测排版、主题配色与自动检查。

内容
    Box 几何；中西文分字体实测排版（中文宋体、西文与数字 Times New Roman）；由框坐标计算的连线；
    tag 标签、圆柱、文档形、线性图标、空心序号、空心菱形；主题配色 set_theme；自动检查
    （文字越界、文字重叠、线压字、箭头过短）。画风规范见 ../reference/style.md。

用法
    把本目录的 figlib.py / export.py / make_figs.py 复制到图目录，一图一脚本：
        from figlib import *
        set_theme(preset="墨绿")          # 可选：切换主题，须写在 import 之后
    Pillow 用于实测字宽，可选；缺字体或缺 Pillow 时退回近似字宽并打印一次提示，不会中断。
    不需要设置任何环境变量。"""
import colorsys, math, os, sys
from fnmatch import fnmatch
from functools import lru_cache
from xml.sax.saxutils import escape

try:
    from PIL import ImageFont
except Exception:  # noqa: 缺 Pillow 时走近似字宽
    ImageFont = None

# ================= 字体 =================
# SVG 里写的字体栈：宋体系在前。导出时 export.py 会把整条栈替换为本机实际探测到的字体族名
# （cairosvg 只取栈里第一个字体，不做逐字回退）。
FONT = "'Songti SC','STSong','SimSun','Noto Serif CJK SC','Source Han Serif SC',serif"
LATIN = "'Times New Roman','Times','Liberation Serif','Noto Serif',serif"

# 量字宽用的字体（只用于排版实测，不嵌入 SVG）。按平台在下列目录里递归查找。
_SEARCH_DIRS = {
    "darwin": ["/System/Library/Fonts", "/System/Library/Fonts/Supplemental", "/Library/Fonts", "~/Library/Fonts"],
    "linux": ["/usr/share/fonts", "/usr/local/share/fonts", "~/.fonts", "~/.local/share/fonts"],
    "win32": ["C:\\Windows\\Fonts", "~\\AppData\\Local\\Microsoft\\Windows\\Fonts"],
}
# 候选顺序：(文件名通配（不分大小写）, 首选字体族名)。同一候选里按族名顺序取第一个找得到的。
_CJK_CAND = [
    (("Songti.ttc",), ("Songti SC",)),
    (("STSong*", "华文宋体*"), ("STSong",)),
    (("simsun.ttc", "simsun*.ttf"), ("SimSun",)),
    (("NotoSerifCJK*.ttc", "NotoSerifCJK*.otf", "NotoSerifSC*.otf", "NotoSerifSC*.ttf"),
     ("Noto Serif CJK SC", "Noto Serif SC")),
    (("SourceHanSerif*",), ("Source Han Serif SC", "Source Han Serif CN", "Source Han Serif")),
]
_LAT_CAND = [
    (("Times New Roman*.ttf", "Times.ttc", "times*.ttf"), ("Times New Roman", "Times")),
    (("LiberationSerif-*.ttf",), ("Liberation Serif",)),
    (("NotoSerif-*.ttf", "NotoSerif-*.otf"), ("Noto Serif",)),
]
_REGULAR = ("Regular", "Roman", "Book", "Normal")
_BOLD = ("Bold",)

# 近似字宽（找不到字体或没装 Pillow 时）：中文 1.0 em、ASCII 0.5 em、粗体 ×1.04
_APPROX_CJK, _APPROX_LAT, _APPROX_BOLD = 1.0, 0.5, 1.04
_state = {"dirs": None, "cjk": None, "latin": None, "warned": False}


def configure_fonts(dirs=None, cjk=None, latin=None):
    """改变量字宽所用字体（一般不需要调用，默认自动探测）。
    dirs：替换搜索目录列表（传 [] 相当于"找不到任何字体"，可用来检验近似字宽）；
    cjk / latin：直接指定字体文件，写 (常规, 粗体)，每项可为路径或 (路径, ttc 序号)；只给一个则常规粗体共用。
    不带参数调用即恢复自动探测。"""
    _state.update(dirs=None if dirs is None else list(dirs), cjk=cjk, latin=latin, warned=False)
    _detect.cache_clear()
    _font.cache_clear()


def _dirs():
    if _state["dirs"] is not None:
        return _state["dirs"]
    key = "win32" if sys.platform.startswith("win") else ("darwin" if sys.platform == "darwin" else "linux")
    return _SEARCH_DIRS[key]


def _all_font_files():
    seen, out = set(), []
    for d in _dirs():
        d = os.path.expanduser(d)
        if not os.path.isdir(d):
            continue
        for root, _, files in os.walk(d):
            for f in files:
                if f.lower().endswith((".ttf", ".ttc", ".otf")):
                    p = os.path.realpath(os.path.join(root, f))
                    if p not in seen:
                        seen.add(p)
                        out.append(p)
    return out


def _faces(path):
    """列出字体文件里的全部字形：[(族名, 样式名, 序号)]。"""
    out = []
    n = 64 if path.lower().endswith(".ttc") else 1
    for i in range(n):
        try:
            fam, sty = ImageFont.truetype(path, 12, index=i).getname()
        except Exception:
            break
        out.append((fam or "", sty or "", i))
    return out


def _pick(cands, files):
    """按候选顺序找 (族名, 常规(路径,序号), 粗体(路径,序号))；找不到返回 None。无粗体时常规兼作粗体。"""
    for pats, fams in cands:
        hits = [p for p in files if any(fnmatch(os.path.basename(p).lower(), q.lower()) for q in pats)]
        if not hits:
            continue
        faces = [(fam, sty, p, i) for p in sorted(hits) for fam, sty, i in _faces(p)]
        for want in fams:
            same = [x for x in faces if x[0] == want]
            reg = next((x for s in _REGULAR for x in same if x[1] == s), None)
            if reg is None:
                continue
            bold = next((x for s in _BOLD for x in same if x[1] == s), reg)
            return want, (reg[2], reg[3]), (bold[2], bold[3])
    return None


def _norm(spec):
    """把 configure_fonts 的手动指定统一成 (族名, 常规, 粗体)。"""
    if isinstance(spec, str) or (isinstance(spec, tuple) and len(spec) == 2 and isinstance(spec[1], int)):
        spec = (spec, spec)
    reg, bold = [(s, 0) if isinstance(s, str) else tuple(s) for s in spec]
    fam = ImageFont.truetype(reg[0], 12, index=reg[1]).getname()[0]
    return fam, reg, bold


@lru_cache(None)
def _detect():
    """探测量字宽字体。返回 {"cjk": (族名, 常规, 粗体) 或 None, "latin": 同上}。"""
    if ImageFont is None:
        return {"cjk": None, "latin": None}
    files, res = None, {}
    for key, cands in (("cjk", _CJK_CAND), ("latin", _LAT_CAND)):
        if _state[key]:
            res[key] = _norm(_state[key])
            continue
        if files is None:
            files = _all_font_files()
        res[key] = _pick(cands, files)
    return res


def detected_fonts():
    """本机量字宽实际用到的字体族名：{"cjk": 族名或 None, "latin": 族名或 None}。export.py 用它替换字体栈。"""
    d = _detect()
    return {"cjk": d["cjk"][0] if d["cjk"] else None, "latin": d["latin"][0] if d["latin"] else None}


def _warn_once():
    if _state["warned"]:
        return
    _state["warned"] = True
    d = _detect()
    if ImageFont is None:
        why = "未安装 Pillow，无法实测字宽"
    else:
        miss = [n for n, k in (("中文宋体（Songti / STSong / SimSun / Noto Serif CJK / Source Han Serif）", "cjk"),
                               ("西文衬线（Times New Roman / Liberation Serif / Noto Serif）", "latin")) if not d[k]]
        why = "找不到" + "、".join(miss)
    print(f"[figlib] 提示：{why}，改用近似字宽（中文 1.0 em、西文 0.5 em、粗体 ×1.04），"
          f"排版可能略松或略紧，自动检查照常进行。建议安装 Pillow（pip install pillow）与上述字体，"
          f"例如 Linux 装 fonts-noto-cjk 与 fonts-liberation。", file=sys.stderr)


@lru_cache(None)
def _font(size, bold, latin):
    """返回量字宽用的 PIL 字体对象；找不到时返回 None（改走近似字宽）。"""
    d = _detect()["latin" if latin else "cjk"]
    if d is None:
        _warn_once()
        return None
    path, idx = d[2] if bold else d[1]
    return ImageFont.truetype(path, int(size * 8), index=idx)


def _is_lat(ch):
    return ch.isascii() or ch in "′"


def runs(s):
    """把字符串切成 (片段, 是否西文) 序列；空格随西文片段。"""
    out = []
    for ch in s:
        lat = _is_lat(ch)
        if out and out[-1][1] == lat:
            out[-1][0] += ch
        else:
            out.append([ch, lat])
    return [(a, b) for a, b in out]


def _run_w(r, lat, size, bold):
    f = _font(size, bold, lat)
    if f is not None:
        return f.getlength(r) / 8
    return len(r) * size * (_APPROX_LAT if lat else _APPROX_CJK) * (_APPROX_BOLD if bold else 1.0)


def tw(s, size, bold=False):
    """字符串实测宽度（px）。"""
    return sum(_run_w(r, lat, size, bold) for r, lat in runs(s))


_CLOSE = "，。、；：」』）》？！,.;:)%"
_OPEN = "「『（《("


def wrap(s, width, size, bold=False):
    """按实测宽度折行；行首不放闭合标点、行尾不放开括号、不拆开连续西文数字。"""
    out, cur = [], ""
    for ch in s:
        if cur and tw(cur + ch, size, bold) > width:
            nxt = ""
            if ch in _CLOSE:
                nxt, cur = cur[-1], cur[:-1]
            elif cur[-1] in _OPEN:
                nxt, cur = cur[-1], cur[:-1]
            elif ch.isascii() and ch != " " and cur[-1].isascii() and cur[-1] != " ":
                k = len(cur)
                while k > 0 and cur[k - 1].isascii() and cur[k - 1] != " ":
                    k -= 1
                if k > 0:
                    nxt, cur = cur[k:], cur[:k]
            out.append(cur.rstrip())
            cur = (nxt + ch).lstrip()
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


# 字号档：标题 24；正文 20 / 18 / 17；标签 15
FT, F1, F2, F3, F4 = 24, 20, 18, 17, 15

# ================= 配色 =================
# 中性色（不随主题变化）
EDGE = "#4D4D4D"    # 框边、主箭头
INK = "#262626"     # 正文
SUB = "#5E5E5E"     # 次级文字
GREY = "#9A9A9A"
WHITE = "#FFFFFF"

# 主题色（set_theme 会改写）。以下为默认主题「科技蓝」的取值。
NAVY = "#34506F"    # 深色：标题字、序号字、深色块
BLUEA = "#5B7DA8"   # 强调色（= 主色）：次级箭头、tag 边、图形
BLUEF = "#DCE4EE"   # 浅填充：编号列、阶段色块、tag
BAND = "#F0F4F8"    # 更浅：阶段背景带
PALE2 = "#F5F8FB"   # 极浅：子模块内的示意底
MIDB = "#9DB2CA"    # 中间色：图形细部
LINE = "#C8D2DD"    # 细分隔线
# 组色：只在环节内部的具体元素中使用的低饱和色，每组 (描边, 浅填充, 文字)
G0 = ("#8F7F99", "#F1EDF3", "#665670")   # 灰紫
G1 = ("#72978A", "#EAF1EE", "#4B6F62")   # 灰绿
G2 = ("#B08A6C", "#F5EDE6", "#85603F")   # 浅陶土
G3 = ("#8A9468", "#F0F2E9", "#5F6844")   # 橄榄（richness=2 时进入 GRP）
G4 = ("#A07A8C", "#F4ECF0", "#74505F")   # 灰玫（richness=2 时进入 GRP）
GRP = [G0, G1, G2]
GNAME = ["无反馈组", "即时反馈组", "自适应反馈组"]   # 默认组名，可用 set_groups() 改
# 五级色阶（由浅到深），用于事件、类别等有序小色块：(填充, 描边, 文字)
SHADE = [(WHITE, BLUEA, NAVY), (BLUEF, BLUEA, NAVY), ("#AFC1D6", "#AFC1D6", NAVY),
         (BLUEA, BLUEA, WHITE), (NAVY, NAVY, WHITE)]
# 色阶标签 → 色阶（chip() 按标签取色）；可用 set_events() 改
EVT = dict(zip(["计划", "监控", "评价", "调节", "反思"], SHADE))

_DEFAULT_PRIMARY = "#5B7DA8"
PRESETS = {   # 名称: (主色, 推荐 richness)
    "科技蓝": ("#5B7DA8", 1),
    "墨绿": ("#4F7565", 1),
    "赭石": ("#96684A", 1),
    "绛紫": ("#765C80", 1),
    "石墨": ("#606873", 0),
}
_DEFAULT_COLORS = dict(NAVY=NAVY, BLUEA=BLUEA, BLUEF=BLUEF, BAND=BAND, PALE2=PALE2, MIDB=MIDB, LINE=LINE,
                       G0=G0, G1=G1, G2=G2, G3=G3, G4=G4, EVT3="#AFC1D6")
_THEMED = ("NAVY", "BLUEA", "BLUEF", "BAND", "PALE2", "MIDB", "LINE", "G0", "G1", "G2", "G3", "G4",
           "GRP", "GNAME", "SHADE", "EVT")
_S_MAX = 0.45            # 组色饱和度（HSL）上限
# 组色相对主色的色相偏移（度）与 (描边, 填充, 文字) 各自的 (S, L)；前三组由默认常量反推
_GRP_SPEC = [(63.4, [(0.113, 0.549), (0.20, 0.941), (0.131, 0.388)]),
             (-55.0, [(0.151, 0.520), (0.20, 0.931), (0.194, 0.365)]),
             (173.0, [(0.301, 0.557), (0.429, 0.931), (0.357, 0.384)]),
             (-110.0, [(0.151, 0.520), (0.20, 0.931), (0.194, 0.365)]),
             (118.0, [(0.151, 0.549), (0.20, 0.941), (0.194, 0.388)])]
# richness=0 的单色组：主色色相、低饱和，只靠明度拉开 (描边 L, 填充 L, 文字 L)
_MONO_L = [(0.66, 0.95, 0.42), (0.52, 0.91, 0.33), (0.40, 0.87, 0.25), (0.58, 0.93, 0.36), (0.46, 0.89, 0.29)]


def _hex2hsl(c):
    c = c.strip().lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    if len(c) != 6:
        raise ValueError(f"颜色须为 #RRGGBB：{c}")
    r, g, b = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360, s, l


def _hsl2hex(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return "#" + "".join(f"{round(v * 255):02X}" for v in (r, g, b))


def _derive(primary, richness):
    """由主色与丰富度推导整套主题色。默认主色 + richness=1 时直接返回默认常量。"""
    if primary == _DEFAULT_PRIMARY and richness == 1:
        return dict(_DEFAULT_COLORS)
    h, s, _ = _hex2hsl(primary)
    cap = lambda v: min(v, _S_MAX)
    c = dict(
        NAVY=_hsl2hex(h, cap(s * 0.90), 0.32),      # 降低明度、略降饱和度
        BLUEA=primary,                              # 强调色 = 主色
        BLUEF=_hsl2hex(h, cap(s * 0.80), 0.90),     # 高明度、低饱和
        BAND=_hsl2hex(h, cap(s * 0.80), 0.955),     # 更浅
        PALE2=_hsl2hex(h, cap(s * 0.80), 0.972),
        MIDB=_hsl2hex(h, cap(s * 0.90), 0.70),
        LINE=_hsl2hex(h, cap(s * 0.65), 0.82),
        EVT3=_hsl2hex(h, cap(s * 0.95), 0.76),
    )
    for k, (dh, sl) in enumerate(_GRP_SPEC):
        if richness == 0:
            gs = min(s * 0.6, 0.18)
            c[f"G{k}"] = tuple(_hsl2hex(h, gs, L) for L in _MONO_L[k])
        else:
            boost = 1.3 if richness == 2 else 1.0
            c[f"G{k}"] = tuple(_hsl2hex(h + dh, cap(S * boost), L) for S, L in sl)
    return c


class _Theme:
    """只读视图：T.navy / T.accent / T.fill / T.band / T.grp / T.gname … 总是返回当前主题色。"""
    _MAP = dict(navy="NAVY", accent="BLUEA", fill="BLUEF", band="BAND", pale="PALE2", mid="MIDB", line="LINE",
                grp="GRP", gname="GNAME", shade="SHADE", evt="EVT", edge="EDGE", ink="INK", sub="SUB",
                grey="GREY", white="WHITE")

    def __getattr__(self, k):
        if k in self._MAP:
            return globals()[self._MAP[k]]
        if k in THEME:
            return THEME[k]
        raise AttributeError(k)

    def __repr__(self):
        return (f"Theme(primary={THEME['primary']}, richness={THEME['richness']}, preset={THEME['preset']}, "
                f"navy={NAVY}, accent={BLUEA}, fill={BLUEF}, band={BAND})")


T = _Theme()
THEME = {"primary": _DEFAULT_PRIMARY, "richness": 1, "preset": "科技蓝"}


def _publish(frame_globals):
    """把主题相关的名字同步到调用方模块（它们是经 from figlib import * 复制过去的）。"""
    if frame_globals is None or frame_globals is globals():
        return
    for k in _THEMED:
        if k in frame_globals:
            frame_globals[k] = globals()[k]


def set_theme(primary=None, richness=None, preset=None):
    """切换主题。须在 `from figlib import *` 之后调用；会同时刷新调用方模块里导入的同名颜色常量。

    primary  主色（#RRGGBB），默认 #5B7DA8；给了 preset 时以预设主色为准。
    richness 丰富度：0 单色（组色也取主色色相、只靠明度区分）；1 默认；2 组色饱和度 ×1.3 并启用第 4、5 组色。
             不给时取预设的推荐值，没有预设则为 1。组色饱和度（HSL）上限 0.45。
    preset   预设名：科技蓝（默认）、墨绿、赭石、绛紫、石墨。
    不带参数调用即恢复默认主题。返回主题视图 T。"""
    global NAVY, BLUEA, BLUEF, BAND, PALE2, MIDB, LINE, G0, G1, G2, G3, G4, GRP, SHADE, EVT
    if preset is not None:
        if preset not in PRESETS:
            raise ValueError(f"未知预设「{preset}」；可选：{'、'.join(PRESETS)}")
        primary, rec = PRESETS[preset]
        richness = rec if richness is None else richness
    primary = "#" + (primary or _DEFAULT_PRIMARY).strip().lstrip("#").upper()
    richness = 1 if richness is None else int(richness)
    if richness not in (0, 1, 2):
        raise ValueError("richness 只能取 0、1、2")
    _hex2hsl(primary)   # 校验格式
    c = _derive(primary, richness)
    NAVY, BLUEA, BLUEF, BAND, PALE2, MIDB, LINE = (c[k] for k in ("NAVY", "BLUEA", "BLUEF", "BAND", "PALE2", "MIDB", "LINE"))
    G0, G1, G2, G3, G4 = (c[f"G{k}"] for k in range(5))
    GRP = [G0, G1, G2, G3, G4] if richness == 2 else [G0, G1, G2]
    SHADE = [(WHITE, BLUEA, NAVY), (BLUEF, BLUEA, NAVY), (c["EVT3"], c["EVT3"], NAVY),
             (BLUEA, BLUEA, WHITE), (NAVY, NAVY, WHITE)]
    EVT = dict(zip(list(EVT.keys()), SHADE))
    THEME.update(primary=primary, richness=richness,
                 preset=preset or next((n for n, (p, r) in PRESETS.items() if p == primary and r == richness), None))
    _publish(sys._getframe(1).f_globals)
    return T


def set_groups(names):
    """改组名（默认 无反馈组 / 即时反馈组 / 自适应反馈组）。组数超过当前组色数时先 set_theme(richness=2)。"""
    global GNAME
    names = list(names)
    if len(names) > len(GRP):
        raise ValueError(f"组数 {len(names)} 超过当前可用组色 {len(GRP)} 种；需要 4–5 组时先调用 set_theme(richness=2)")
    GNAME = names
    _publish(sys._getframe(1).f_globals)


def set_events(labels):
    """改色阶标签（默认 计划 / 监控 / 评价 / 调节 / 反思），最多五个，按由浅到深对应 SHADE。"""
    global EVT
    labels = list(labels)
    if len(labels) > len(SHADE):
        raise ValueError(f"最多 {len(SHADE)} 个色阶标签")
    EVT = dict(zip(labels, SHADE))
    _publish(sys._getframe(1).f_globals)


SW_BOX = 2.0
SW_SUB = 1.8
SW_ARROW = 2.4
HEAD = 13
MIN_VIS = 14        # 箭头末段除去箭头头之后至少可见的直线长度


class _Auto:
    """缺省参数哨兵：调用时取当前主题色（使 set_theme 对库函数的默认颜色也生效）。"""
    def __repr__(self):
        return "<主题色>"


_AUTO = _Auto()


def _th(v, name):
    return globals()[name] if v is _AUTO else v


class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = float(x), float(y), float(w), float(h)

    l = property(lambda s: s.x)
    r = property(lambda s: s.x + s.w)
    t = property(lambda s: s.y)
    b = property(lambda s: s.y + s.h)
    cx = property(lambda s: s.x + s.w / 2)
    cy = property(lambda s: s.y + s.h / 2)

    def inset(self, dx, dy=None):
        dy = dx if dy is None else dy
        return Box(self.x + dx, self.y + dy, self.w - 2 * dx, self.h - 2 * dy)

    def pt(self, side, f=0.5):
        if side == "l":
            return (self.l, self.t + self.h * f)
        if side == "r":
            return (self.r, self.t + self.h * f)
        if side == "t":
            return (self.l + self.w * f, self.t)
        if side == "b":
            return (self.l + self.w * f, self.b)
        raise ValueError(side)

    def __repr__(self):
        return f"Box({self.x:.0f},{self.y:.0f},{self.w:.0f},{self.h:.0f})"


def L(s, size=F3, bold=False, fill=INK):
    return (s, size, bold, fill)


class Canvas:
    def __init__(self, name):
        self.name = name
        self.el = []
        self.texts = []
        self.segs = []
        self.errs = []
        self.boxes = []   # 需要检查文字是否越界的容器

    def add(self, s):
        self.el.append(s)

    # ---------- 基本图元 ----------
    def rect(self, b, fill=WHITE, stroke=EDGE, sw=SW_BOX, rx=0, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        st = f'stroke="{stroke}" stroke-width="{sw}"' if stroke else 'stroke="none"'
        self.add(f'<rect x="{b.x:.1f}" y="{b.y:.1f}" width="{b.w:.1f}" height="{b.h:.1f}" rx="{rx}" fill="{fill}" {st}{d}/>')

    def line(self, x0, y0, x1, y1, stroke=_AUTO, sw=1.2, dash=None, check=False, cap="butt"):
        stroke = _th(stroke, "LINE")
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="{cap}"{d}/>')
        if check:
            self.segs.append(((x0, y0), (x1, y1)))

    def path(self, d, fill="none", stroke=EDGE, sw=SW_SUB, dash=None, extra=""):
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        st = f'stroke="{stroke}" stroke-width="{sw}"' if stroke else 'stroke="none"'
        self.add(f'<path d="{d}" fill="{fill}" {st} stroke-linejoin="round"{ds}{extra}/>')

    def circle(self, cx, cy, r, fill=_AUTO, stroke="none", sw=1.4):
        fill = _th(fill, "NAVY")
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=F3, fill=INK, bold=False, anchor="start", within=None, check=True, italic=False):
        w = tw(s, size, bold)
        x0 = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
        bb = (x0, y - 0.88 * size, x0 + w, y + 0.12 * size, s)
        if check:
            self.texts.append(bb)
        if within is not None:
            if bb[0] < within.l - 0.5 or bb[2] > within.r + 0.5 or bb[1] < within.t - 0.5 or bb[3] > within.b + 0.5:
                self.errs.append(f"溢出: 「{s}」 bbox={tuple(round(v) for v in bb[:4])} 容器={within}")
        bw = ' font-weight="bold"' if bold else ""
        it = ' font-style="italic"' if italic else ""
        inner = "".join(f'<tspan font-family="{LATIN}">{escape(r)}</tspan>' if lat else escape(r) for r, lat in runs(s))
        self.add(f'<text x="{x0:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}"{bw}{it} xml:space="preserve">{inner}</text>')
        return bb

    def ctext(self, cx, cy, s, size=F3, fill=INK, bold=False, within=None, check=True):
        """以 (cx, cy) 为视觉中心放单行字。"""
        return self.text(cx, cy + 0.36 * size, s, size, fill, bold, "middle", within, check)

    def vtext(self, cx, cy, s, size=F3, fill=INK, bold=False, lh=1.18, bg=None, check=True):
        """竖排：逐字居中堆叠。check=False 用于压在通道线上、自带白底的沿线竖排标签。"""
        n = len(s)
        step = size * lh
        y0 = cy - step * n / 2
        if bg:
            self.rect(Box(cx - size / 2 - 3, y0 - 3, size + 6, step * n + 6), fill=bg, stroke=None)
        for k, ch in enumerate(s):
            self.ctext(cx, y0 + step * (k + 0.5), ch, size, fill, bold, check=check)
        return Box(cx - size / 2, y0, size, step * n)

    # ---------- 多行文字块 ----------
    @staticmethod
    def block_size(lines, gap=0.42):
        w = max(tw(s, z, b) for s, z, b, _ in lines)
        h = sum(z for _, z, _, _ in lines) + sum(gap * lines[i + 1][1] for i in range(len(lines) - 1))
        return w, h

    def block(self, lines, x, cy, anchor="start", within=None, gap=0.42):
        w, h = self.block_size(lines, gap)
        y = cy - h / 2
        for i, (s, z, b, f) in enumerate(lines):
            if i:
                y += gap * z
            self.text(x, y + 0.88 * z, s, z, f, b, anchor, within)
            y += z
        return w, h

    # ---------- tag 标签 ----------
    @staticmethod
    def tag_size(s, size=F4, bold=False, padx=9, h=None):
        return tw(s, size, bold) + 2 * padx, (h or size + 11)

    def tag(self, x, cy, s, size=F4, fill=_AUTO, stroke=_AUTO, color=_AUTO, bold=False, anchor="start",
            padx=9, h=None, sw=1.3, dash=None, rx=4):
        fill, stroke, color = _th(fill, "BLUEF"), _th(stroke, "BLUEA"), _th(color, "NAVY")
        w, hh = self.tag_size(s, size, bold, padx, h)
        x0 = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
        b = Box(x0, cy - hh / 2, w, hh)
        self.rect(b, fill=fill, stroke=stroke, sw=sw, rx=rx, dash=dash)
        self.ctext(b.cx, b.cy, s, size, color, bold, within=b)
        return b

    def edge_tag(self, box, s, size=F4, x=None, fill=_AUTO, color=WHITE, bold=True):
        """贴在子模块上边缘左侧的小标签（压在边框上）。"""
        fill = _th(fill, "BLUEA")
        x0 = box.l + 10 if x is None else x
        return self.tag(x0, box.t, s, size, fill=fill, stroke=fill, color=color, bold=bold, padx=8, h=size + 9, rx=3)

    def tags_row(self, x, cy, items, gap=8, **kw):
        out = []
        for s in items:
            b = self.tag(x, cy, s, **kw)
            out.append(b)
            x = b.r + gap
        return out

    @staticmethod
    def tags_width(items, gap=8, size=F4, bold=False, padx=9):
        return sum(tw(s, size, bold) + 2 * padx for s in items) + gap * (len(items) - 1)

    # ---------- 形状 ----------
    def cylinder(self, b, fill=WHITE, stroke=EDGE, sw=SW_SUB, ry=None):
        ry = ry or min(12, b.h * 0.14)
        x0, x1, t, bt, cx = b.l, b.r, b.t + ry, b.b - ry, b.cx
        rx = b.w / 2
        self.path(f"M{x0:.1f},{t:.1f} L{x0:.1f},{bt:.1f} A{rx:.1f},{ry:.1f} 0 0 0 {x1:.1f},{bt:.1f} L{x1:.1f},{t:.1f}",
                  fill=fill, stroke=stroke, sw=sw)
        self.add(f'<ellipse cx="{cx:.1f}" cy="{t:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
        return Box(b.l, t + ry, b.w, bt - t - ry)   # 可写字区域

    def docshape(self, b, fill=WHITE, stroke=EDGE, sw=SW_SUB, fold=14):
        self.path(f"M{b.l:.1f},{b.t:.1f} L{b.r - fold:.1f},{b.t:.1f} L{b.r:.1f},{b.t + fold:.1f} L{b.r:.1f},{b.b:.1f} "
                  f"L{b.l:.1f},{b.b:.1f} Z", fill=fill, stroke=stroke, sw=sw)
        self.path(f"M{b.r - fold:.1f},{b.t:.1f} L{b.r - fold:.1f},{b.t + fold:.1f} L{b.r:.1f},{b.t + fold:.1f}",
                  stroke=stroke, sw=sw * 0.8)

    # ---------- 图标 ----------
    def icon(self, name, cx, cy, size=36, color=_AUTO, sw=1.9):
        color = _th(color, "NAVY")
        k = size / 48.0
        body = ICONS[name]
        self.add(f'<g transform="translate({cx - size / 2:.1f},{cy - size / 2:.1f}) scale({k:.4f})" fill="none" '
                 f'stroke="{color}" stroke-width="{sw / k:.2f}" stroke-linecap="round" stroke-linejoin="round">{body}</g>')

    def badge(self, cx, cy, n, r=15, size=F2, color=_AUTO, fill=WHITE):
        """序号：空心圆内数字。"""
        color = _th(color, "BLUEA")
        self.circle(cx, cy, r, fill=fill, stroke=color, sw=1.8)
        self.ctext(cx, cy, str(n), size, NAVY, True)

    def icon_text(self, box, icon, lines, isize=36, gap=12, align="center", pad=12, color=_AUTO, lgap=0.42):
        color = _th(color, "NAVY")
        bw, bh = self.block_size(lines, lgap)
        gw = isize + gap + bw
        x0 = box.cx - gw / 2 if align == "center" else box.l + pad
        self.icon(icon, x0 + isize / 2, box.cy, isize, color)
        self.block(lines, x0 + isize + gap, box.cy, within=box.inset(3, 2), gap=lgap)
        return x0, gw

    @staticmethod
    def icon_text_w(lines, isize=36, gap=12, lgap=0.42):
        return isize + gap + Canvas.block_size(lines, lgap)[0]

    # ---------- 箭头 ----------
    def arrow(self, pts, color=EDGE, sw=SW_ARROW, dash=None, head=HEAD, minvis=MIN_VIS, check=True):
        pts = [tuple(map(float, p)) for p in pts]
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        Ln = math.hypot(xb - xa, yb - ya)
        if Ln - head < minvis - 0.5:
            self.errs.append(f"箭头过短: 末段 {Ln:.1f}px (可见 {Ln - head:.1f}) at {pts[-2]}->{pts[-1]}")
        ux, uy = (xb - xa) / Ln, (yb - ya) / Ln
        body = pts[:-1] + [(xb - ux * (head - 1), yb - uy * (head - 1))]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in body)
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linejoin="miter"{ds}/>')
        self._head(xb, yb, ux, uy, head, color)
        if check:
            for i in range(len(pts) - 1):
                self.segs.append((pts[i], pts[i + 1]))

    def _head(self, xb, yb, ux, uy, head, color):
        hw = head * 0.40
        px, py = -uy, ux
        bx, by = xb - ux * head, yb - uy * head
        self.add(f'<path d="M{xb:.1f},{yb:.1f} L{bx + px * hw:.1f},{by + py * hw:.1f} L{bx - px * hw:.1f},{by - py * hw:.1f} Z" fill="{color}"/>')

    def line_label(self, x, y, s, size=F4, fill=_AUTO, bold=False, bg=WHITE, padx=5):
        """沿线标签：白底遮线，(x, y) 为标签视觉中心。"""
        fill = _th(fill, "NAVY")
        w = tw(s, size, bold)
        self.rect(Box(x - w / 2 - padx, y - size / 2 - 4, w + 2 * padx, size + 8), fill=bg, stroke=None)
        self.ctext(x, y, s, size, fill, bold, check=False)
        return Box(x - w / 2 - padx, y - size / 2 - 4, w + 2 * padx, size + 8)

    # ---------- 输出与检查 ----------
    def svg(self, W, H):
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">\n'
                f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>\n' + "\n".join(self.el) + "\n</svg>\n")

    def check(self):
        errs = list(self.errs)
        T = self.texts
        for i in range(len(T)):
            for j in range(i + 1, len(T)):
                a, b = T[i], T[j]
                if a[0] < b[2] - 1 and b[0] < a[2] - 1 and a[1] < b[3] - 1 and b[1] < a[3] - 1:
                    errs.append(f"文字重叠: 「{a[4]}」 × 「{b[4]}」")
        for (p, q) in self.segs:
            for t in T:
                if _seg_hits(p, q, t, pad=2):
                    errs.append(f"线压字: {tuple(round(v) for v in p)}->{tuple(round(v) for v in q)} × 「{t[4]}」")
        print(f"[{self.name}] 检查: {len(errs)} 个问题")
        for e in errs:
            print("   ", e)
        return errs


def _seg_hits(p, q, t, pad=2):
    x0, y0, x1, y1 = t[0] - pad, t[1] - pad, t[2] + pad, t[3] + pad
    n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) / 2) + 2
    for k in range(n + 1):
        x = p[0] + (q[0] - p[0]) * k / n
        y = p[1] + (q[1] - p[1]) * k / n
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


# ================= 线性图标（48×48 网格） =================
ICONS = {
    "search": '<circle cx="20" cy="20" r="13"/><path d="M29.5,29.5 L42,42"/>',
    "person": '<circle cx="24" cy="14" r="9"/><path d="M7,45 C7,32.5 14,26.5 24,26.5 C34,26.5 41,32.5 41,45"/>',
    "people": '<circle cx="15" cy="17" r="6.5"/><circle cx="33" cy="17" r="6.5"/><path d="M3,40 C3,31 8,27 15,27 C22,27 27,31 27,40"/><path d="M26,28.5 C28,27.5 30.5,27 33,27 C40,27 45,31 45,40"/>',
    "chat": '<path d="M10,8 H38 A5,5 0 0 1 43,13 V31 A5,5 0 0 1 38,36 H22 L11,44 V36 H10 A5,5 0 0 1 5,31 V13 A5,5 0 0 1 10,8 Z"/><path d="M13,17 H35"/><path d="M13,26 H27"/>',
    "doc": '<path d="M12,4 H30 L40,14 V42 A2,2 0 0 1 38,44 H12 A2,2 0 0 1 10,42 V 6 A2,2 0 0 1 12,4 Z"/><path d="M30,4 V14 H40"/><path d="M17,23 H33 M17,30 H33 M17,37 H27"/>',
    "db": '<ellipse cx="24" cy="11" rx="15" ry="6"/><path d="M9,11 V37 C9,40.3 15.7,43 24,43 C32.3,43 39,40.3 39,37 V11"/><path d="M9,20 C9,23.3 15.7,26 24,26 C32.3,26 39,23.3 39,20"/><path d="M9,29 C9,32.3 15.7,35 24,35 C32.3,35 39,32.3 39,29"/>',
    "rubric": '<path d="M18,8 H12 A3,3 0 0 0 9,11 V40 A3,3 0 0 0 12,43 H36 A3,3 0 0 0 39,40 V11 A3,3 0 0 0 36,8 H30"/><rect x="18" y="4" width="12" height="8" rx="1.5"/><path d="M14,21 L17,24 L23,17"/><path d="M27,21 H34"/><path d="M14,33 L17,36 L23,29"/><path d="M27,33 H34"/>',
    "noai": '<rect x="15" y="15" width="18" height="18" rx="2"/><path d="M19,15 V10 M29,15 V10 M19,33 V38 M29,33 V38 M15,19 H10 M15,29 H10 M33,19 H38 M33,29 H38"/><circle cx="24" cy="24" r="21"/><path d="M9.2,38.8 L38.8,9.2"/>',
    "chip": '<rect x="13" y="13" width="22" height="22" rx="2"/><rect x="20" y="20" width="8" height="8" rx="1"/><path d="M18,13 V 6 M30,13 V 6 M18,35 V42 M30,35 V42 M13,18 H6 M13,30 H6 M35,18 H42 M35,30 H42"/>',
    "monitor": '<rect x="4" y="7" width="40" height="27" rx="2"/><path d="M17,42 H31 M24,34 V42"/><path d="M11,16 H25 M11,23 H21"/><circle cx="34" cy="20" r="4"/>',
    "clock": '<circle cx="24" cy="24" r="18"/><path d="M24,12 V24 L32,30"/>',
    "flag": '<path d="M12,44 V 6"/><path d="M12,8 H38 L32,18 L38,28 H12"/>',
    "shield": '<path d="M24,5 L40,11 V23 C40,33 33,40 24,43 C15,40 8,33 8,23 V11 Z"/><path d="M17,24 L22,29 L31,19"/>',
    "book": '<path d="M24,12 C19,8 11,8 5,9 V39 C11,38 19,38 24,42 C29,38 37,38 43,39 V9 C37,8 29,8 24,12 Z"/><path d="M24,12 V42"/>',
    "gear": '<circle cx="24" cy="24" r="7"/><path d="M24,4 V10 M24,38 V44 M4,24 H10 M38,24 H44 M9.9,9.9 L14.1,14.1 M33.9,33.9 L38.1,38.1 M9.9,38.1 L14.1,33.9 M33.9,14.1 L38.1,9.9"/><circle cx="24" cy="24" r="14"/>',
    "lock": '<rect x="10" y="21" width="28" height="22" rx="2"/><path d="M16,21 V14 A8,8 0 0 1 32,14 V21"/><path d="M24,29 V35"/>',
    "robot": '<rect x="9" y="14" width="30" height="24" rx="3"/><path d="M24,14 V 7"/><circle cx="24" cy="5" r="2.5"/><circle cx="18" cy="25" r="2.6"/><circle cx="30" cy="25" r="2.6"/><path d="M19,32 H29"/><path d="M9,24 H5 M39,24 H43"/>',
    "layers": '<path d="M24,6 L44,16 L24,26 L4,16 Z"/><path d="M4,24 L24,34 L44,24"/><path d="M4,32 L24,42 L44,32"/>',
    "shuffle": '<path d="M4,14 H14 C22,14 26,34 34,34 H42"/><path d="M4,34 H14 C22,34 26,14 34,14 H42"/><path d="M37,9 L42,14 L37,19"/><path d="M37,29 L42,34 L37,39"/>',
    "play": '<circle cx="24" cy="24" r="19"/><path d="M19,15 L34,24 L19,33 Z"/>',
    "users": '<circle cx="24" cy="14" r="7"/><path d="M11,40 C11,30 16,25 24,25 C32,25 37,30 37,40"/><circle cx="9" cy="19" r="4.5"/><path d="M2,38 C2,31 5,28 10,28"/><circle cx="39" cy="19" r="4.5"/><path d="M46,38 C46,31 43,28 38,28"/>',
    "cap": '<path d="M3,18 L24,9 L45,18 L24,27 Z"/><path d="M12,22 V33 C12,36 17,39 24,39 C31,39 36,36 36,33 V22"/><path d="M45,18 V30"/>',
    "scissors": '<circle cx="12" cy="36" r="6"/><circle cx="12" cy="12" r="6"/><path d="M17,15 L42,34"/><path d="M17,33 L42,14"/>',
    "repeat": ('<path d="M8,22 A16,16 0 0 1 37,13"/><path d="M38,5 V14 H29"/>'
               '<path d="M40,26 A16,16 0 0 1 11,35"/><path d="M10,43 V34 H19"/>'),
    "flask": ('<path d="M18,5 H30 M20,5 V18 L8,39 A3,3 0 0 0 11,44 H37 A3,3 0 0 0 40,39 L28,18 V5"/>'
              '<path d="M13,31 H35"/>'),
}


# ================= 补充图元 =================
def chip(cv, x, cy, label, w=44, h=26, size=F4, level=None):
    """有序色阶小色块：按 EVT[label] 取色，或用 level（0–4，由浅到深）直接指定。"""
    f, s, t = SHADE[level] if level is not None else EVT[label]
    b = Box(x, cy - h / 2, w, h)
    cv.rect(b, fill=f, stroke=s, sw=1.3)
    cv.ctext(b.cx, cy, label, size, t, False, within=b)
    return b


def mix(c1, c2, t):
    """颜色线性混合：t=0 得 c1，t=1 得 c2。"""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def diamond(cv, cx, cy, r=9, fill=WHITE, stroke=_AUTO, sw=1.8):
    """空心菱形（甘特图里程碑）。"""
    stroke = _th(stroke, "NAVY")
    cv.path(f"M{cx:.1f},{cy - r:.1f} L{cx + r:.1f},{cy:.1f} L{cx:.1f},{cy + r:.1f} L{cx - r:.1f},{cy:.1f} Z",
            fill=fill, stroke=stroke, sw=sw)
