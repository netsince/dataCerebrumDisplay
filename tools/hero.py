"""首屏图：1200×630（同时就是 GitHub Social Preview 的尺寸）。

亮/暗两版由 GitHub 的 prefers-color-scheme 切换，深色主题下不再白底刺眼。
文字全部轮廓（HarfBuzz 排版 + 字形路径），没有 <text>。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import poster as P

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "readme"
W, H = 1200, 630

THEMES = {
    "hero.svg": dict(paper="#FAFAF7", ink="#111111", dim="#7A7A75", line="#E2E2DC", acc="#E8382A"),
    "hero-dark.svg": dict(paper="#0A0A0B", ink="#F2F0EA", dim="#71716C", line="#26262A", acc="#FF6A1F"),
}


def covered(s):
    cmap = P.load("regular")["tt"].getBestCmap()
    return "".join(ch for ch in s if ord(ch) in cmap or ch == " ")


def build(name, c):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
             % (W, H, W, H),
             '<rect width="%d" height="%d" fill="%s"/>' % (W, H, c["paper"])]

    def text(weight, s, x, y, size, fill=None, tracking=0, anchor="start"):
        svg, w = P.run_svg(weight, s, x, y, size, tracking=tracking,
                           fill=fill or c["ink"], anchor=anchor)
        parts.append(svg)
        return w

    def rule(x1, y, x2, color=None, w=1.5):
        parts.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"/>'
                     % (x1, y, x2, y, color or c["ink"], w))

    m = json.loads((ROOT / "fonts" / "metrics.json").read_text(encoding="utf-8"))
    cov = m["coverage"]["codepoints"]
    glyphs = len(P.load("regular")["order"]) - 1
    kern = m["kerning"]["pair_count"]

    M = 54
    # 顶部：字标 + 一句话
    text("regular", covered("DISPLAY TYPEFACE"), M, 62, 11, c["dim"], 220)
    text("regular", covered("THIN / REGULAR / BOLD"), W - M, 62, 11, c["dim"], 220, anchor="end")
    rule(M, 76, W - M, c["ink"], 1.5)

    hero = covered("dataCerebrum")
    w0 = P.text_width("bold", hero, 100, -26)
    text("bold", hero, M - 4, 208, 100 * (W - 2 * M + 8) / w0, tracking=-26)

    text("regular", covered("A geometric display face for code, signage and interface."),
         M, 252, 17, c["ink"], -4)

    # 三档字重
    y = 316
    for weight, num in (("thin", "300"), ("regular", "400"), ("bold", "700")):
        text("regular", num, M, y, 10, c["acc"], 140)
        text(weight, covered("Handgloves 0123 §4"), M + 44, y, 26, c["ink"], -6)
        y += 34

    # 右侧：字符集带 + 数字
    rx = 700
    band = [
        ("regular", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", 19),
        ("regular", "abcdefghijklmnopqrstuvwxyz", 19),
        ("regular", "0123456789 .,:;!?'\"()[]{}/\\-–—_+=<>|~^%&*@#", 15),
        ("regular", "€₹₽₿₺₴£¥¢¤§¶™℃℉ΩÅKℓ№ªºµ¼½¾", 15),
        ("regular", "← → ↑ ↓ ↔ ↕ ⇐ ⇒ ◇ ◆ ○ ● ■ □ ▪ ▫", 15),
        ("regular", "┌ ─ ┐ │ ├ ┼ ┤ └ ┴ ┘ ═ ║ ╔ ╗ ╚ ╝", 15),
    ]
    by = 316
    for weight, s, size in band:
        text(weight, covered(s), rx, by, size, c["ink"], 4)
        by += 28

    # 底部：数字 + 许可
    rule(M, H - 96, W - M, c["line"], 1.0)
    facts = [("%d CODEPOINTS" % cov, "U+0020 — U+25FF"),
             ("%d GLYPHS" % glyphs, "9 BLOCKS"),
             ("%d KERN PAIRS" % kern, "COMPRESSED TO CLASSES"),
             ("3 + 1 FONTS", "3 WEIGHTS + DEBUG")]
    x = M
    for big, small in facts:
        text("bold", covered(big), x, H - 58, 13, c["ink"], 60)
        text("regular", covered(small), x, H - 40, 9, c["dim"], 140)
        x += 275

    text("regular", covered("OPEN SOURCE · fnSPPL 1.0 · font.netSince.com"),
         W - M, 276, 9, c["dim"], 120, anchor="end")
    parts.append('<rect x="%d" y="%d" width="120" height="4" fill="%s"/>'
                 % (M, H - 78, c["acc"]))
    parts.append("</svg>")

    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    path.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
    return path


def main():
    for name, theme in THEMES.items():
        print(build(name, theme))


if __name__ == "__main__":
    main()
