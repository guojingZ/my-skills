"""Small font and physical-size export helper; use existing dependencies."""
from pathlib import Path
import os
import re
import warnings
from matplotlib import font_manager as fm, rcParams
from matplotlib.ft2font import FT2Font

def configure(font_paths=None):
    if font_paths is None:
        wd = Path(os.environ.get("WINDIR","C:/Windows")) / "Fonts"
        fonts = [wd/"times.ttf", wd/"simsun.ttc", wd/"msyh.ttc"]
        font_paths = [p for p in fonts if p.is_file()]
    families = []
    for p in map(Path,font_paths):
        if not p.is_file():
            raise FileNotFoundError(p)
        fm.fontManager.addfont(str(p))
        n = fm.FontProperties(fname=str(p)).get_name()
        if n not in families:
            families.append(n)
    families += [n for n in ["Times New Roman", "SimSun", "Noto Serif CJK SC",
        "Microsoft YaHei", "Noto Sans CJK SC", "Source Han Serif SC",
        "DejaVu Sans"] if n not in families and n in {f.name for f in fm.fontManager.ttflist}]
    # Test actual charmap; a font name alone does not establish CJK coverage.
    def covers(name):
        try:
            path=fm.findfont(fm.FontProperties(family=[name]), fallback_to_default=False)
            return all(ord(c) in FT2Font(path).get_charmap() for c in "中文图量")
        except (ValueError,RuntimeError,OSError):
            return False
    if not any(covers(n) for n in families):
        raise RuntimeError("No registered CJK font with basic coverage; specify font_paths.")
    rcParams.update({"font.family":families, "axes.unicode_minus":False,
        "svg.fonttype":"none", "pdf.fonttype":42, "savefig.bbox":None})
    return families

def save_exact(fig, stem, *, width_mm, height_mm, dpi=300, formats=("svg","pdf","png")):
    if not (0 < width_mm <= 1000 and 0 < height_mm <= 1000 and dpi > 0):
        raise ValueError("positive physical size in millimeters and dpi required")
    fig.set_size_inches(width_mm/25.4, height_mm/25.4, forward=True)
    stem=Path(stem)
    stem.parent.mkdir(parents=True, exist_ok=True)
    result=[]
    with warnings.catch_warnings():
        warnings.filterwarnings("error",message=r"Glyph .* missing from font")
        fig.canvas.draw()
        for ext in formats:
            if ext not in {"svg","pdf","png"}:
                raise ValueError("unsupported format: "+ext)
            p=stem.with_suffix("."+ext)
            fig.savefig(p, dpi=dpi, bbox_inches=None, facecolor="white")
            result.append(p)
    return result
