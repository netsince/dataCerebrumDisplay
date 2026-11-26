#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""build_font.py — 把字形数据表编译成真正的 TrueType 字体。

    python tools/build_font.py                     # sources/glyphs -> fonts/*.ttf,*.woff2
    python build_font.py --svg other.svg --upm 2048

产物（全部由本脚本现场生成，不含手抄数字）：
    dist/dataCerebrumDisplay-Regular.ttf    TrueType 轮廓字体
    dist/dataCerebrumDisplay-Regular.woff2  同一字体的 Web 版本
    dist/metrics.json                       每个字形的度量 + 全局度量 + 源文件指纹

坐标换算只有一处：
    设计坐标（y 向下、基线 y=40、大写高 6..40）
        → 字体坐标（y 向上、基线 y=0、每 em = UPM 单位）
    x_font = (x_design - xMin_design) * S + SIDE_BEARING
    y_font = (DESIGN_BASELINE - y_design) * S
其中 S = UPM / EM_UNITS。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from fontTools.agl import UV2AGL
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.roundTools import otRound
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
import numpy as np
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgfont as G  # noqa: E402

# ------------------------------------------------------------------ 常量

UPM = 1000            # 每 em 单位数
DESIGN_BASELINE = 40.0  # 设计坐标里基线的 y（y 轴向下）
EM_UNITS = 50.0       # 每 em 对应的设计坐标高度：基线上方 40 + 下方 10
SIDE_BEARING = 80     # 边距基准（字体单位）；optical 模式下是直边的满额值
SPACE_ADVANCE = 300   # 空格宽度（字体单位）
MONO_CELL = 680       # 等宽模式的字格（= 34 设计单位，正好是字形页的排版窗口）
QUAD_ERR = 0.6        # 三次→二次转换的误差上限（字体单位）

FAMILY = "dataCerebrum Display"
STYLE = "Regular"
VERSION = "Version 1.000"
ASCENDER = 800        # 字体坐标下的上伸
DESCENDER = 200       # 字体坐标下的下伸（正值，写出时为负）

# ------------------------------------------------------------------ 许可
#
# fnSPPL 1.0 §3.3.2(c) 要求：字体这类没有界面的产物，许可证全文与版权声明要随包提供，
# 并在字体元数据里给出可获取全文的 URL。这里就写进 name 表 ID 0 / 13 / 14。
LICENSE_NAME = "font.netSince.com Project Public License (fnSPPL) Version 1"
LICENSE_URL = "https://licenses.netsince.com/fnSPPL-1.0"
COPYRIGHT = "Copyright (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com"

# 固定时间戳（2026-01-01T00:00:00Z）：让同一份源码每次构建出来的字体逐字节一致，
# CI 才能用 `git diff --exit-code fonts/` 证明「提交的产物确实来自提交的源码」。
BUILD_EPOCH = 1767225600

# --------------------------------------------------------------- 字对微调
#
# 光学边距解决「斜边/圆弧旁边该收多少」的一般问题；成对摆放时还有一处残余：
# 按边距摆好后，两个字形之间的**最近墨距**往往大于「左边距 + 右边距」，
# 因为斜边和圆弧的边缘会往后退（A 的斜线、o 的侧面、T 的横末端）。
# kerning 就是把这份多出来的空白收回一部分——比例是排版判断，值由几何量算出来。
KERN_FACTOR = 0.30   # 收回「额外空白」的比例
KERN_MAX = 60        # 单对最多收紧多少（字体单位）
KERN_STEP = 5        # 取整粒度
KERN_IGNORE = 15     # 低于 1.5% em 的调整肉眼不可辨，不进表

# 只有「排印中真会相邻」的字符才做 kern：字母，加上少数会和字母挨着的标点。
# 否则 ´ ⁄ ′ ″ ‾ 这类符号会对全表生成几千个无意义的字对。
KERN_TEXT_PUNCT = set(".,:;!?'\"()[]{}/-–—…‘’“”«»‹›")

# 传统 kern 表（format 0）的长度字段只有 16 位，装不下就得放弃它，只留 GPOS。
LEGACY_KERN_BUDGET = 60000


