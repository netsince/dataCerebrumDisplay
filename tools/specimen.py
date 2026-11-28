#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""specimen.py — 用刚生成的字体画出样张，作为「装进系统后长什么样」的证据。

    python specimen.py                 # preview/specimen.png + preview/specimen.html

数字全部从 dist/metrics.json 读，不手抄。
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TTF = ROOT / "fonts" / "dataCerebrumDisplay-Regular.ttf"
WOFF2 = ROOT / "fonts" / "dataCerebrumDisplay-Regular.woff2"
METRICS = ROOT / "fonts" / "metrics.json"
OUT_DIR = ROOT / "docs"

INK = (17, 17, 17)
DIM = (120, 120, 120)
LINE = (225, 225, 225)
BG = (255, 255, 255)

SAMPLES = [
    ("dataCerebrum", 88),
    ("Display Typeface", 56),
    ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 34),
    ("abcdefghijklmnopqrstuvwxyz", 34),
    ("0123456789 !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~", 26),
]
PARAGRAPH = (
    "The quick brown fox jumps over the lazy dog. A geometric display face built for "
    "code signage, terminal banners and titles. 0123456789 @#%&*()[]{} <>?/\\| "
    "Pack my box with five dozen liquor jugs."
)

SYSTEM_FONTS = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]


def system_font(size):
    """元信息用系统字体——显示字体只有 ASCII，拿它画 · — 只会得到豆腐块。"""
    for path in SYSTEM_FONTS:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def load_font(size):
    return ImageFont.truetype(str(TTF), size)


