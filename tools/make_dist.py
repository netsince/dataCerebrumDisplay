#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_dist.py — 打包发布用的 zip，并打印 release notes。

    python tools/make_dist.py --version 1.000
    python tools/make_dist.py --print-notes --version 1.000

包里只放"用户需要的"：字体、许可、声明、说明、一段可直接粘的 CSS。
体积与码位数从二进制与 metrics 现场读取，不手抄。
"""

from __future__ import annotations

import argparse
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
OUT = ROOT / "dist"

STYLES = [("Thin", 300), ("Regular", 400), ("Bold", 700)]
DEBUG_STEM = "dataCerebrumDisplayDebug-Regular"


def css_snippet() -> str:
    lines = ["/* dataCerebrum Display — paste this next to the font files */"]
    for style, weight in STYLES:
        lines.append(
            '@font-face {\n'
            '  font-family: "dataCerebrum Display";\n'
            '  src: url("dataCerebrumDisplay-%s.woff2") format("woff2"),\n'
            '       url("dataCerebrumDisplay-%s.ttf") format("truetype");\n'
            '  font-weight: %d;\n'
            '  font-style: normal;\n'
            '  font-display: block;\n'
            '}' % (style, style, weight))
    lines.append(
        '/* inspect invisible characters: switch a run to this family */\n'
        '@font-face {\n'
        '  font-family: "dataCerebrum Display Debug";\n'
        '  src: url("%s.woff2") format("woff2");\n'
        '  font-weight: 400;\n'
        '  font-display: block;\n'
        '}' % DEBUG_STEM)
    return "\n\n".join(lines) + "\n"


def collect(version):
    """(包内路径, 磁盘路径) 列表。缺文件就直接报错，不静默跳过。"""
    items = []
    for style, _ in STYLES:
        for ext in (".ttf", ".woff2"):
            name = "dataCerebrumDisplay-%s%s" % (style, ext)
            items.append(("fonts/" + name, FONTS / name))
    for ext in (".ttf", ".woff2"):
        name = DEBUG_STEM + ext
        items.append(("fonts/" + name, FONTS / name))
    for name in ("LICENSE", "NOTICE", "README.md", "CHANGELOG.md"):
        items.append((name, ROOT / name))
    items.append(("fonts/metrics.json", FONTS / "metrics.json"))

    missing = [str(p) for _, p in items if not p.exists()]
    if missing:
        raise SystemExit("打包缺少文件：%s" % ", ".join(missing))
    return items


def facts():
    m = json.loads((FONTS / "metrics.json").read_text(encoding="utf-8"))
    return {
        "codepoints": m["coverage"]["codepoints"],
        "first": m["coverage"]["first"],
        "last": m["coverage"]["last"],
        "glyphs": len(m["glyphs"]),
        "kern": m["kerning"]["pair_count"],
        "blocks": 9,
    }


def build(version):
    f = facts()
    OUT.mkdir(exist_ok=True)
    zip_path = OUT / ("dataCerebrumDisplay-%s.zip" % version)
    readme = (
        "dataCerebrum Display %s\n"
        "======================\n\n"
        "%d codepoints (U+%04X..U+%04X), %d blocks, %d kern pairs.\n"
        "Thin 300 / Regular 400 / Bold 700, plus a debug companion for the 38\n"
        "invisible codepoints.\n\n"
        "Fonts live in fonts/. Paste css/font-face.css next to them, or install the\n"
        ".ttf files and use the family name \"dataCerebrum Display\".\n\n"
        "License: font.netSince.com Project Public License 1.0 (fnSPPL 1.0).\n"
        "The full text is in LICENSE; the license also requires this file and the\n"
        "copyright notice to travel with every copy. \"dataCerebrum Display\" is a\n"
        "Reserved Font Name.\n\n"
        "https://github.com/netsince/dataCerebrumDisplay\n"
        % (version, f["codepoints"], f["first"], f["last"], f["blocks"], f["kern"]))

    # 固定时间戳：同一份源码打出来的 zip 也逐字节一致
    stamp = datetime(2026, 1, 1, tzinfo=timezone.utc).timetuple()[:6]
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in collect(version):
            info = zipfile.ZipInfo.from_file(src, arc)
            info.date_time = stamp
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, src.read_bytes())
        for arc, text in (("css/font-face.css", css_snippet()),
                          ("READ-ME-FIRST.txt", readme)):
            info = zipfile.ZipInfo(arc)
            info.date_time = stamp
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, text.encode("utf-8"))
    return zip_path


def notes(version):
    f = facts()
    return (
        "**dataCerebrum Display %s** — %d codepoints (U+%04X–U+%04X) in %d blocks.\n\n"
        "- **Weights** Thin 300 / Regular 400 / Bold 700, all from one master\n"
        "  (uniform outline offset, per-glyph clamped by geometry), plus a debug\n"
        "  companion that draws the 38 invisible codepoints.\n"
        "- **Kerning** %d pairs, measured from ink gaps and compressed into GPOS\n"
        "  classes.\n"
        "- **Formats** TrueType and WOFF2, byte-reproducible builds.\n\n"
        "The zip contains `fonts/`, `css/font-face.css`, `LICENSE`, `NOTICE`,\n"
        "`CHANGELOG.md` and `fonts/metrics.json` (per-glyph metrics and the kerning\n"
        "class table, so you can audit the spacing without rebuilding).\n\n"
        "License: fnSPPL 1.0 — keep the license and copyright notices with every copy.\n"
        "\"dataCerebrum Display\" is a Reserved Font Name.\n"
        % (version, f["codepoints"], f["first"], f["last"], f["blocks"], f["kern"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="1.000")
    ap.add_argument("--print-notes", action="store_true", help="只打印 release notes")
    ap.add_argument("--notes-out", default=None,
                    help="把 release notes 写成 UTF-8 文件（不要用 shell 重定向："
                         "PowerShell 的 > 会写 UTF-16，gh 读出来是乱码）")
    args = ap.parse_args()
    # --notes-out 是副作用，不是模式：写了 notes 仍然要打包
    if args.notes_out:
        path = Path(args.notes_out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(notes(args.version), encoding="utf-8", newline="\n")
        print(path)
    if args.print_notes:
        print(notes(args.version))
        return
    zip_path = build(args.version)
    print(zip_path)
    print("%.1f KB" % (zip_path.stat().st_size / 1024))


if __name__ == "__main__":
    main()