def kernable(ch):
    return unicodedata.category(ch).startswith("L") or ch in KERN_TEXT_PUNCT


def kern_pair_ok(left, right):
    """至少一侧是字母（标点对不排 kerning），且两侧都在 kern 范围内。"""
    return (kernable(left) and kernable(right)
            and (unicodedata.category(left).startswith("L")
                 or unicodedata.category(right).startswith("L")))


def compute_kerning(entries, metrics, scale):
    """量每对字形的最近墨距，把它超出「边距之和」的部分按比例收回。"""
    from scipy.spatial import cKDTree

    pts = {}
    for entry in entries:
        cp = entry.codepoint
        box = G.bounds(entry.contours())
        if box is None:
            continue
        m = design_matrix(scale, metrics[cp]["lsb"] - box[0] * scale)
        shaped = [c for cs, _ in entry.shapes for c in G.transform_all(cs, m)]
        pts[chr(cp)] = G.sample_outline(shaped, step=4.0)

    trees = {ch: cKDTree(p) for ch, p in pts.items() if len(p)}
    kern = {}
    for left in trees:
        row_l = metrics[ord(left)]
        shift = np.array([row_l["advance"], 0.0])
        for right in trees:
            if left == right or not kern_pair_ok(left, right):
                continue
            nominal = row_l["rsb"] + metrics[ord(right)]["lsb"]
            # 右字形摆在 adv 处：等价于把左字形的点左移 adv 后去查右字形的点云
            measured = float(trees[right].query(pts[left] - shift, k=1)[0].min())
            extra = measured - nominal
            if extra <= KERN_IGNORE:
                continue                       # 没有多余空白，不动它
            value = -int(round(KERN_FACTOR * extra / KERN_STEP) * KERN_STEP)
            value = max(value, -KERN_MAX)
            if -value < KERN_IGNORE:
                continue
            kern[(left, right)] = value
    return dict(sorted(kern.items()))


def build_kern_table(pairs):
    """fontTools 的 kern 表（format 0，水平）。给只认老 kern 表的桌面软件用。"""
    from fontTools.ttLib import newTable
    from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0

    sub = KernTable_format_0()
    sub.coverage = 1          # 水平
    sub.version = 0
    sub.format = 0
    sub.kernTable = dict(pairs)
    kern = newTable("kern")
    kern.version = 0
    kern.kernTables = [sub]
    return kern


def add_gpos_kerning(font, kern_chars):
    """再写一份 GPOS 的 kern 特性：浏览器与现代排版引擎只用 GPOS，不读老 kern 表。"""
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

    lines = ["languagesystem DFLT dflt;", "", "feature kern {"]
    for (left, right), value in sorted(kern_chars.items()):
        lines.append("    pos %s %s %d;" % (glyph_name(ord(left)), glyph_name(ord(right)), value))
    lines.append("} kern;")
    addOpenTypeFeaturesFromString(font, "\n".join(lines))


# 码位别名：这些码位没有自己的轮廓，直接复用已有字形（cmap 一对多）。
ALIASES = {
    0x00A0: 0x0020,   # NO-BREAK SPACE → 空格
}


def glyph_name(cp):
    if cp in UV2AGL:
        return UV2AGL[cp]
    return "uni%04X" % cp


def design_matrix(scale, x_offset):
    """设计坐标 → 字体坐标的仿射矩阵（含 y 翻转）。"""
    return (scale, 0.0, 0.0, -scale, x_offset, DESIGN_BASELINE * scale)


def build_glyph(entry, scale, lsb):
    """返回 (TTGlyph, info)。lsb 是左边界（字体单位），advance 由调用方按字距模型算。"""
    contours = entry.contours()
    box = G.bounds(contours)
    if box is None:
        return TTGlyphPen(None).glyph(), None
    x_min, y_min, x_max, y_max = box
    m = design_matrix(scale, lsb - x_min * scale)

    shaped = []
    for cs, evenodd in entry.shapes:
        moved = G.transform_all(cs, m)
        # 方向在**字体坐标系**里规整：偶数层顺时针（外轮廓），奇数层逆时针（孔）
        shaped.extend(G.normalize_directions(moved))

    pen = TTGlyphPen(None)
    quad = Cu2QuPen(pen, max_err=QUAD_ERR, reverse_direction=False)
    for c in shaped:
        c.draw(quad)
    glyph = pen.glyph()

    box_f = G.bounds(shaped)
    info = {
        "design_bbox": [round(v, 3) for v in (x_min, y_min, x_max, y_max)],
        "ink_width": otRound((x_max - x_min) * scale),
        "contours": len(shaped),
        "box_font": [otRound(v) for v in box_f],
        "lsb": lsb,
    }
    return glyph, info


