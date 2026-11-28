"""海报 003 / SWISS：白底黑字的国际主义风格。

规则（这是风格的一部分，不是随手排版）：
  * 白底、黑字、唯一一个红色强调；不用色块、不用阴影、不用装饰线
  * 12 栏网格，所有元素左对齐到栏，右缘参差
  * 字体层级只靠字号与字距，不靠颜色堆叠
  * 数字与标签用小字号 + 大字距，读数成列对齐
所有文字是轮廓，SVG 里没有 <text>。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import poster as P

ROOT = Path(__file__).resolve().parent.parent

W, H = 1000, 1414
PAPER = "#FAFAF7"
INK = "#111111"
GREY = "#8A8A85"
RED = "#E8382A"

# 12 栏网格
M = 60
COLS, GUT = 12, 16
COLW = (W - 2 * M - (COLS - 1) * GUT) / COLS
PITCH = COLW + GUT

out: list[str] = []


def add(s):
    out.append(s)


def x_of(col):
    return M + col * PITCH


def text(weight, s, x, y, size, fill=INK, tracking=0, anchor="start"):
    svg, w = P.run_svg(weight, s, x, y, size, tracking=tracking, fill=fill, anchor=anchor)
    add(svg)
    return w


def covered(s):
    cmap = P.load("regular")["tt"].getBestCmap()
    return "".join(ch for ch in s if ord(ch) in cmap)


def rule(x1, y, x2, color=INK, w=1.0):
    add('<line x1="%.2f" y1="%d" x2="%.2f" y2="%d" stroke="%s" stroke-width="%.2f"/>'
        % (x1, y, x2, y, color, w))


def label(s, x, y, size=8.5, color=GREY):
    return text("regular", covered(s), x, y, size, color, 170)


def fit(s, target, weight="bold", tracking=-20, weight_scale=100):
    """算出把 s 吃到 target 宽度所需的字号。"""
    _, w0 = P.run_svg(weight, s, 0, 0, weight_scale, tracking=tracking)
    return weight_scale * target / w0


m = json.loads((ROOT / "fonts" / "metrics.json").read_text(encoding="utf-8"))
COV = m["coverage"]["codepoints"]
GLY = len(P.load("regular")["order"]) - 1
KERN = m["kerning"]["pair_count"]

add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
    % (W, H, W, H))
add('<rect width="%d" height="%d" fill="%s"/>' % (W, H, PAPER))

CW = W - 2 * M          # 版心宽

# ------------------------------------------------------------------ 页眉
label("DATA CEREBRUM DISPLAY", M, 54)
label("SPECIMEN 003", x_of(9), 54)
text("regular", covered("2026"), W - M, 54, 9, INK, 170, anchor="end")
rule(M, 66, W - M, INK, 1.2)

# ------------------------------------------------------------------ 主标题
hero = covered("dataCerebrum")
text("bold", hero, M - 4, 208, fit(hero, CW + 8), INK, -22)

# 说明句：Thin，占左侧 7 栏
stmt = ["A geometric display", "typeface for code,", "signage and interface."]
y = 262
for line in stmt:
    text("thin", covered(line), M, y, 29, INK, -10)
    y += 34

# 红色强调：一句断言
text("bold", covered("877 CODEPOINTS"), M, y + 26, 12, RED, 190)

# ------------------------------------------------------------------ 规格列（右侧 4 栏）
specs = [
    ("WEIGHTS", "300 / 400 / 700"),
    ("GLYPHS", str(GLY)),
    ("BLOCKS", "9"),
    ("KERN PAIRS", str(KERN)),
    ("UPM", "1000"),
    ("TERMINAL CELL", "640"),
]
sy = 246
for key, val in specs:
    label(key, x_of(8), sy)
    text("regular", covered(val), W - M, sy, 10.5, INK, 60, anchor="end")
    rule(x_of(8), sy + 7, W - M, "#D8D8D2", 0.6)
    sy += 26

rule(M, 384, W - M, INK, 1.2)

# ------------------------------------------------------------------ 巨字 + 字符集
big = covered("Åa")
text("bold", big, M - 12, 720, 300, INK, -18)
label("ANGSTROM / A WITH RING ABOVE — LOWERCASE A", M, 742)

# 右侧：四行字符集（行距 56，标签放在行上方且留足间隙）
alph = [
    ("BOLD", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", 21),
    ("REGULAR", "abcdefghijklmnopqrstuvwxyz", 21),
    ("REGULAR", "0123456789 .,:;!?'()[]{}/-–—_+=<>|~^%&*@#", 17),
    ("REGULAR", "€₹₽₿₺₴£¥¢¤§¶™℃℉ΩÅKℓ№", 17),
]
ry = 470
for tag, s, size in alph:
    label(tag, x_of(6), ry - 26)
    text("regular", covered(s), x_of(6), ry, size, INK, 4)
    ry += 56

rule(x_of(6), ry - 26, W - M, "#D8D8D2", 0.6)

# 三档字重（右下，成列）
wy = ry + 6
for weight, num in (("thin", "300"), ("regular", "400"), ("bold", "700")):
    label(num, x_of(6), wy - 10)
    text(weight, covered("Handgloves 0123"), x_of(6) + 34, wy, 22, INK, -6)
    wy += 38

# ------------------------------------------------------------------ 字符集场
rule(M, 792, W - M, INK, 1.2)
field = [
    ("regular", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", 26),
    ("regular", "abcdefghijklmnopqrstuvwxyz", 26),
    ("regular", "0123456789 .,:;!?'\"()[]{}/\\-–—_+=<>|~^%&*@#", 24),
    ("regular", "ÀÉÎÕÜßćčđęğİłńňøœřśşťūůÿž Łódź Ħal Qormi", 24),
    ("regular", "€₹₽₿₺₴£¥¢¤§¶†‡‰ ′″‴⁄ ™℃℉ΩÅKℓ№℮ ℄ℇ℈ℏ", 24),
    ("regular", "← → ↑ ↓ ↔ ↕ ⇐ ⇒ ★ ◇ ◆ ○ ● ■ □ ▪ ▫ ▬ ▭ ◾ ◽", 24),
    ("regular", "┌ ─ ┐ │ ├ ┼ ┤ └ ┴ ┘ ═ ║ ╔ ╗ ╚ ╝ ╬ ╱ ╲ ╳", 24),
]
fy = 838
for weight, s, size in field:
    text(weight, covered(s), M, fy, size, INK, 6)
    fy += 38

# ------------------------------------------------------------------ 底部：九块清单（三栏）
by = 1128
rule(M, by - 30, W - M, INK, 1.2)
label("CHARACTER SET — 9 BLOCKS", M, by)
text("regular", covered("U+0020 — U+25FF"), W - M, by, 8.5, INK, 170, anchor="end")

BLOCKS = [
    ("Basic Latin", "0020–007E"), ("Latin-1 Supplement", "00A0–00FF"),
    ("Latin Extended-A", "0100–017F"), ("General Punctuation", "2000–206F"),
    ("Currency Symbols", "20A0–20C0"), ("Letterlike Symbols", "2100–214F"),
    ("Arrows", "2190–21FF"), ("Box Drawing", "2500–257F"),
    ("Geometric Shapes", "25A0–25FF"),
]
per_col = 3
for i, (name, rng) in enumerate(BLOCKS):
    col, row = i // per_col, i % per_col
    x = x_of(0) + col * 4 * PITCH
    y = by + 24 + row * 20
    text("regular", covered(name), x, y, 9.5, INK, 0)
    text("regular", covered(rng), x + 132, y, 9.5, GREY, 40)

# ------------------------------------------------------------------ 页脚
# ------------------------------------------------------------------ 页脚
fy = H - M
rule(M, fy - 30, W - M, INK, 1.2)
text("regular", covered("OPEN SOURCE · fnSPPL 1.0 · font.netSince.com"), M, fy - 8, 9, INK, 130)
text("regular", covered("Copyright (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com"),
     W - M, fy - 8, 8.5, GREY, 30, anchor="end")
add('<rect x="%d" y="%d" width="9" height="9" fill="%s"/>' % (M, fy + 2, RED))

add("</svg>")
dst = ROOT / "docs" / "poster-swiss.svg"
dst.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("写出 %s（%d 个元素，%.1f KB）" % (dst, len(out), dst.stat().st_size / 1024))
