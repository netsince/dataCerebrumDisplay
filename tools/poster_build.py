"""海报排版 v4：符号行加宽字距；底部加"字符集构成条"，填掉空白。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import poster as P

ROOT = Path(__file__).resolve().parent.parent

W, H = 1000, 1414
M = 52
BG, INK, DIM, ACCENT = "#0A0A0B", "#F2F0EA", "#6E6E69", "#D8FF3E"
RULE, GRID, EDGE = "#232327", "#181818", "#3A3A3E"

out: list[str] = []


def add(s):
    out.append(s)


def text(weight, s, x, y, size, fill=INK, tracking=0, anchor="start"):
    svg, w = P.run_svg(weight, s, x, y, size, tracking=tracking, fill=fill, anchor=anchor)
    add(svg)
    return w


def rule(x1, y1, x2, y2, color=RULE, w=0.7, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.2f"%s/>'
        % (x1, y1, x2, y2, color, w, d))


def reg(x, y, s=11, color=ACCENT):
    add('<g stroke="%s" stroke-width="1"><line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
        '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/></g>'
        % (color, x - s, y, x + s, y, x, y - s, x, y + s))


def covered(weight, s):
    cmap = P.load(weight)["tt"].getBestCmap()
    return "".join(ch for ch in s if ord(ch) in cmap)


m = json.loads((ROOT / "fonts" / "metrics.json").read_text(encoding="utf-8"))
cov, kern = m["coverage"]["codepoints"], m["kerning"].get("pair_count", 0)
glyphs = len(P.load("regular")["order"]) - 1
cap_em = m["font"]["cap_height"] / m["font"]["units_per_em"]
x_em = m["font"]["x_height"] / m["font"]["units_per_em"]

# ---------------------------------------------------------------- 画布
add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
    % (W, H, W, H))
add('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))
for gy in range(M + 18, H - M, 20):
    rule(M + 12, gy, W - M - 12, gy, GRID, 0.3)
for gx in range(M + 12, W - M, 20):
    rule(gx, M + 18, gx, H - M, GRID, 0.3)
for a, b, c, d in ((M, M, W - M, M), (M, H - M, W - M, H - M),
                   (M, M, M, H - M), (W - M, M, W - M, H - M)):
    rule(a, b, c, d, EDGE, 1.1)
for cx, cy in ((M, M), (W - M, M), (M, H - M), (W - M, H - M)):
    reg(cx, cy)
L, R = M + 22, W - M - 22
CW = R - L

# ---------------------------------------------------------------- 顶栏 + 标题
text("bold", "DC—001 / DISPLAY TYPEFACE", L, 54, 10, INK, 150)
text("bold", "SPECIMEN 2026 · v1.000", R, 54, 10, ACCENT, 150, anchor="end")
rule(L, 66, R, 66, EDGE, 0.9)

hero = covered("bold", "dataCerebrum")
_, w0 = P.run_svg("bold", hero, 0, 0, 100, tracking=-22)
text("bold", hero, L, 188, 100 * CW / w0, INK, -22)
text("thin", "DISPLAY TYPEFACE", L, 236, 29, INK, 240)
text("bold", "U+0020 — U+214F", R, 236, 11, DIM, 120, anchor="end")
rule(L, 256, R, 256, EDGE, 0.9)

# ---------------------------------------------------------------- 字重阶梯
text("bold", "WEIGHTS", L, 284, 9.5, ACCENT, 200)
rule(L, 292, R, 292, RULE, 0.7)
y = 324
for weight, num, name in (("thin", "300", "THIN"), ("regular", "400", "REGULAR"), ("bold", "700", "BOLD")):
    text("bold", num, L, y, 11, ACCENT, 130)
    text("regular", name, L + 50, y, 9, DIM, 200)
    text(weight, "Handgloves 0123 — §4 ©2026", L + 158, y + 2, 26, INK, -6)
    y += 38
rule(L, 414, R, 414, RULE, 0.7)

# ---------------------------------------------------------------- 字符集
text("bold", "CHARSET", L, 442, 9.5, ACCENT, 200)
yy = 470
for band, track in (("ABCDEFGHIJKLMNOPQRSTUVWXYZ", 8),
                    ("abcdefghijklmnopqrstuvwxyz", 8),
                    ("0123456789 .,:;!?'\"()[]{}/\\-–—_+=<>|~^%&*@#", 6),
                    ("£¥¢¤€₹₽₿₺₴₩₪₫₦₸₼₾", 300),
                    ("™℃℉ΩÅKℓ№℮℘ℜℝ℞⅀ⅇ", 300)):
    s = covered("regular", band)
    if s:
        text("regular", s, L, yy, 22, INK, track)
        yy += 30
rule(L, yy - 8, R, yy - 8, RULE, 0.7)

# ---------------------------------------------------------------- 度量工程图
cap_px, x_px, desc_px = 214.0, 151.0, 58.0
size = cap_px / cap_em
base_y = yy + 22 + cap_px
top_cap, top_x, bot = base_y - cap_px, base_y - x_px, base_y + desc_px

text("bold", "H", L - 2, base_y, size, INK, 0)
text("thin", "n", L + 214, base_y, size, DIM, 0)

dx0 = L + 264
for y_line, name, val, color, dash in (
        (top_cap, "CAP HEIGHT", "%d" % m["font"]["cap_height"], INK, "4,4"),
        (top_x, "X-HEIGHT", "%d" % m["font"]["x_height"], DIM, "4,4"),
        (base_y, "BASELINE", "0", ACCENT, None),
        (bot, "DESCENDER", "−%d" % m["font"]["descender"], DIM, "4,4")):
    rule(dx0, y_line, R, y_line, color, 1.0 if not dash else 0.7, dash)
    text("regular", name, dx0 + 4, y_line - 6, 8.5, color, 170)
    text("bold", val, R, y_line - 6, 9.5, color, 60, anchor="end")

rule(dx0 - 9, top_cap, dx0 - 9, bot, EDGE, 0.7)
for i in range(9):
    ty = top_cap + (bot - top_cap) * i / 8.0
    rule(dx0 - 14, ty, dx0 - 9, ty, EDGE, 0.6)
text("regular", "UPM 1000 · STROKE 4.6 · GRID 50", dx0 - 9, bot + 18, 8.5, DIM, 140)

# ---------------------------------------------------------------- 规格 + 形态
sy = bot + 54
text("bold", "SPECS", L, sy, 9.5, ACCENT, 200)
text("bold", "FORM", L + 296, sy, 9.5, ACCENT, 200)
rule(L, sy + 8, R, sy + 8, RULE, 0.7)

rows = (("CODEPOINTS", str(cov)), ("GLYPHS", str(glyphs)), ("WEIGHTS", "3 · DERIVED"),
        ("KERN PAIRS", str(kern)), ("BLOCKS", "5"), ("LICENCE", "fnSPPL 1.0"))
yy2 = sy + 30
for k, v in rows:
    text("regular", k, L, yy2, 9, DIM, 150)
    text("bold", v, L + 276, yy2, 10.5, INK, 40, anchor="end")
    rule(L, yy2 + 6, L + 276, yy2 + 6, GRID, 0.5)
    yy2 += 23

for i, (w, lab) in enumerate((("thin", "THIN"), ("regular", "REGULAR"), ("bold", "BOLD"))):
    x = L + 300 + i * 146
    text(w, "Aa", x, sy + 60, 52, INK, -4)
    text("regular", lab, x, sy + 82, 7.5, DIM, 170)

add('<rect x="%.1f" y="%.1f" width="%.1f" height="58" fill="%s"/>'
    % (L + 300, sy + 100, R - (L + 300), ACCENT))
text("bold", "OPEN SOURCE", L + 312, sy + 126, 16.5, BG, 40)
text("regular", "font.netSince.com Project Public License", L + 312, sy + 143, 8, BG, 20)

# ---------------------------------------------------------------- 区块构成条
by = sy + 192
text("bold", "BLOCK COMPOSITION", L, by, 9.5, ACCENT, 200)
text("regular", "%d codepoints across 5 blocks" % cov, R, by, 8.5, DIM, 140, anchor="end")
rule(L, by + 10, R, by + 10, RULE, 0.7)

blocks = [("BASIC LATIN", 0x0020, 0x007E), ("LATIN-1 SUPP.", 0x00A0, 0x00FF),
          ("GEN. PUNCT.", 0x2000, 0x206F), ("CURRENCY", 0x20A0, 0x20CF),
          ("LETTERLIKE", 0x2100, 0x214F)]
counts = []
for name, lo, hi in blocks:
    counts.append(sum(1 for cp in range(lo, hi + 1)
                      if "%04X" % cp in m["glyphs"] or "%04X" % cp in m.get("invisible", {})))
col_w = CW / len(blocks)
col_y = by + 30
for i, ((name, lo, hi), n) in enumerate(zip(blocks, counts)):
    x = L + i * col_w
    if i:
        rule(x - 12, col_y - 14, x - 12, col_y + 42, GRID, 0.5)
    text("bold", "U+%04X" % lo, x, col_y, 8, ACCENT, 100)
    text("regular", name, x, col_y + 13, 7.5, DIM, 120)
    text("bold", str(n), x, col_y + 38, 17, INK, 20)
    add('<rect x="%.1f" y="%.1f" width="%.1f" height="2.5" fill="%s" opacity="0.85"/>'
        % (x, col_y + 46, (col_w - 24) * n / max(counts), ACCENT))

# ---------------------------------------------------------------- 页脚
fy = H - M - 38
rule(L, fy - 20, R, fy - 20, EDGE, 0.9)
text("regular",
     "dataCerebrum Display — Thin / Regular / Bold · %d codepoints · U+%04X—U+%04X"
     % (cov, m["coverage"]["first"], m["coverage"]["last"]), L, fy, 9, INK, 60)
text("regular", "Copyright (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com", L, fy + 15, 8, DIM, 30)
bx = R
seed = kern * 7919 + cov
while bx > R - 170:
    seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
    bar = 1.0 + (seed % 3)
    bx -= bar + 2.6
    add('<rect x="%.1f" y="%.1f" width="%.1f" height="24" fill="%s"/>' % (bx, fy - 18, bar, DIM))

add("</svg>")
dst = ROOT / "docs" / "poster.svg"
dst.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("写出 %s（%d 个元素，%.1f KB）" % (dst, len(out), dst.stat().st_size / 1024))
