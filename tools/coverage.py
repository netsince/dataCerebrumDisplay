#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""coverage.py — 按 Unicode 区块报告当前字体覆盖了多少码位。

    python tools/coverage.py            # 已覆盖的区块 + 未覆盖的计划区块
    python tools/coverage.py --chars    # 同时列出每个码位

读的是 `fonts/metrics.json`（构建产物），不是文档里手抄的数字。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
METRICS = ROOT / "fonts" / "metrics.json"

# 关心的区块（按码位升序）。没列进来的区块会归到「其他」。
BLOCKS = [
    ("Basic Latin", 0x0020, 0x007E, "已交付"),
    ("Latin-1 Supplement", 0x00A0, 0x00FF, "已交付"),
    ("Latin Extended-A", 0x0100, 0x017F, "下一步"),
    ("General Punctuation", 0x2000, 0x206F, "已交付"),
    ("Currency Symbols", 0x20A0, 0x20CF, "下一步"),
    ("Letterlike Symbols", 0x2100, 0x214F, "已交付"),
    ("Arrows", 0x2190, 0x21FF, "T3 等宽"),
    ("Box Drawing", 0x2500, 0x257F, "T3 等宽"),
    ("Block Elements", 0x2580, 0x259F, "T3 等宽"),
    ("Geometric Shapes", 0x25A0, 0x25FF, "T3 等宽"),
]


def load_codepoints():
    if not METRICS.exists():
        raise SystemExit("找不到 %s，先跑 python tools/build_font.py" % METRICS)
    m = json.loads(METRICS.read_text(encoding="utf-8"))
    cps = {int(k, 16) for k in m["glyphs"]}
    cps.add(0x20)          # 空格是合成的，metrics 里没有条目
    cps |= {int(k, 16) for k in m.get("aliases", {})}    # 别名码位（如 NBSP → 空格）
    cps |= {int(k, 16) for k in m.get("invisible", {})}  # 不可见码位（空格 / 格式控制符）
    return cps, m


def show(chars):
    cps, m = load_codepoints()
    font = m["font"]

    print("字体 : %s %s" % (font["family"], font["style"]))
    print("覆盖 : %d 个码位  U+%04X..U+%04X" % (len(cps), min(cps), max(cps)))
    print("字距 : %s / %s，kern %d 对"
          % (font["spacing"], font["bearings"], len(m["kerning"]["pairs"])))
    print()

    header = "%-24s %-14s %6s %6s %5s  %s" % ("区块", "范围", "已覆盖", "区块码位", "占比", "计划")
    print(header)
    print("-" * len(header))

    claimed = set()
    for name, lo, hi, plan in BLOCKS:
        inside = sorted(cp for cp in cps if lo <= cp <= hi)
        claimed.update(inside)
        total = hi - lo + 1
        ratio = "%3.0f%%" % (100.0 * len(inside) / total)
        state = "满" if len(inside) == total else ("—" if not inside else "缺 %d" % (total - len(inside)))
        print("%-24s U+%04X..U+%04X %6d %6d %5s  %s %s"
              % (name, lo, hi, len(inside), total, ratio, plan, state))
        if chars and inside:
            print("    " + " ".join("%s(%04X)" % (chr(c), c) for c in inside))

    outside = sorted(cps - claimed)
    if outside:
        print("%-24s %-14s %6d %6s %5s" % ("其他", "—", len(outside), "—", "—"))
        if chars:
            print("    " + " ".join("%s(%04X)" % (chr(c), c) for c in outside))

    print()
    print("合计 %d 个码位；字形 %d 个（含 .notdef 与空格）" % (len(cps), font["glyph_count"]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="按区块报告字体覆盖")
    ap.add_argument("--chars", action="store_true", help="列出每个码位")
    args = ap.parse_args(argv)
    return show(args.chars)


if __name__ == "__main__":
    sys.exit(main())