def side_coverage(entry, side, band):
    """一侧边缘的「墨迹覆盖率」：贴着该侧的细条里有多少面积是墨。

    直边（H 的竖笔）= 1；圆弧（o 的侧面）只有中间那一段 → 小；斜边（A 的尖角）→ 更小。
    """
    x_min, y_min, x_max, y_max = G.bounds(entry.contours())
    if side == "left":
        win = (x_min, y_min, x_min + band, y_max)
    else:
        win = (x_max - band, y_min, x_max, y_max)
    return float(G.coverage(entry.shapes, win, 4, 24, ss=3).mean())


def optical_bearing(entry, side, base, box):
    """按边缘形态给边距：直边满额，圆边收一圈，斜边收得更多。"""
    band = max(0.8, (box[2] - box[0]) * 0.06)
    cov = side_coverage(entry, side, band)
    factor = 0.55 + 0.45 * cov
    return max(otRound(base * 0.5), min(base, otRound(base * factor)))


def build_notdef():
    """.notdef：空心方框，缺字时可见。"""
    outer = G.rect_contours(50, 0, 400, 700)[0]
    inner = G.rect_contours(110, 60, 280, 580)[0]
    pen = TTGlyphPen(None)
    for c in (outer, inner):
        c.draw(pen)
    return pen.glyph()


def font_checksum(path):
    h = hashlib.sha256()
    h.update(Path(path).read_bytes())
    return h.hexdigest()


