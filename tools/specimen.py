#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""specimen.py — 用刚生成的字体画出样张，输出**矢量** SVG。

    python tools/specimen.py       # docs/specimen.svg + docs/specimen.html + docs/weights.svg

为什么是 SVG 而不是 PNG：样张要能被放大检视字形细节，也要能直接进文档与海报。
所有文字都用字体轮廓写成路径（HarfBuzz 排版 + 字形路径），所以 SVG 里没有 <text>，
在没装这套字体的机器上打开也一模一样。

数字全部从 fonts/metrics.json 现场读取，不手抄。
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path

import poster as P

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TTF = ROOT / "fonts" / "dataCerebrumDisplay-Regular.ttf"
WOFF2 = ROOT / "fonts" / "dataCerebrumDisplay-Regular.woff2"
METRICS = ROOT / "fonts" / "metrics.json"
OUT_DIR = ROOT / "docs"

INK = "#111111"
DIM = "#787878"
LINE = "#E1E1E1"
BG = "#FFFFFF"
ACC = "#E8382A"

SAMPLES = [
    ("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "regular", 30),
    ("abcdefghijklmnopqrstuvwxyz", "regular", 30),
    ("0123456789 !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~", "regular", 24),
]
SPECIMEN_BLOCKS = [
    ("Basic Latin", 0x0020, 0x007E),
    ("Latin-1 Supplement", 0x00A0, 0x00FF),
    ("Latin Extended-A", 0x0100, 0x017F),
    ("General Punctuation", 0x2000, 0x206F),
    ("Currency Symbols", 0x20A0, 0x20CF),
    ("Letterlike Symbols", 0x2100, 0x214F),
    ("Arrows", 0x2190, 0x21FF),
    ("Box Drawing", 0x2500, 0x257F),
    ("Geometric Shapes", 0x25A0, 0x25FF),
]

PARAGRAPH = (
    "The quick brown fox jumps over the lazy dog. A geometric display face built for "
    "code signage, terminal banners and titles. 0123456789 @#%&*()[]{} <>?/| "
    "Pack my box with five dozen liquor jugs."
)


# ------------------------------------------------------------------ 数据
def covered_codepoints(m):
    """样张要展示的码位：空格 + metrics 里记录的字形，按码位排序。

    不可见码位（空格 / 格式控制符）不进字符集网格——它们是空白，画出来只是空格子；
    它们的数量由 coverage_label 单独说明。
    """
    return [0x20] + sorted(int(k, 16) for k in m["glyphs"])


def all_codepoints(m):
    """字体实际覆盖的全部码位（含不可见码位），用来写范围标签。"""
    cps = set(covered_codepoints(m))
    cps |= {int(k, 16) for k in m.get("aliases", {})}
    cps |= {int(k, 16) for k in m.get("invisible", {})}
    return sorted(cps)


def coverage_label(m):
    cps = all_codepoints(m)
    invisible = len(m.get("invisible", {}))
    label = "U+%04X..U+%04X · %d code points" % (cps[0], cps[-1], len(cps))
    if invisible:
        label += " (%d drawn + %d invisible)" % (len(cps) - invisible, invisible)
    return label


def covered_text(s):
    cmap = P.load("regular")["tt"].getBestCmap()
    return "".join(ch for ch in s if ord(ch) in cmap or ch == " ")


# ------------------------------------------------------------------ SVG 画布
class Sheet:
    def __init__(self, width):
        self.w = width
        self.parts = [
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
            % (width, 10, width, 10)          # viewBox 的高度在收尾时替换
        ]

    def text(self, weight, s, x, y, size, fill=INK, tracking=0, anchor="start"):
        if not s:
            return 0.0
        svg, w = P.run_svg(weight, s, x, y, size, tracking=tracking, fill=fill, anchor=anchor)
        self.parts.append(svg)
        return w

    def rule(self, x1, y, x2, color=LINE, width=1.0):
        self.parts.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" '
                          'stroke-width="%.2f"/>' % (x1, y, x2, y, color, width))

    def finish(self, height, path):
        head = self.parts[0]
        head = head.replace("0 0 %d 10" % self.w, "0 0 %d %d" % (self.w, height))
        head = head.replace('height="10"', 'height="%d"' % height)
        self.parts[0] = head
        # 背景插到最下层（svg 开始标签之后）
        self.parts.insert(1, '<rect x="0" y="0" width="%d" height="%d" fill="%s"/>'
                          % (self.w, height, BG))
        self.parts.append("</svg>")
        path.write_text("\n".join(self.parts) + "\n", encoding="utf-8", newline="\n")
        return path


