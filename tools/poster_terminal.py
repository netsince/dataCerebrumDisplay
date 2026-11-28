"""海报 002 / TERMINAL EDITION：边框、引导线、分隔线全部用字体自己的制表符拼。

技术上这是对闸门 H 的展示：制表符如果没对格，整张海报的框就会断。
所有的文字仍然是轮廓（HarfBuzz 排版 + 字形路径），SVG 里没有 <text>。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import poster as P

ROOT = Path(__file__).resolve().parent.parent

W, H = 1400, 1000
BG = "#08090A"
INK = "#E9E7E0"
DIM = "#6B6B66"
ACC = "#FF6A1F"      # 警戒橙
ACC2 = "#9BE564"     # 荧光绿
RULE = "#1E1F22"

out: list[str] = []


def add(s):
    out.append(s)


def text(weight, s, x, y, size, fill=INK, tracking=0, anchor="start"):
    svg, w = P.run_svg(weight, s, x, y, size, tracking=tracking, fill=fill, anchor=anchor)
    add(svg)
    return w


def covered(s):
    cmap = P.load("regular")["tt"].getBestCmap()
    return "".join(ch for ch in s if ord(ch) in cmap)


def cell_of(size):
    """终端格子在给定字号下的宽度（字体单位 640 / upm 1000）。"""
    return 0.64 * size


def hrule(x, y, width, size=26, color=INK, char="─"):
    """用制表符画一条横线，按格子数取整。"""
    cw = cell_of(size)
    n = max(1, int(width // cw))
    return text("regular", char * n, x, y, size, color), n * cw


def hframe(x, y, width, size=26, color=INK):
    cw = cell_of(size)
    n = max(1, int((width - 2 * cw) // cw))
    text("regular", "┌" + "─" * n + "┐", x, y, size, color)
    return n * cw + 2 * cw


def box_frame(x, y, cols, rows, size, color=INK, weight="regular"):
    """按格子坐标画一个制表符框：每一段都单独定位，不依赖空格宽度。

    空格是 300 单位、格子是 640 单位，用空格拼内部会让右边框错格——这正是
    闸门 H 在字体层面要防的那件事，海报自己也不能犯。
    """
    cw = cell_of(size)
    top = y
    bottom = y + rows * size
    text(weight, "┌" + "─" * (cols - 2) + "┐", x, top + size * 0.72, size, color)
    text(weight, "└" + "─" * (cols - 2) + "┘", x, bottom + size * 0.72, size, color)
    for i in range(1, rows):
        yy = top + i * size + size * 0.72
        text(weight, "│", x, yy, size, color)
        text(weight, "│", x + (cols - 1) * cw, yy, size, color)
    return cw


def cell_text(s, x, y, size, fill=INK, weight="regular", cells=0):
    """在框内按格子放文字（不依赖 tracking）。"""
    if cells:
        cw = cell_of(size)
        for i, ch in enumerate(s):
            text(weight, ch, x + i * cw, y, size, fill)
    else:
        text(weight, s, x, y, size, fill)


def leader(x, y, width, size=17, color=DIM):
    """目录引导线：用 ┈（轻虚线）铺。"""
    cw = cell_of(size)
    n = max(1, int(width // cw))
    text("regular", "┈" * n, x, y, size, color)
    return n * cw


m = json.loads((ROOT / "fonts" / "metrics.json").read_text(encoding="utf-8"))
COV = m["coverage"]["codepoints"]
GLY = len(P.load("regular")["order"]) - 1
KERN = m["kerning"]["pair_count"]
BLOCKS = 9

add('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
    % (W, H, W, H))
add('<rect width="%d" height="%d" fill="%s"/>' % (W, H, BG))

# ------------------------------------------------------------------ 外框（制表符）
FS = 26                       # 边框字号 → 格子 16.64 px
CW = cell_of(FS)
MX, MY = 28, 28
cols = int((W - 2 * MX) // CW)
rows = int((H - 2 * MY) // (FS * 1.0))
text("regular", "┌" + "─" * (cols - 2) + "┐", MX, MY + FS * 0.72, FS, DIM)
text("regular", "└" + "─" * (cols - 2) + "┘", MX, MY + rows * FS + FS * 0.72, FS, DIM)
for i in range(1, rows):
    y = MY + i * FS + FS * 0.72
    text("regular", "│", MX, y, FS, DIM)
    text("regular", "│", MX + (cols - 1) * CW, y, FS, DIM)

LEFT = MX + int(CW) + 18
RIGHT = W - MX - int(CW) - 18
CWID = RIGHT - LEFT

# ------------------------------------------------------------------ 标题栏
text("bold", covered("DC—002 / TERMINAL EDITION"), LEFT, MY + FS + 26, 15, ACC, 200)
text("regular", covered("dataCerebrum Display"), RIGHT, MY + FS + 26, 13, DIM, 120, anchor="end")
hrule(LEFT, MY + FS + 40, CWID, 20, RULE)

# ------------------------------------------------------------------ 主标题
hero = covered("dataCerebrum")
_, w0 = P.run_svg("bold", hero, 0, 0, 100, tracking=-24)
size = 100 * CWID / w0
text("bold", hero, LEFT, MY + FS + 178, size, INK, -24)

text("thin", covered("BUILT FROM ITS OWN BOXES"), LEFT, MY + FS + 226, 26, ACC2, 240)

# 方块纹理带：制表符 + 方块元素
# ░▒▓ 属于 Block Elements（U+2580–259F），本项目还没导入；用已交付的几何图形作纹理
band = covered("▪▫▬▭◾◽▮▯" * 6)
text("regular", band, LEFT, MY + FS + 268, 30, DIM, 0)

hrule(LEFT, MY + FS + 292, CWID, 20, RULE)

# ------------------------------------------------------------------ 左栏：读数
lx = LEFT
ly = MY + FS + 336
text("bold", covered("READOUT"), lx, ly, 13, ACC, 220)
ly += 30
rows_data = [
    ("CODEPOINTS", str(COV)),
    ("DRAWN GLYPHS", str(GLY)),
    ("BLOCKS", str(BLOCKS)),
    ("KERN PAIRS", "%d → 1669 classes" % KERN),
    ("WEIGHTS", "THIN / REGULAR / BOLD"),
    ("TERMINAL CELL", "640 UNITS"),
    ("DEBUG FONT", "38 CONTROLS"),
]
for key, val in rows_data:
    text("regular", covered(key), lx, ly, 13, DIM, 170)
    vw = text("bold", covered(val), RIGHT - 470, ly, 13, INK, 40, anchor="end")
    used = len(key) * 9.5 + vw + 24
    leader(lx + used, ly - 4, max(20, CWID - 470 - used), 15, RULE)
    ly += 26

# 区块清单：填满左栏下半，同时说明 877 个码位的来源
by2 = ly + 14
text("bold", covered("BLOCKS"), lx, by2, 13, ACC, 220)
by2 += 26
BLOCK_ROWS = [
    ("BASIC LATIN", "0020-007E"),
    ("LATIN-1 SUPPLEMENT", "00A0-00FF"),
    ("LATIN EXTENDED-A", "0100-017F"),
    ("GENERAL PUNCTUATION", "2000-206F"),
    ("CURRENCY SYMBOLS", "20A0-20C0"),
    ("LETTERLIKE SYMBOLS", "2100-214F"),
    ("ARROWS", "2190-21FF"),
    ("BOX DRAWING", "2500-257F"),
    ("GEOMETRIC SHAPES", "25A0-25FF"),
]
for name, rng in BLOCK_ROWS:
    text("regular", covered(name), lx, by2, 11.5, DIM, 150)
    used = len(name) * 8.2
    leader(lx + used + 10, by2 - 3, max(16, 470 - used), 14, RULE)
    text("regular", covered(rng), lx + 480, by2, 11.5, INK, 40)
    by2 += 21

# ------------------------------------------------------------------ 右栏：字重 + 终端演示
rx = RIGHT - 430
ry = MY + FS + 336
text("bold", covered("WEIGHTS"), rx, ry, 13, ACC, 220)
ry += 26
for weight, label in (("thin", "300"), ("regular", "400"), ("bold", "700")):
    text("bold", label, rx, ry, 11, ACC2, 120)
    text(weight, covered("Handgloves §4"), rx + 44, ry + 2, 24, INK, -8)
    ry += 32

ry += 14
text("bold", covered("BOX TILING"), rx, ry, 13, ACC, 220)
ry += 12
# 一个按格子精确拼的方框（内部含分隔线与文字）
bs = 22
bcols, brows = 16, 10
cw = box_frame(rx, ry, bcols, brows, bs, INK)
for r in (2, 4, 6, 8):
    text("regular", "├" + "─" * (bcols - 2) + "┤", rx, ry + r * bs + bs * 0.72, bs, INK)
text("regular", "→", rx + cw, ry + bs * 1.72, bs, ACC2)
text("regular", covered("ARROWS"), rx + cw * 3, ry + bs * 1.72, bs * 0.6, DIM)
text("regular", "╬", rx + cw, ry + bs * 3.72, bs, ACC2)
text("regular", covered("BOX DRAWING"), rx + cw * 3, ry + bs * 3.72, bs * 0.6, DIM)
text("regular", "◇", rx + cw, ry + bs * 5.72, bs, ACC2)
text("regular", covered("GEOMETRIC SHAPES"), rx + cw * 3, ry + bs * 5.72, bs * 0.6, DIM)
text("regular", "€", rx + cw, ry + bs * 7.72, bs, ACC2)
text("regular", covered("CURRENCY"), rx + cw * 3, ry + bs * 7.72, bs * 0.6, DIM)
text("regular", "═", rx + cw, ry + bs * 9.72, bs, ACC2)
text("regular", covered("HEAVY / DOUBLE LINES"), rx + cw * 3, ry + bs * 9.72, bs * 0.6, DIM)

# ------------------------------------------------------------------ 底部
by = H - MY - FS - 78
hrule(LEFT, by, CWID, 20, RULE)
arrows = covered("← → ↑ ↓ ↔ ↕ ⇐ ⇒ ⇑ ⇓ ⟵ ⟶ ⟷ ★")
text("regular", arrows, LEFT, by + 34, 24, DIM, 40)
text("regular", covered("OPEN SOURCE · fnSPPL 1.0 · font.netSince.com"), LEFT, by + 66, 12, INK, 120)
text("regular", covered("Copyright (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com"),
     RIGHT, by + 66, 11, DIM, 40, anchor="end")

add("</svg>")
dst = ROOT / "docs" / "poster-terminal.svg"
dst.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
print("写出 %s（%d 个元素，%.1f KB）" % (dst, len(out), dst.stat().st_size / 1024))