def repo_path(path, root):
    """Manifest 里只记仓库内的相对路径（正斜杠），否则换台机器构建结果就不一致。"""
    path, root = Path(path), Path(root)
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def main(argv=None):
    ap = argparse.ArgumentParser(description="SVG glyph sheets -> TrueType font")
    root = Path(__file__).resolve().parent.parent
    ap.add_argument("--svg", nargs="+", default=[str(root / "sources" / "glyphs")],
                    help="字形表：文件、目录或若干个路径（目录则读其中所有 *.svg）")
    ap.add_argument("--out", default=str(root / "fonts"))
    ap.add_argument("--sheet-id", default=None,
                    help="只读某个容器内的字形（默认全文档扫描 <g id=\"uXXXX\">）")
    ap.add_argument("--upm", type=int, default=UPM)
    ap.add_argument("--side-bearing", type=int, default=SIDE_BEARING,
                    help="边距基准；optical 模式下是直边的满额值")
    ap.add_argument("--bearings", choices=("uniform", "optical"), default="optical",
                    help="uniform=两边恒定；optical=按边缘形态（直边满额/圆边收/斜边更收）")
    ap.add_argument("--spacing", choices=("proportional", "mono"), default="proportional",
                    help="proportional=按墨迹宽；mono=所有字形同宽（等宽）")
    ap.add_argument("--mono-cell", type=int, default=MONO_CELL, help="等宽模式的字格宽度")
    ap.add_argument("--kern", choices=("on", "off"), default="on",
                    help="比例模式下是否加关键字对 kerning")
    ap.add_argument("--space", type=int, default=SPACE_ADVANCE)
    ap.add_argument("--license-file", default=str(root / "LICENSE"),
                    help="许可证全文（写进 name ID 13）")
    ap.add_argument("--license-url", default=LICENSE_URL, help="许可证 URL（写进 name ID 14）")
    ap.add_argument("--embed-license", choices=("full", "short", "auto"), default="auto",
                    help="full=全文嵌进 name ID 13；short=声明+URL；auto=装得下就全文")
    args = ap.parse_args(argv)

    # 可重复构建：fontTools 的 timestampNow() 认 SOURCE_DATE_EPOCH
    os.environ.setdefault("SOURCE_DATE_EPOCH", str(BUILD_EPOCH))

    scale = args.upm / EM_UNITS
    entries, sheets = G.load_sheets(args.svg, args.sheet_id)
    for path, count in sheets:
        print(f"sheet  : {path}  ({count} glyphs)")
    print(f"glyphs : {len(entries)}  (U+{entries[0].codepoint:04X}..U+{entries[-1].codepoint:04X})")
    print(f"spacing: {args.spacing} / bearings {args.bearings} / base {args.side_bearing}")

    # 字形页里每个字形都只是「平移 + 等比缩放」摆放；顺序或非等比都会让设计坐标失真
    for g in entries:
        a, b, c, d, e, f = G.parse_transform(g.placement)
        if b or c or abs(a - d) > 1e-9 or a <= 0:
            raise SystemExit("glyph U+%04X has non-similarity placement %r"
                             % (g.codepoint, g.placement))

    glyphs = {}
    metrics = {}
    advances = {}

    glyphs[".notdef"] = build_notdef()
    advances[".notdef"] = 500

    space_name = glyph_name(0x20)
    glyphs[space_name] = TTGlyphPen(None).glyph()
    advances[space_name] = args.space

    for entry in entries:
        name = glyph_name(entry.codepoint)
        box = G.bounds(entry.contours())
        if box is None:
            raise SystemExit("glyph U+%04X has no outline" % entry.codepoint)
        ink_font = otRound((box[2] - box[0]) * scale)

        if args.spacing == "mono":
            cell = args.mono_cell
            if ink_font > cell - 16:
                raise SystemExit("U+%04X ink %d > mono cell %d" % (entry.codepoint, ink_font, cell))
            lsb = (cell - ink_font) // 2
        elif args.bearings == "optical":
            lsb = optical_bearing(entry, "left", args.side_bearing, box)
        else:
            lsb = args.side_bearing

        glyph, info = build_glyph(entry, scale, lsb)
        if info is None:
            raise SystemExit("glyph U+%04X has no outline" % entry.codepoint)
        if args.spacing == "mono":
            rsb = args.mono_cell - lsb - info["ink_width"]
            advance = args.mono_cell
        else:
            rsb = (optical_bearing(entry, "right", args.side_bearing, box)
                   if args.bearings == "optical" else args.side_bearing)
            advance = lsb + info["ink_width"] + rsb
        glyphs[name] = glyph
        advances[name] = advance
        metrics[entry.codepoint] = dict(info, name=name, advance=advance, rsb=rsb)

    order = [".notdef", space_name] + [glyph_name(g.codepoint) for g in entries]

    # cmap：空格 + 字形表里的全部码位
    cmap = {0x20: space_name}
    cmap.update({g.codepoint: glyph_name(g.codepoint) for g in entries})
    for src, dst in ALIASES.items():
        if src in cmap:
            raise SystemExit("U+%04X 已有轮廓，不能同时做别名" % src)
        if dst not in cmap:
            raise SystemExit("别名目标 U+%04X 不存在" % dst)
        cmap[src] = cmap[dst]
    if ALIASES:
        print("aliases: " + ", ".join("U+%04X→U+%04X" % kv for kv in sorted(ALIASES.items())))

    # 许可证文本（写进 name ID 13）。
    # 注意：name 表字符串存储的偏移是 uint16，Windows 记录用 UTF-16、再配一份 Mac 记录，
    # 一份 1.1 万字符的许可全文会翻成 30 KB 以上直接溢出（实测 70808 > 65535）。
    # 所以默认 auto：装得下就嵌全文，装不下就写「声明 + 全文位置」，全文由随包的 LICENSE 承担
    # ——这正是 fnSPPL §3.3.2(c) 允许的「同包内提供 plainly named 文件」。
    license_path = Path(args.license_file)
    full_text = license_path.read_text(encoding="utf-8").strip() if license_path.exists() else ""
    short_text = ("%s\n%s\nFull text: see LICENSE in this package, or %s"
                  % (COPYRIGHT, LICENSE_NAME, args.license_url))
    # UTF-16 与 Mac 两份记录相加；留 4 KB 给其他名称字段
    weight = (len(full_text.encode("utf-16-be")) + len(full_text.encode("mac-roman", "replace")))
    fits = bool(full_text) and weight + 4096 <= 65535

    if args.embed_license == "full":
        if not fits:
            raise SystemExit("许可证全文占 %d 字节，超出 name 表的 64 KB 偏移上限；"
                             "改用 --embed-license short（或 auto）" % weight)
        license_text = full_text
    elif args.embed_license == "short":
        license_text = short_text
    else:
        license_text = full_text if fits else short_text
    embedded_mode = "full" if license_text == full_text and full_text else "short"
    if not license_path.exists():
        print("warning: 找不到 %s，name ID 13 只写声明与 URL" % license_path)
    print(f"license    : {embedded_mode}（name ID 13，{len(license_text)} 字符）")

    # 全局度量由轮廓实测得出，不写死
    cap_height = metrics[ord("H")]["box_font"][3]
    x_height = metrics[ord("x")]["box_font"][3]
    ascender_ink = max(m["box_font"][3] for m in metrics.values())
    descender_ink = min(m["box_font"][1] for m in metrics.values())

    fb = FontBuilder(args.upm, isTTF=True)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics({n: (advances[n], getattr(glyphs[n], "xMin", 0)) for n in order})
    fb.setupHorizontalHeader(ascent=otRound(ascender_ink) if ascender_ink > ASCENDER else ASCENDER,
                             descent=-(otRound(-descender_ink) if -descender_ink > DESCENDER else DESCENDER),
                             lineGap=0)
    fb.setupNameTable({
        "familyName": FAMILY,
        "styleName": STYLE,
        "uniqueFontIdentifier": "%s %s; 1.000; DCRB" % (FAMILY, STYLE),
        "fullName": "%s %s" % (FAMILY, STYLE),
        "version": VERSION,
        "psName": FAMILY.replace(" ", "") + "-" + STYLE,
        "copyright": COPYRIGHT,
        "licenseDescription": license_text,
        "licenseInfoURL": args.license_url,
        "manufacturer": "netSince.com",
        "designer": "dataCerebrum",
    })
    fb.setupOS2(
        sTypoAscender=ASCENDER,
        sTypoDescender=-DESCENDER,
        sTypoLineGap=0,
        usWinAscent=max(ASCENDER, ascender_ink),
        usWinDescent=max(DESCENDER, abs(descender_ink)),
        sxHeight=otRound(x_height),
        sCapHeight=otRound(cap_height),
        usWeightClass=400,
        usWidthClass=5,
        fsType=0,               # 可安装嵌入
        # REGULAR；位 7（USE_TYPO_METRICS）需要 OS/2 v4，本字体 v3，行高两边一致故省略
        fsSelection=0x40,
        achVendID="DCRB",
        ulUnicodeRange1=1,      # Basic Latin
        ulCodePageRange1=1,     # Latin-1
        usFirstCharIndex=0x20,
        usLastCharIndex=0x7E,
        usDefaultChar=0,        # .notdef
        usBreakChar=0x20,       # 空格是断词字符
        usMaxContext=1,
        # 上下标/删除线的几何尺寸（字体度量，不是字形测量）
        ySubscriptXSize=650, ySubscriptYSize=600,
        ySubscriptXOffset=0, ySubscriptYOffset=75,
        ySuperscriptXSize=650, ySuperscriptYSize=600,
        ySuperscriptXOffset=0, ySuperscriptYOffset=350,
        yStrikeoutSize=50, yStrikeoutPosition=320,
        sFamilyClass=0,
        panose=dict(bFamilyType=2, bSerifStyle=0, bWeight=5, bProportion=0,
                    bContrast=0, bStrokeVariation=0, bArmStyle=0, bLetterForm=0,
                    bMidline=0, bXHeight=0),
    )
    fb.setupPost(keepGlyphNames=True)
    fb.setupMaxp()

    kern_chars = {}
    legacy_kern = False
    if args.kern == "on" and args.spacing == "proportional":
        kern_chars = compute_kerning(entries, metrics, scale)
        kern_by_name = {(glyph_name(ord(l)), glyph_name(ord(r))): v
                        for (l, r), v in kern_chars.items()}
        add_gpos_kerning(fb.font, kern_chars)
        fb.font["OS/2"].usMaxContext = 2
        # 传统 kern 表可选：装不下就只留 GPOS（现代引擎都读 GPOS）
        budget = len(kern_by_name) * 12 + 1024
        if budget <= LEGACY_KERN_BUDGET:
            fb.font["kern"] = build_kern_table(kern_by_name)
            legacy_kern = True
        else:
            print(f"legacy kern: 跳过（{len(kern_by_name)} 对，估计 {budget} 字节 > "
                  f"{LEGACY_KERN_BUDGET} 上限）；只写 GPOS")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    ttf_path = out_dir / (FAMILY.replace(" ", "") + "-" + STYLE + ".ttf")
    fb.save(str(ttf_path))
    fb.font.flavor = "woff2"
    woff2_path = ttf_path.with_suffix(".woff2")
    fb.save(str(woff2_path))

    manifest = {
        "generated_by": "dc-display-font/tools/build_font.py",
        "sources": [
            {"path": repo_path(path, root),
             "glyphs": count,
             "sha256": font_checksum(path)}
            for path, count in sheets
        ],
        "coverage": {"codepoints": len(cmap),
                     "first": min(cmap), "last": max(cmap)},
        "aliases": {"%04X" % src: cmap[dst] for src, dst in sorted(ALIASES.items())},
        "license": {
            "name": LICENSE_NAME,
            "url": args.license_url,
            "copyright": COPYRIGHT,
            "embedded": {"name_id_0": COPYRIGHT, "name_id_13": args.embed_license,
                         "name_id_14": args.license_url},
        },
        "font": {
            "family": FAMILY,
            "style": STYLE,
            "version": VERSION,
            "units_per_em": args.upm,
            "design_scale": scale,
            "design_baseline": DESIGN_BASELINE,
            "cap_height": otRound(cap_height),
            "x_height": otRound(x_height),
            "ascender": ASCENDER,
            "descender": -DESCENDER,
            "side_bearing": args.side_bearing,
            "spacing": args.spacing,
            "bearings": args.bearings,
            "mono_cell": args.mono_cell if args.spacing == "mono" else None,
            "space_advance": args.space,
            "quad_error": QUAD_ERR,
            "glyph_count": len(order),
            "codepoint_range": [0x20, max(cmap)],
            "ttf_bytes": ttf_path.stat().st_size,
            "woff2_bytes": woff2_path.stat().st_size,
        },
        "kerning": {
            "enabled": bool(kern_chars),
            "note": "光学边距之上再加的关键字对（手工定值，按实测墨迹间隙校准）",
            "legacy_kern_table": legacy_kern,
            "pairs": {"%s%s" % (l, r): v for (l, r), v in kern_chars.items()},
        },
        "glyphs": {
            "%04X" % cp: {"char": chr(cp), "advance": m["advance"], "ink_width": m["ink_width"],
                          "lsb": m["lsb"], "rsb": m["rsb"],
                          "design_bbox": m["design_bbox"], "box_font": m["box_font"],
                          "contours": m["contours"], "name": m["name"]}
            for cp, m in sorted(metrics.items())
        },
    }
    (out_dir / "metrics.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")

    print(f"cap height : {otRound(cap_height)}   x-height: {otRound(x_height)}")
    print(f"asc/desc   : {ASCENDER}/-{DESCENDER}   ink: {ascender_ink:.0f}/{descender_ink:.0f}")
    print(f"kerning    : {len(kern_chars)} 个字对" if kern_chars else "kerning    : 关闭")
    print(f"wrote      : {ttf_path}  ({ttf_path.stat().st_size:,} B)")
    print(f"             {woff2_path}  ({woff2_path.stat().st_size:,} B)")
    print(f"             {out_dir / 'metrics.json'}")


if __name__ == "__main__":
    main()