def flow_chars(cps, weight, size, tracking, width):
    """把一组码位铺成若干行，每行不超过版心宽。返回字符串列表。"""
    rows, cur = [], ""
    for cp in cps:
        ch = chr(cp)
        trial = cur + ch
        if cur and P.text_width(weight, trial, size, tracking) > width:
            rows.append(cur)
            cur = ch
        else:
            cur = trial
    if cur:
        rows.append(cur)
    return rows


def wrap(text, weight, size, width):
    """按实际排版宽度折行（用同一套 shaping 量宽度，kerning 也算进去）。"""
    words, lines, cur = text.split(" "), [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if P.text_width(weight, trial, size) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ 样张
def build_svg(m):
    f = m["font"]
    W, M = 1600, 64
    CW = W - 2 * M
    sh = Sheet(W)
    y = 64

    # 报头：一行小字，全部靠字距与位置分层
    sh.text("regular", covered_text("DATA CEREBRUM DISPLAY"), M, y + 8, 9, DIM, 200)
    sh.text("regular", covered_text("SPECIMEN"), W / 2, y + 8, 9, DIM, 200)
    sh.text("regular", covered_text("2026"), W - M, y + 8, 9, DIM, 200, anchor="end")
    y += 22
    sh.rule(M, y, W - M, INK, 2.0)

    # 巨字：吃满版心
    y += 236
    hero = covered_text(f["family"].replace(" Display", ""))
    sh.text("bold", hero, M - 6, y, P.text_width("bold", hero, 100, -24) and
            (CW + 12) * 100 / P.text_width("bold", hero, 100, -24), INK, -24)

    # 陈述句（左 7 列）+ 度量列（右）
    y += 62
    sh.text("thin", covered_text("Display Typeface"), M, y, 44, INK, -6)
    y += 34
    sh.text("regular", covered_text("A geometric display face for code signage,"), M, y, 17, DIM)
    y += 22
    sh.text("regular", covered_text("terminal banners, titles and interface copy."), M, y, 17, DIM)
    sh.text("regular", covered_text("TrueType + WOFF2 · three weights · debug companion"),
            M, y + 30, 11, DIM, 40)

    # 度量列：右对齐，标签在左、值在右
    specs = [
        ("WEIGHTS", "THIN / REGULAR / BOLD"),
        ("GLYPHS", str(f["glyph_count"])),
        ("CODEPOINTS", coverage_label(m).split(" · ")[1].split(" (")[0]),
        ("KERN PAIRS", str(m["kerning"].get("pair_count", 0))),
        ("UPM", str(f["units_per_em"])),
        ("TERMINAL CELL", "640"),
    ]
    sy = y - 34      # 与「Display Typeface」同顶，不再压住巨字
    col_top = sy
    for key, val in specs:
        sh.text("regular", covered_text(key), W / 2 + 40, sy, 9, DIM, 170)
        sh.text("regular", covered_text(val), W - M, sy, 11, INK, 60, anchor="end")
        sy += 11
        sh.rule(W / 2 + 40, sy, W - M, LINE, 1.0)
        sy += 21
    # 分隔线要压在**两列中较高**的那一列下面：左右高度不同，按左列收线会穿过右列表格
    y = max(y, sy - 21) + 28
    sh.rule(M, y, W - M, INK, 2.0)
    y += 40
    for s, weight, size in SAMPLES:
        sh.text(weight, covered_text(s), M, y, size, INK, 8)
        y += int(size * 1.55)

    # 字重阶梯
    y += 16
    sh.rule(M, y, W - M, LINE, 1.0)
    y += 22
    sh.text("regular", covered_text("WEIGHTS"), M, y + 8, 13, DIM, 180)
    y += 34
    for weight, num in (("thin", "300"), ("regular", "400"), ("bold", "700")):
        sh.text("regular", num, M, y, 13, ACC, 120)
        sh.text(weight, covered_text("Handgloves 0123 — §4 ©2026"), M + 52, y, 30, INK, -6)
        y += 40

    # 字符集：按区块分段，逐行铺满版心（不画格子）
    y += 4
    sh.rule(M, y, W - M, INK, 2.0)
    y += 26
    sh.text("regular", covered_text("CHARACTER SET"), M, y + 8, 13, ACC, 180)
    y += 30

    by_block = {}
    for cp in covered_codepoints(m):
        for name, lo, hi in SPECIMEN_BLOCKS:
            if lo <= cp <= hi:
                by_block.setdefault(name, []).append(cp)
                break

    size, track = 25, 18
    for name, lo, hi in SPECIMEN_BLOCKS:
        cps = by_block.get(name)
        if not cps:
            continue
        y += 26
        sh.text("regular", covered_text(name.upper()), M, y, 10, INK, 200)
        sh.text("regular", covered_text("U+%04X–%04X · %d" % (lo, hi, len(cps))),
                W - M, y, 10, DIM, 90, anchor="end")
        y += 12
        sh.rule(M, y, W - M, LINE, 1.0)
        y += 30
        for row in flow_chars(cps, "regular", size, track, CW):
            sh.text("regular", row, M, y, size, INK, track)
            y += 40
        y += 6

    # 段落
    sh.rule(M, y, W - M, LINE, 1.0)
    y += 22
    sh.text("regular", covered_text("TEXT"), M, y + 8, 13, ACC, 180)
    y += 34
    for line in wrap(PARAGRAPH, "regular", 22, CW):
        sh.text("regular", covered_text(line), M, y, 22, INK)
        y += 32

    # 尺寸梯度
    y += 12
    sh.rule(M, y, W - M, LINE, 1.0)
    y += 22
    sh.text("regular", covered_text("SIZES"), M, y + 8, 13, ACC, 180)
    y += 26
    for size in (11, 14, 18, 24, 32, 44):
        sh.text("regular", covered_text("%dpx" % size), M, y + size * 0.72, 12, DIM)
        sh.text("regular", covered_text("dataCerebrum Display 0123"), M + 46,
                y + size * 0.72, size, INK)
        y += int(size * 1.24) + 8

    # 度量
    y += 10
    sh.rule(M, y, W - M, LINE, 1.0)
    y += 22
    sh.text("regular", covered_text("METRICS"), M, y + 8, 13, ACC, 180)
    y += 30
    metrics_line = ("units/em %d · cap %d · x-height %d · ascender %d · descender %d · "
                    "spacing %s/%s · base bearing %d · space %d · kern pairs %d · quad error ≤ %.1f"
                    % (f["units_per_em"], f["cap_height"], f["x_height"], f["ascender"],
                       f["descender"], f["spacing"], f["bearings"], f["side_bearing"],
                       f["space_advance"], m["kerning"].get("pair_count", 0), f["quad_error"]))
    for line in wrap(metrics_line, "regular", 13, CW):
        sh.text("regular", covered_text(line), M, y, 13, DIM, 40)
        y += 22

    # 页脚
    y += 26
    sh.rule(M, y, W - M, INK, 2.0)
    y += 24
    sh.text("regular", covered_text("OPEN SOURCE · fnSPPL 1.0 · font.netSince.com"), M, y, 13, INK, 120)
    sh.text("regular", covered_text("Copyright (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com"),
            W - M, y, 12, DIM, 30, anchor="end")
    y += 40

    return sh.finish(int(y), OUT_DIR / "specimen.svg")


def build_weight_sheet(m):
    """三字重对照（矢量）。"""
    W, M = 1200, 64
    sh = Sheet(W)
    y = 64
    sh.text("bold", covered_text("WEIGHTS"), M, y + 26, 30, INK)
    sh.text("regular", covered_text("Thin / Regular / Bold share one master; the other two "
                                    "are uniform outline offsets"), M, y + 54, 14, DIM)
    y += 84
    sh.rule(M, y, W - M, INK, 2.0)
    y += 40
    for weight, num, delta in (("thin", "300", "−0.5"), ("regular", "400", "0"),
                               ("bold", "700", "+0.7")):
        sh.text("regular", num, M, y, 13, ACC, 120)
        sh.text("regular", covered_text(delta), M + 46, y, 11, DIM, 60)
        sh.text(weight, covered_text("Handgloves 0123 §4 ©2026"), M + 110, y, 34, INK, -8)
        y += 62
    y += 10
    sh.rule(M, y, W - M, LINE, 1.0)
    y += 30
    for weight in ("thin", "regular", "bold"):
        sh.text(weight, covered_text("ÀÉÎÕÜ àéîõü çñÿ ¡¿ «» — ¡Hola! 15‰ © 2026 ™ ℃ Å"),
                M, y, 22, INK, -4)
        y += 40
    y += 20
    return sh.finish(int(y), OUT_DIR / "weights.svg")


# ------------------------------------------------------------------ HTML（活的）
def build_html(m):
    f = m["font"]
    rows = []
    for cp in covered_codepoints(m):
        ch = "&nbsp;" if cp == 0x20 else html.escape(chr(cp))
        rows.append(f"<tr><td class='g'>{ch}</td><td class='cp'>U+{cp:04X}</td></tr>")
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>dataCerebrum Display — specimen</title>
<style>
  @font-face {{
    font-family: "dataCerebrum Display";
    src: url("../fonts/{WOFF2.name}") format("woff2");
    font-display: block;
  }}
  body {{ background:#fff; color:#111; margin:64px; font-family:"dataCerebrum Display", monospace; }}
  .sub {{ font-size:12px; color:#787878; letter-spacing:.18em; text-transform:uppercase; }}
  .h1 {{ font-size:96px; margin:0 0 8px; }}
  .h2 {{ font-size:52px; margin:0 0 24px; font-weight:400; }}
  .alpha {{ font-size:30px; margin:0 0 6px; }}
  .para {{ font-size:22px; line-height:1.5; max-width:1100px; }}
  .sizes div {{ margin:2px 0; }}
  table {{ border-collapse:collapse; margin-top:12px; }}
  td {{ border:1px solid #f0f0f0; padding:4px 6px; font-size:12px; }}
  td.g {{ font-size:26px; padding:8px 12px; }}
  td.cp {{ color:#787878; letter-spacing:.08em; }}
  hr {{ border:0; border-top:1px solid #e1e1e1; margin:32px 0; }}
  .meta {{ font-size:13px; color:#787878; }}
</style></head><body>
<h1 class="h1">dataCerebrum</h1>
<p class="h2">Display Typeface</p>
<p class="alpha">ABCDEFGHIJKLMNOPQRSTUVWXYZ</p>
<p class="alpha">abcdefghijklmnopqrstuvwxyz</p>
<p class="alpha">0123456789 !"#$%&amp;'()*+,-./:;&lt;=&gt;?@[\\]^_`{{|}}~</p>
<p class="sub" style="margin-top:16px">{f['style']} · {f['glyph_count']} glyphs ·
{coverage_label(m)}</p>
<hr>
<p class="sub">TEXT</p>
<p class="para">{html.escape(PARAGRAPH)}</p>
<hr>
<p class="sub">SIZES</p>
<div class="sizes">
{''.join('<div style="font-size:%dpx">%dpx dataCerebrum Display 0123</div>' % (s, s)
         for s in (11, 14, 18, 24, 32, 44))}
</div>
<hr>
<p class="sub">METRICS</p>
<p class="meta">units/em {f['units_per_em']} · cap {f['cap_height']} · x-height {f['x_height']} ·
ascender {f['ascender']} · descender {f['descender']} · spacing {f['spacing']}/{f['bearings']} ·
base bearing {f['side_bearing']} · space {f['space_advance']} ·
kern pairs {m['kerning'].get('pair_count', 0)} · quadratic error ≤ {f['quad_error']}</p>
<hr>
<p class="meta">This page loads the WOFF2 over <code>@font-face</code> — it is the "as
installed" check. The vector twin is <a href="specimen.svg">specimen.svg</a>, which has
no <code>&lt;text&gt;</code> at all.</p>
<table><tbody>
{''.join(rows)}
</tbody></table>
</body></html>
"""
    out = OUT_DIR / "specimen.html"
    out.write_text(doc, encoding="utf-8", newline="\n")
    return out


def main(argv=None):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    m = json.loads(METRICS.read_text(encoding="utf-8"))
    print(build_svg(m))
    print(build_html(m))
    print(build_weight_sheet(m))


if __name__ == "__main__":
    main()