def wrap(text, font, width):
    """折行宽度用 Pillow 的 getlength（带 Raqm 时走 HarfBuzz，会算上 kerning）。"""
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if font.getlength(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_line(d, text, size, x, top, fill=INK):
    d.text((x, top), text, font=load_font(int(round(size))), fill=fill)


def draw_paragraph(d, text, size, x, top, width, leading):
    font = load_font(int(round(size)))
    for line in wrap(text, font, width):
        d.text((x, top), line, font=font, fill=INK)
        top += leading
    return top


def covered_codepoints(m):
    """样张要展示的码位：空格 + metrics 里记录的字形，按码位排序。

    不可见码位（空格 / 格式控制符）不进字符集网格——它们是空白，画出来只是空格子；
    它们的数量由 coverage_label 单独说明。
    """
    return [0x20] + sorted(int(k, 16) for k in m["glyphs"])


def coverage_label(m):
    cps = all_codepoints(m)
    invisible = len(m.get("invisible", {}))
    label = "U+%04X..U+%04X · %d code points" % (cps[0], cps[-1], len(cps))
    if invisible:
        label += " (%d drawn + %d invisible)" % (len(cps) - invisible, invisible)
    return label


def all_codepoints(m):
    """字体实际覆盖的全部码位（含不可见码位），用来写范围标签。"""
    cps = set(covered_codepoints(m))
    cps |= {int(k, 16) for k in m.get("aliases", {})}
    cps |= {int(k, 16) for k in m.get("invisible", {})}
    return sorted(cps)


def build_png(m):
    W = 1600
    img = Image.new("RGB", (W, 2400), BG)
    d = ImageDraw.Draw(img)
    family = m["font"]["family"]
    style = m["font"]["style"]
    meta = system_font(18)
    label = system_font(15)

    d.text((64, 52), family, font=load_font(46), fill=INK)
    d.text((64, 112), f"{style} - TrueType + WOFF2 - {coverage_label(m)} - "
                      f"{m['font']['glyph_count']} glyphs", font=meta, fill=DIM)
    d.line([(64, 152), (W - 64, 152)], fill=INK, width=2)

    y = 186
    for text, size in SAMPLES:
        draw_line(d, text, size, 64, y)
        y += int(size * 1.28)

    # 字符集
    y += 18
    d.line([(64, y), (W - 64, y)], fill=LINE, width=1)
    y += 18
    d.text((64, y), "CHARSET", font=label, fill=DIM)
    y += 30

    glyph_font = load_font(38)
    code_font = system_font(11)
    per_row, cell_w, cell_h = 16, 92, 88
    cells = covered_codepoints(m)
    for n, idx in enumerate(cells):
        col, row = n % per_row, n // per_row
        cx, cy = 64 + col * cell_w, y + row * cell_h
        d.rectangle([cx, cy, cx + cell_w - 6, cy + cell_h - 6], outline=(242, 242, 242))
        d.text((cx + 30, cy + 6), " " if idx == 0x20 else chr(idx), font=glyph_font, fill=INK)
        d.text((cx + 30, cy + 60), "%02X" % idx, font=code_font, fill=DIM)
    y += ((len(cells) - 1) // per_row + 1) * cell_h + 16

    # 段落
    d.line([(64, y), (W - 64, y)], fill=LINE, width=1)
    y += 18
    d.text((64, y), "TEXT", font=label, fill=DIM)
    y += 30
    y = draw_paragraph(d, PARAGRAPH, 21, 64, y, W - 128, 34)

    # 尺寸梯度
    y += 14
    d.line([(64, y), (W - 64, y)], fill=LINE, width=1)
    y += 18
    d.text((64, y), "SIZES", font=label, fill=DIM)
    y += 30
    for size in (11, 14, 18, 24, 32, 44):
        d.text((64, y), f"{size}px", font=system_font(13), fill=DIM)
        draw_line(d, "dataCerebrum Display 0123", size, 130, y - int(size * 0.18))
        y += int(size * 1.7) + 8

    # 页脚
    f = m["font"]
    y += 24
    d.line([(64, y), (W - 64, y)], fill=LINE, width=1)
    y += 16
    stats = (f"UPM {f['units_per_em']}   cap {f['cap_height']}   x-height {f['x_height']}   "
             f"ascender {f['ascender']}   descender {f['descender']}")
    spacing = (f"spacing {f['spacing']}/{f['bearings']}   base bearing {f['side_bearing']}   "
               f"space {f['space_advance']}   kern pairs {m['kerning'].get('pair_count', 0)}")
    d.text((64, y), stats, font=meta, fill=DIM)
    d.text((64, y + 24), spacing, font=meta, fill=DIM)
    note = "built from sources/glyphs by build_font.py"
    d.text((W - 64 - d.textlength(note, font=meta), y), note, font=meta, fill=DIM)

    img = img.crop((0, 0, W, y + 74))
    out = OUT_DIR / "specimen.png"
    OUT_DIR.mkdir(exist_ok=True)
    img.save(out)
    return out


def build_html(m):
    f = m["font"]
    rows = []
    for cp in covered_codepoints(m):
        ch = "&nbsp;" if cp == 0x20 else html.escape(chr(cp))
        adv = m["glyphs"].get("%04X" % cp, {}).get("advance", f["space_advance"])
        rows.append("<tr><td class=cp>%02X</td><td class=ch>%s</td>"
                    "<td class=adv>%d</td></tr>" % (cp, ch, adv))
    doc = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>{html.escape(f['family'])} {f['style']} — specimen</title>
<style>
@font-face {{
  font-family: "dataCerebrum Display";
  src: url("../fonts/{WOFF2.name}") format("woff2");
  font-display: block;
}}
:root {{ --ink:#111; --dim:#777; --line:#e5e5e5; }}
* {{ box-sizing: border-box; }}
body {{ margin:0; padding:56px; background:#fff; color:var(--ink);
       font:16px/1.5 ui-sans-serif, system-ui, "Segoe UI", sans-serif; }}
h1 {{ font-family:"dataCerebrum Display"; font-weight:400; font-size:44px; margin:0; letter-spacing:.01em; }}
.sub {{ color:var(--dim); font-size:14px; margin:10px 0 0; }}
hr {{ border:0; border-top:1px solid var(--line); margin:36px 0; }}
.big {{ font-family:"dataCerebrum Display"; font-size:96px; line-height:1.1; margin:0; }}
.samples p {{ font-family:"dataCerebrum Display"; margin:0 0 6px; }}
.samples .s56 {{ font-size:56px; }} .s34 {{ font-size:34px; }} .s26 {{ font-size:26px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(96px,1fr)); gap:4px; }}
.cell {{ border:1px solid var(--line); padding:8px 0 4px; text-align:center; }}
.cell .g {{ font-family:"dataCerebrum Display"; font-size:38px; line-height:1.1; }}
.cell .c {{ font:11px/1 ui-monospace, monospace; color:var(--dim); }}
.para {{ font-family:"dataCerebrum Display"; font-size:21px; line-height:1.55; max-width:760px; }}
.sizes div {{ font-family:"dataCerebrum Display"; margin-bottom:6px; }}
table {{ border-collapse:collapse; font:12px/1.4 ui-monospace, monospace; }}
td {{ padding:1px 10px 1px 0; border-bottom:1px solid #f2f2f2; }}
td.cp {{ color:var(--dim); }} td.ch {{ font-family:"dataCerebrum Display"; font-size:18px; }}
td.adv {{ color:var(--dim); text-align:right; }}
.meta {{ color:var(--dim); font:13px/1.6 ui-monospace, monospace; }}
code {{ background:#f6f6f6; padding:2px 5px; border-radius:3px; }}
</style></head>
<body>
<h1>{html.escape(f['family'])}</h1>
<p class="sub">{f['style']} · {f['glyph_count']} glyphs · {coverage_label(m)} · TrueType {f['ttf_bytes']:,} B /
 WOFF2 {f['woff2_bytes']:,} B</p>
<hr>
<div class="samples">
  <p class="s56">dataCerebrum Display</p>
  <p class="s34">ABCDEFGHIJKLMNOPQRSTUVWXYZ</p>
  <p class="s34">abcdefghijklmnopqrstuvwxyz</p>
  <p class="s26">0123456789 !"#$%&amp;'()*+,-./:;&lt;=&gt;?@[\\]^_`{{|}}~</p>
</div>
<hr>
<p class="sub">CHARSET</p>
<div class="grid">
{''.join('<div class="cell"><div class="g">%s</div><div class="c">%02X</div></div>'
         % ("&nbsp;" if cp == 0x20 else html.escape(chr(cp)), cp) for cp in covered_codepoints(m))}
</div>
<hr>
<p class="sub">TEXT</p>
<div class="para">The quick brown fox jumps over the lazy dog. A geometric display face built for code
signage, terminal banners and titles. 0123456789 @#%&amp;*()[]{{}} &lt;&gt;?/\\| Pack my box with five
dozen liquor jugs.</div>
<hr>
<p class="sub">SIZES</p>
<div class="sizes">
{''.join('<div style="font-size:%dpx">%dpx — dataCerebrum Display 0123</div>' % (s, s)
         for s in (11, 14, 18, 24, 32, 44))}
</div>
<hr>
<p class="sub">METRICS</p>
<p class="meta">units/em {f['units_per_em']} · cap {f['cap_height']} · x-height {f['x_height']} ·
 ascender {f['ascender']} · descender {f['descender']} ·
 spacing {f['spacing']}/{f['bearings']} · base bearing {f['side_bearing']} ·
 space {f['space_advance']} · kern pairs {m['kerning'].get('pair_count', 0)} ·
 quadratic error ≤ {f['quad_error']}</p>
<table><tbody>
{''.join(rows)}
</tbody></table>
<hr>
<p class="meta">用法：<code>font-family: "dataCerebrum Display"</code>；
桌面安装用 <code>dist/{TTF.name}</code>，网页用 <code>dist/{WOFF2.name}</code>。</p>
</body></html>
"""
    out = OUT_DIR / "specimen.html"
    out.write_text(doc, encoding="utf-8", newline="\n")
    return out



WEIGHT_FILES = [("Thin", "dataCerebrumDisplay-Thin.ttf", -0.5),
                ("Regular", "dataCerebrumDisplay-Regular.ttf", 0.0),
                ("Bold", "dataCerebrumDisplay-Bold.ttf", 0.7)]


def build_weight_sheet(m):
    """三字重对照：正文 + 细节字形。Bold/Thin 由母版均匀偏移派生。"""
    lines = ["Handgloves 0123 §4", "dataCerebrum Display", "Café crème — 100 °C ±2"]
    detail = "©®‰¶§°·¼½¾¡¿«»“”"
    cell_w, cell_h = 1500, 250
    img = Image.new("RGB", (cell_w, 40 + cell_h * len(WEIGHT_FILES)), "white")
    d = ImageDraw.Draw(img)
    head = system_font(16)
    d.text((24, 12), "weights — Thin / Regular / Bold share one master; "
                     "Bold and Thin are uniform outline offsets", font=head, fill=DIM)
    y = 40
    for name, filename, delta in WEIGHT_FILES:
        path = ROOT / "fonts" / filename
        if not path.exists():
            continue
        d.text((24, y), "%s  (%+.1f)" % (name, delta), font=system_font(14), fill=DIM)
        for i, line in enumerate(lines):
            d.text((24, y + 22 + i * 52), line,
                   font=ImageFont.truetype(str(path), 40), fill=INK)
        d.text((780, y + 30), detail, font=ImageFont.truetype(str(path), 76), fill=INK)
        y += cell_h
    out = OUT_DIR / "weights.png"
    img.save(out)
    return out

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--metrics", default=str(METRICS))
    args = ap.parse_args(argv)
    m = json.loads(Path(args.metrics).read_text(encoding="utf-8"))
    print(build_png(m))
    print(build_html(m))
    print(build_weight_sheet(m))


if __name__ == "__main__":
    main()
