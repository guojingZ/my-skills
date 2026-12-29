"""Render local, trusted SVG in Chromium and screen text bounds. Not semantic QA."""
import argparse, json, math
from pathlib import Path
from playwright.sync_api import sync_playwright

def render(source, out, width_mm, chrome=None, overlap_px=1.0):
    source=Path(source).resolve(strict=True)
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    if source.suffix.lower()!=".svg" or not (0 < width_mm <= 1000):
        raise ValueError("SVG and positive width in mm required")
    raw=source.read_text(encoding="utf-8-sig")
    # External URLs are not fetched: only render trusted local input.
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=chrome,headless=True)
        page=browser.new_page(viewport={"width":1450,"height":1200}, device_scale_factor=1)
        page.route("**/*",lambda r:r.abort() if r.request.url.startswith(("http:","https:")) else r.continue_())
        page.set_content("<style>html,body{margin:0;background:white}svg{display:block;height:auto}</style>"+raw)
        svg=page.locator("svg").first
        if svg.count()!=1: raise ValueError("No SVG element found")
        # Keep aspect ratio, and use computed physical output width.
        original=svg.evaluate('''s=>{const v=s.viewBox.baseVal; const r=s.getBoundingClientRect(); return {w:v.width||r.width,h:v.height||r.height}}''')
        w,h=original["w"],original["h"]
        if not(w>0 and h>0):raise ValueError("Cannot determine SVG aspect")
        def size(px):
            svg.evaluate("(s,v)=>{s.style.width=v+'px';s.style.height='auto';s.style.maxWidth='none'}",px)
            page.evaluate("document.fonts.ready")
        size(1200)
        # Rectangles in rendered viewport, not XML untransformed coordinates.
        data=svg.evaluate('''s=>{const b=s.getBoundingClientRect(); const ts=[...s.querySelectorAll("text")].filter(t=>t.textContent.trim() && getComputedStyle(t).visibility!=="hidden" && getComputedStyle(t).display!=="none");return {bounds:[b.left,b.top,b.right,b.bottom],texts:ts.map(t=>{const r=t.getBoundingClientRect();return {text:t.textContent.trim(),r:[r.left,r.top,r.right,r.bottom]}})}}''')
        b=data["bounds"];ts=data["texts"];off=[];coll=[]
        for i,t in enumerate(ts):
            x1,y1,x2,y2=t["r"]
            if x1<b[0]-1 or y1<b[1]-1 or x2>b[2]+1 or y2>b[3]+1:off.append(t["text"])
            for u in ts[i+1:]:
                a,c,d,e=u["r"]
                dx=min(x2,d)-max(x1,a);dy=min(y2,e)-max(y1,c)
                if dx>overlap_px and dy>overlap_px:coll.append([t["text"],u["text"],round(dx,2),round(dy,2)])
        svg.screenshot(path=str(out/"full.png"))
        size(width_mm*96/25.4)
        svg.screenshot(path=str(out/"width-color.png"))
        svg.evaluate("s=>s.style.filter='grayscale(1)'")
        svg.screenshot(path=str(out/"width-gray.png"))
        browser.close()
    report={"source":source.name,"screen_width_mm":width_mm,
        "height_mm":width_mm*h/w,"text_count":len(ts),"off_canvas":off,"overlaps":coll,
        "overlap_tolerance_at_1200px":overlap_px,
        "limits":"Screen geometry only; no glyph guarantee, arrow semantic or full line intersection test, no Word/PDF/print."}
    (out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("svg");ap.add_argument("--out",required=True);ap.add_argument("--width-mm",type=float,required=True)
    ap.add_argument("--chrome");ap.add_argument("--overlap-px",type=float,default=1.0)
    a=ap.parse_args();r=render(a.svg,a.out,a.width_mm,a.chrome,a.overlap_px)
    print(json.dumps(r,ensure_ascii=False,indent=2))
    raise SystemExit(bool(r["off_canvas"] or r["overlaps"]))
