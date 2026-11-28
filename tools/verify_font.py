#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_font.py — 证明生成的字体确实来自 sources/glyphs 里的那些字形。

四道检查，任何一道不过就以非零码退出：

  A 结构     表齐全、cmap 恰好等于源字形 + 空格、每个字形的 advance 与 lsb 合理
  B 尺寸     从编译产物（glyf 二进制）读出的墨迹包围盒 vs 从参考截图量出的像素包围盒
  C 形状     逐字形 IoU：字体轮廓 vs 浏览器渲染的设计样张（独立渲染器）
  D 回归     重新从磁盘读回 .ttf 渲染整串文本，确认每个可见字符都有墨

参考截图由 build_all.ps1 用 Edge headless 生成（ref/sheet.png），
是本脚本的**独立裁判**：它不是用本仓库的解析器画的，也不是用本仓库的字体画的。

    python verify_font.py            # 全部检查
    python verify_font.py --quick    # 只做 A/D（不需要参考截图）
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from PIL import features

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgfont as G  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FAMILY_STEM = "dataCerebrumDisplay-Regular"
WEIGHT = "regular"          # 由 --weight 设置；决定文件名与源字形的偏移
TTF = ROOT / "fonts" / (FAMILY_STEM + ".ttf")
WOFF2 = ROOT / "fonts" / (FAMILY_STEM + ".woff2")
METRICS = ROOT / "fonts" / "metrics.json"


def set_weight(weight):
    """切换字重：文件名跟着变（metrics 也按字重分文件）。"""
    global WEIGHT, FAMILY_STEM, TTF, WOFF2, METRICS
    styles = {"regular": "Regular", "bold": "Bold", "thin": "Thin"}
    WEIGHT = weight
    FAMILY_STEM = "dataCerebrumDisplay-" + styles[weight]
    TTF = ROOT / "fonts" / (FAMILY_STEM + ".ttf")
    WOFF2 = ROOT / "fonts" / (FAMILY_STEM + ".woff2")
    METRICS = ROOT / "fonts" / ("metrics.json" if weight == "regular"
                                else "metrics-%s.json" % weight)


def set_profile(profile):
    """text=正常字体；debug=只含不可见码位的对照字体（独立 family 与数据表）。"""
    global PROFILE, SOURCES, FAMILY_STEM, TTF, WOFF2, METRICS
    PROFILE = profile
    if profile == "debug":
        FAMILY_STEM = "dataCerebrumDisplayDebug-Regular"
        SOURCES = ROOT / "sources" / "controls"
        TTF = ROOT / "fonts" / (FAMILY_STEM + ".ttf")
        WOFF2 = ROOT / "fonts" / (FAMILY_STEM + ".woff2")
        METRICS = ROOT / "fonts" / "metrics-debug.json"
    else:
        SOURCES = ROOT / "sources" / "glyphs"
        set_weight(WEIGHT)
PROFILE = "text"
SOURCES = ROOT / "sources" / "glyphs"   # 字形数据表目录（可多张）
REF_DIR = ROOT / "docs" / "reference"   # docs/reference/<数据表名>.png

DESIGN_SCALE_IN_SHEET = 0.9   # 字形页里每格的缩放（来自 g 的 transform）
REF_DEVICE_SCALE = 2          # Edge 截图的 --force-device-scale-factor

failures = []
notes = []


def fail(msg):
    failures.append(msg)


def px_per_design():
    return DESIGN_SCALE_IN_SHEET * REF_DEVICE_SCALE


def font_units_per_design(metrics):
    """设计坐标 → 字体单位的比例（build 时用的同一个数，由 metrics 读出）。"""
    return metrics["font"]["design_scale"]


def source_entries():
    """从字形数据表读出字形，并按字重偏移（与构建用同一份 delta 记录）。

    校验不是「和未偏移的母版比」（那对派生字重没有意义），而是「和这个字重应有的几何比」：
    delta 从 metrics.json 读，构建与校验因此不会各算一套。
    """
    entries, _ = G.load_sheets(SOURCES)
    base = {g.codepoint: g for g in entries}
    if not METRICS.exists():
        return base
    m = json.loads(METRICS.read_text(encoding="utf-8"))
    target = m.get("font", {}).get("weight_delta") or 0.0
    import build_font as B

    reduced = m["font"].get("weight_reduced") or {}
    out = {}
    for cp, g in base.items():
        # 终端图形（制表符/箭头/几何图形）在构建时不参与字重偏移——判据与构建同源
        delta = 0.0 if B.is_mono_cell(cp) else reduced.get("%04X" % cp, target)
        # 与构建同一条规则：总是解算（delta 可以是 0），见 build_font.apply_weight 的注释
        shapes = G.offset_shapes(g.shapes, delta)
        out[cp] = G.SheetGlyph(cp, shapes, g.placement, g.sheet,
                               dashed=getattr(g, "dashed", False))
    return out


def alias_targets(metrics):
    """构建声明的码位别名：{码位: 目标字形名}（如 NBSP → space）。"""
    return {int(k, 16): v for k, v in metrics.get("aliases", {}).items()}


def expected_codepoints(metrics=None):
    """字体应当覆盖的码位。

    text ：源字形 + 合成的空格 + 别名码位 + 不可见码位（空格类与零宽格式符）
    debug：只有源字形（它故意不含空格，也没有别名）
    """
    want = set(source_entries())
    if PROFILE == "debug":
        return want
    want |= {0x20}
    if metrics:
        want |= set(alias_targets(metrics))
        want |= {int(k, 16) for k in metrics.get("invisible", {})}
    return want


def check_grid(metrics):
    """H. 终端图形必须精确对格。

    判据看**接口**而不是包围盒：字形伸到格子某条边的部分（端口）必须落在该边的中线上，
    且粗细在容差内——这一条同时覆盖"横线接得上""竖线对得齐"，而 `┬` 这类半高字形的
    包围盒中心本来就不在中线，不能拿 bbox 判。

    advance 必须处处等于格子宽；墨迹可以因加粗向外溢出半个笔画，但不能改变原点。
    """
    import build_font as B

    scale = metrics["font"]["design_scale"]
    cell = B.mono_cell_advance(scale)
    mid_x, mid_y = cell / 2.0, (metrics["font"]["design_baseline"] - 24.0) * scale
    half_band = 20.0 * scale          # 设计 band 高 40 单位 → 上下各 20
    band_lo, band_hi = mid_y - half_band, mid_y + half_band
    max_thick = 130.0         # 端口粗细上限：重线 4.8 设计单位 = 96，加粗再加两侧半个笔画

    font = TTFont(str(TTF))
    cmap, hmtx, glyf = font.getBestCmap(), font["hmtx"].metrics, font["glyf"]
    gs = font.getGlyphSet()
    seen = bad = 0
    wide = []

    def port_ok(mask, axis, edge, want, label, cp, name):
        """检查一条边上的墨迹：整体对称于中线，且每一段笔画都不超过重线太多。

        双线字形（═ ║）在这条边上是两段平行笔画，所以厚度要按段量、中心按整体量。
        """
        line = mask[:, edge] if axis == "v" else mask[edge, :]
        idx = np.where(line)[0]
        if not len(idx):
            return 0                                   # 这一侧没有端口，正常
        runs, start_i = [], idx[0]
        for a, b in zip(idx, idx[1:]):
            if b != a + 1:
                runs.append((start_i, a))
                start_i = b
        runs.append((start_i, idx[-1]))
        if len(runs) > 2:
            fail("H: U+%04X(%s) %s端口有 %d 段墨迹" % (cp, name, label, len(runs)))
            return 1
        bad = 0
        for lo, hi in runs:
            if hi - lo + 1 > max_thick:
                fail("H: U+%04X(%s) %s端口有一段厚 %d 单位" % (cp, name, label, hi - lo + 1))
                bad += 1
        center = (idx.min() + idx.max()) / 2.0
        if abs(center - want) > 14:
            fail("H: U+%04X(%s) %s端口中心 %.0f，应为 %.0f" % (cp, name, label, center, want))
            bad += 1
        return bad

    for cp in sorted(cp for cp in cmap if B.is_mono_cell(cp)):
        name = cmap[cp]
        if name not in glyf or glyf[name].numberOfContours <= 0:
            continue
        seen += 1
        g = glyf[name]
        adv = hmtx[name][0]
        bleed = max(0, -g.xMin) + max(0, g.xMax - cell)
        if adv != cell:
            fail("H: U+%04X(%s) advance=%d，格子应为 %d" % (cp, name, adv, cell))
            bad += 1
            continue
        # 制表符必须贴格（否则拼不上）；箭头与几何图形里有些是"大号"符号
        # （▬ ▭ ▰ ▱ ◯ 的设计宽度 34/36/39 单位 > 格子 32），允许溢出但记下来
        if 0x2571 <= cp <= 0x2573:
            limit = 80          # 对角线端点落在格子角上，加粗后 miter 会伸出去
        elif 0x2500 <= cp <= 0x257F:
            limit = 30          # 制表符必须贴格
        else:
            limit = 200         # 符号：允许设计上的溢出
        if bleed > limit:
            fail("H: U+%04X(%s) 墨迹溢出格子 %d 单位（上限 %d）" % (cp, name, bleed, limit))
            bad += 1
        elif bleed > 30:
            wide.append((cp, bleed))

        # 把字形光栅化到「格子坐标系」：x 0..cell，y 0..2*half_band（y 向上）
        rec = RecordingPen()
        gs[name].draw(rec)
        contours = G.contours_from_recording(rec.value)
        if not contours:
            continue
        cols, rows = int(cell), int(2 * half_band)
        win = (0.0, band_lo, float(cell), band_hi)
        cov = np.array(G.coverage([(contours, False)], win, cols, rows, ss=2))
        mask = cov > 0.5
        if not mask.any():
            continue
        # 端口判据只对制表符成立：只有它们需要和相邻格子拼接。
        # 箭头与几何图形落在格子里即可，本来就不接边（↑ 的箭头尖会碰到上边缘，但那不是端口）。
        if cp in (0x2571, 0x2572, 0x2573):
            # 对角线：墨迹要基本横跨整格。用覆盖率判而不是"精确贴角"——加粗会让
            # miter 端点外伸、变细会让端点内缩，两者都改变 bbox，但都仍是角到角
            cov_w = (g.xMax - g.xMin) / float(cell)
            cov_h = (g.yMax - g.yMin) / float(band_hi - band_lo)
            if cov_w < 0.85 or cov_h < 0.85:
                fail("H: U+%04X(%s) 对角线只覆盖格子 %.0f%% × %.0f%%"
                     % (cp, name, cov_w * 100, cov_h * 100))
                bad += 1
        elif 0x2500 <= cp <= 0x257F:
            y_mid_row = (rows - 1) / 2.0
            bad += port_ok(mask, "v", 0, y_mid_row, "左", cp, name)
            bad += port_ok(mask, "v", cols - 1, y_mid_row, "右", cp, name)
            bad += port_ok(mask, "h", 0, mid_x, "下", cp, name)
            bad += port_ok(mask, "h", rows - 1, mid_x, "上", cp, name)
    font.close()
    if wide:
        notes.append("H: %d 个符号按设计画得比格子宽（%s），它们是独立符号、不参与拼接"
                     % (len(wide), ", ".join("U+%04X 溢出 %d" % w for w in wide)))
    return {"glyphs": seen, "cell": cell, "bad": bad, "wide": len(wide)}


def check_canonical(metrics):
    """G. 规范等价字符的字形必须逐项一致（包围盒 + advance）。

    等价关系从 Unicode 数据推导（NFD 相同），所以以后加希腊文（Ω/OHM SIGN）之类
    的区块时这条检查自动覆盖，不需要维护清单。

    只对正文产物成立：debug 对照字体按设计稿把 U+2000/U+2002 画成了不同的示意图
    （Unicode 认为二者规范等价、宽度也确实相同），但那是显示用途，不参与排版判断。
    """
    if PROFILE == "debug":
        return 0
    glyphs = metrics["glyphs"]
    groups = G.canonical_groups([int(k, 16) for k in glyphs])
    for group in groups:
        head = glyphs["%04X" % group[0]]
        for cp in group[1:]:
            peer = glyphs["%04X" % cp]
            label = "/".join("U+%04X" % c for c in group)
            if head["advance"] != peer["advance"]:
                fail("G: %s advance %d vs %d 不一致"
                     % (label, head["advance"], peer["advance"]))
            if head["box_font"] != peer["box_font"]:
                fail("G: %s 包围盒 %s vs %s 不一致"
                     % (label, head["box_font"], peer["box_font"]))
    return len(groups)


def invisible_expectations():
    """把构建用的表解成 {码位: advance}。

    锚点（"和数字同宽"这类语义）在 text 字重里取字体自己的 advance；debug 字体没有
    数字，就取 text 字重的 metrics —— 与构建时同一条回落规则。
    这样表改了、字体没跟上，这里会红，而不是两边各写一份数字互相印证。
    """
    import build_font as B

    if PROFILE == "debug":
        ref = json.loads((ROOT / "fonts" / "metrics.json").read_text(encoding="utf-8"))

        def advance_of(cp):
            key = "%04X" % cp
            if key not in ref["glyphs"]:
                raise SystemExit("text 字重的 metrics 里没有锚点 U+%04X" % cp)
            return ref["glyphs"][key]["advance"]

        return B.invisible_advances(ref["font"]["units_per_em"], advance_of), B.UNENCODED

    font = TTFont(str(TTF))
    cmap = font.getBestCmap()
    hmtx = font["hmtx"].metrics

    def advance_of(cp):
        if cp not in cmap:
            raise SystemExit("锚点 U+%04X 不在字体里，无法解析不可见码位的宽度" % cp)
        return hmtx[cmap[cp]][0]

    try:
        return B.invisible_advances(font["head"].unitsPerEm, advance_of), B.UNENCODED
    finally:
        font.close()


def check_invisible(metrics):
    """F. 不可见码位：必须无轮廓，advance 必须等于 INVISIBLE_SPACES/ZERO_WIDTH 的值。"""
    font = TTFont(str(TTF))
    cmap = font.getBestCmap()
    hmtx = font["hmtx"].metrics
    glyf = font["glyf"]
    expect, unencoded = invisible_expectations()

    if PROFILE == "debug":
        # 对照字体：这些码位**应该**有可见方框，宽度按表（零宽项按墨迹，属显示例外）
        for cp in sorted(expect):
            if cp not in cmap:
                fail("F: debug 字体缺 U+%04X" % cp)
                continue
            if expect[cp] > 0 and hmtx[cmap[cp]][0] != expect[cp]:
                fail("F: debug U+%04X advance=%d，应为 %d"
                     % (cp, hmtx[cmap[cp]][0], expect[cp]))
        font.close()
        return len(expect)

    for cp, want in sorted(expect.items()):
        if cp not in cmap:
            fail("F: 缺不可见码位 U+%04X" % cp)
            continue
        name = cmap[cp]
        if glyf[name].numberOfContours > 0:
            fail("F: U+%04X(%s) 是不可见码位，却带了轮廓" % (cp, name))
        if hmtx[name][0] != want:
            fail("F: U+%04X advance=%d，应为 %d" % (cp, hmtx[name][0], want))
    for cp in unencoded:
        if cp in cmap:
            fail("F: U+%04X 不该编码（%s）" % (cp, unencoded[cp]))
    font.close()
    return len(expect)


def check_structure(metrics):
    """A. 结构。"""
    font = TTFont(str(TTF))
    for tag in ("head", "hhea", "hmtx", "maxp", "cmap", "name", "OS/2", "post", "glyf", "loca"):
        if tag not in font:
            fail("A: 缺少 %s 表" % tag)
    upm = font["head"].unitsPerEm
    if upm != metrics["font"]["units_per_em"]:
        fail("A: head.unitsPerEm=%s 与 metrics 不符" % upm)

    cmap = font.getBestCmap()
    want = expected_codepoints(metrics)
    got = {cp for cp in cmap if cp in want}
    if got != want:
        fail("A: cmap 缺 %s 多 %s" % (sorted(map(hex, want - got)), sorted(map(hex, got - want))))
    extra = sorted(cp for cp in cmap if cp not in want)
    if extra:
        notes.append("cmap 还映射了额外码位: %s" % [hex(c) for c in extra][:8])

    hmtx = font["hmtx"].metrics
    glyf = font["glyf"]
    aliases = alias_targets(metrics)
    # 不可见码位（空格类 + 零宽格式符）由 F 检查负责：它们本就该没有轮廓、宽度也有专门口径
    invisible = {int(k, 16) for k in metrics.get("invisible", {})}
    for cp in sorted(want - invisible):
        name = cmap.get(cp)
        adv, lsb = hmtx[name]
        if adv <= 0:
            fail("A: U+%04X(%s) advance=%d 非法" % (cp, name, adv))
        glyph = glyf[name]
        if cp in aliases or cp == 0x20:
            # 别名与空格共用字形：不该有轮廓，且 advance 必须和来源一致
            if glyph.numberOfContours > 0:
                fail("A: U+%04X 是别名/空格，却带了轮廓" % cp)
            continue
        if glyph.numberOfContours <= 0:
            fail("A: U+%04X(%s) 没有轮廓" % (cp, name))
        if glyph.xMax - glyph.xMin <= 0:
            fail("A: U+%04X(%s) 墨迹宽度为 0" % (cp, name))
        if lsb != glyph.xMin:
            fail("A: U+%04X(%s) hmtx.lsb=%d 与 glyf.xMin=%d 不一致" % (cp, name, lsb, glyph.xMin))
    # 名称：debug 字体是独立 family
    names = font["name"].getDebugName
    want_family = "dataCerebrum Display Debug" if PROFILE == "debug" else "dataCerebrum Display"
    if names(1) != want_family:
        fail("A: name[1]=%r，应为 %r" % (names(1), want_family))
    if PROFILE != "debug" and (font["OS/2"].sCapHeight <= 0 or font["OS/2"].sxHeight <= 0):
        fail("A: OS/2 cap/x height 未设置")

    # 许可证元数据：fnSPPL §3.3.2(c) 要求字体自带声明与可获取全文的 URL
    license_desc = names(13) or ""
    license_url = names(14) or ""
    if "fnSPPL" not in license_desc and "netSince" not in license_desc:
        fail("A: name ID 13 没有许可证声明：%r" % license_desc[:60])
    if not license_url.startswith("http"):
        fail("A: name ID 14 不是 URL：%r" % license_url[:60])
    if "Copyright" not in (names(0) or ""):
        fail("A: name ID 0 缺少版权声明")
    font.close()


def placement_of(glyph):
    """字形在自己那张表里的版面摆放（截图坐标 = 摆放结果 × REF_DEVICE_SCALE）。"""
    return G.parse_transform(glyph.placement)


def sheet_stem(path):
    return Path(path).stem


def reference_image(stem, cache={}):
    """某张数据表的参考渲染；没有就返回 None（该表跳过 C1b/C2）。"""
    if stem not in cache:
        path = REF_DIR / (stem + ".png")
        cache[stem] = np.array(Image.open(path).convert("L")) if path.exists() else None
    return cache[stem]


def ref_window(box, placement, pad=4.0):
    """设计坐标包围盒 → 参考截图里的像素窗口。

    截图坐标 = (字形页坐标) × REF_DEVICE_SCALE；字形页坐标 = translate + scale × 设计坐标。
    pad 是设计单位，给足余量以免裁掉笔画，同时远小于格距（≥71 设计单位）。
    """
    a, _b, _c, _d, e, f = placement
    s = REF_DEVICE_SCALE
    x0 = (e + a * (box[0] - pad)) * s
    x1 = (e + a * (box[2] + pad)) * s
    y0 = (f + a * (box[1] - pad)) * s
    y1 = (f + a * (box[3] + pad)) * s
    return x0, y0, x1, y1


def ink_bbox(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def strip_lines(arr_bool):
    """表格线不参与比较：整行/整列几乎全墨的像素一律视为背景。

    用整张截图的统计来做，所以 '_' '—' 这类本身就接近满宽的字形不会被误删。
    """
    rows = arr_bool.sum(axis=1) / arr_bool.shape[1]
    cols = arr_bool.sum(axis=0) / arr_bool.shape[0]
    return rows > 0.9, cols > 0.9


def clean_sheet(arr):
    dark = arr < 128
    line_rows, line_cols = strip_lines(dark)
    clean = arr.copy()
    clean[line_rows, :] = 255
    clean[:, line_cols] = 255
    return clean, int(line_rows.sum()), int(line_cols.sum())


def check_rasterizer():
    """S. 光栅化器自检：用解析答案已知的图形验证填充规则。

    这是校验脚本的校验——如果覆盖率实现坏了，这里先红，而不是让 B/C 给出误导性结论。
    """
    def cov(shapes, win=(0, 0, 10, 10), n=10, ss=2):
        return np.array(G.coverage(shapes, win, n, n, ss))

    sq = G.rect_contours(0, 0, 10, 10)
    inner = G.rect_contours(3, 3, 4, 4)

    c = cov([(sq, False)])
    if abs(c.mean() - 1.0) > 1e-9:
        fail("S: 实心正方形覆盖率 %.3f（应为 1）" % c.mean())

    c = cov([(sq + inner, False)])          # 同向：非零绕数下仍是实心
    if abs(c.mean() - 1.0) > 1e-9:
        fail("S: 同向嵌套在非零规则下被挖空（%.3f）" % c.mean())

    c = cov([(sq + inner, True)])           # 奇偶：中间应为孔
    if c[5, 5] != 0.0 or c[0, 0] != 1.0:
        fail("S: 奇偶规则挖孔失败（中心 %.2f 边缘 %.2f）" % (c[5, 5], c[0, 0]))

    c = cov([(G.normalize_directions(sq + inner), False)])
    if c[5, 5] != 0.0 or c[0, 0] != 1.0:
        fail("S: 方向规整后挖孔失败（中心 %.2f 边缘 %.2f）" % (c[5, 5], c[0, 0]))

    # 圆：面积应接近 πr²（用高分辨率覆盖率求和近似）
    circ = G.circle_contours(0, 0, 5)
    c = cov([(circ, False)], (-5, -5, 5, 5), 40, 4)
    want = math.pi * 25 * (40 * 40) / (10 * 10)
    if abs(c.sum() - want) / want > 0.01:
        fail("S: 圆面积 %.1f vs 解析 %.1f" % (c.sum(), want))


def glyph_lsb(cp, metrics):
    """该字形左侧边距（字体单位）。字距模型可以逐字形不同，所以从 metrics 里取。"""
    return metrics["glyphs"]["%04X" % cp]["lsb"]


def glyph_affine(placement, x_min_design, lsb, metrics):
    """字体单位 → 参考截图像素 的仿射矩阵（含 y 翻转）。

    字体里这一侧墨迹从 x=lsb 开始、基线在 y=0；设计里墨迹从 x_min_design 开始、
    基线在 y=design_baseline。把这两个对应关系接起来，就得到逐像素配准的映射。
    """
    a, _b, _c, _d, e, f = placement
    scale = metrics["font"]["design_scale"]
    baseline = metrics["font"]["design_baseline"]
    k = REF_DEVICE_SCALE * a / scale
    cx = REF_DEVICE_SCALE * (e + a * (x_min_design - lsb / scale))
    cy = REF_DEVICE_SCALE * (f + a * baseline)
    return (k, 0.0, 0.0, -k, cx, cy)


def design_to_font_affine(placement, x_min_design, lsb, metrics):
    """设计坐标 → 字体单位（与 build_font.py 完全同一套换算）。"""
    scale = metrics["font"]["design_scale"]
    baseline = metrics["font"]["design_baseline"]
    return (scale, 0.0, 0.0, -scale, lsb - x_min_design * scale, baseline * scale)


def design_affine(placement):
    """设计坐标 → 参考截图像素。"""
    a, _b, _c, _d, e, f = placement
    s = REF_DEVICE_SCALE
    return (a * s, 0.0, 0.0, a * s, e * s, f * s)


def glyph_pixel_window(box_design, placement, pad=3):
    """设计包围盒 → 参考截图里的整数像素窗口。"""
    a, _b, _c, _d, e, f = placement
    s = REF_DEVICE_SCALE
    return (int(np.floor((e + a * box_design[0]) * s - pad)),
            int(np.floor((f + a * box_design[1]) * s - pad)),
            int(np.ceil((e + a * box_design[2]) * s + pad)),
            int(np.ceil((f + a * box_design[3]) * s + pad)))


def iou_masks(a, b):
    u = np.logical_or(a, b).sum()
    return float(np.logical_and(a, b).sum() / u) if u else 0.0


def iou_shift(a, b, dx, dy):
    """把 b 平移 (dx, dy) 后与 a 在重叠区域算 IoU。"""
    h, w = a.shape
    bx0, bx1 = max(0, -dx), min(w, w - dx)
    by0, by1 = max(0, -dy), min(h, h - dy)
    if bx1 <= bx0 or by1 <= by0:
        return 0.0
    ax0, ay0 = bx0 + dx, by0 + dy
    return iou_masks(a[ay0:ay0 + (by1 - by0), ax0:ax0 + (bx1 - bx0)],
                     b[by0:by1, bx0:bx1])


def sample_outline(contours, step=0.5, flat_tol=0.1):
    """沿轮廓按弧长均匀取点（字体单位），用于量轮廓之间的偏差。"""
    pts = []
    for c in contours:
        poly = c.flattened(flat_tol)
        n = len(poly)
        if n < 2:
            continue
        for k in range(n):
            ax, ay = poly[k]
            bx, by = poly[(k + 1) % n]
            d = math.hypot(bx - ax, by - ay)
            steps = max(1, int(math.ceil(d / step)))
            for t in range(steps):
                u = t / float(steps)
                pts.append((ax + (bx - ax) * u, ay + (by - ay) * u))
    return np.array(pts, dtype=float) if pts else np.zeros((0, 2))


def outline_deviation(pa, pb):
    """两组轮廓采样点之间的对称最大最近距离（离散 Hausdorff，KD 树加速）。"""
    if len(pa) == 0 or len(pb) == 0:
        return float("inf")
    wa = cKDTree(pa).query(pb, k=1)[0].max()
    wb = cKDTree(pb).query(pa, k=1)[0].max()
    return float(max(wa, wb))


def compare_glyph(cp, entry, placement, arr, metrics, ctx):
    """单个字形：映射精确性 + 轮廓一致性 + 与浏览器渲染的一致性。"""
    glyph_set, cmap, hmtx = ctx
    box_design = G.bounds(entry.contours())
    if box_design is None:
        fail("B: U+%04X 在设计里没有轮廓" % cp)
        return None

    X0, Y0, X1, Y1 = glyph_pixel_window(box_design, placement)
    window = (X0, Y0, X1, Y1)
    cols, nrows = X1 - X0, Y1 - Y0
    ref_cov = (255.0 - arr[max(0, Y0):Y1, max(0, X0):X1]) / 255.0

    rec = RecordingPen()
    glyph_set[cmap[cp]].draw(rec)
    contours_f = G.contours_from_recording(rec.value)
    gbox = G.bounds(contours_f)
    if gbox is None:
        fail("B: U+%04X 编译后没有轮廓" % cp)
        return None

    # --- B：字体单位的包围盒必须等于「设计包围盒 × scale + 该字形的 lsb」，误差 ≤2 单位
    scale = metrics["font"]["design_scale"]
    baseline = metrics["font"]["design_baseline"]
    lsb = glyph_lsb(cp, metrics)
    want_box = (lsb,
                (baseline - box_design[3]) * scale,
                lsb + (box_design[2] - box_design[0]) * scale,
                (baseline - box_design[1]) * scale)
    for got, want, axis in zip(gbox, want_box, "x0 y0 x1 y1".split()):
        if abs(got - want) > 2.0:
            fail("B: U+%04X %s=%.1f vs 应有 %.1f" % (cp, axis, got, want))

    # --- C1：把源 SVG 轮廓换算到字体单位，量两条轮廓线的最大偏差
    to_font = design_to_font_affine(placement, box_design[0], lsb, metrics)
    svg_font_contours = [c for cs, _ in entry.shapes for c in G.transform_all(cs, to_font)]
    dev = outline_deviation(sample_outline(svg_font_contours), sample_outline(contours_f))
    if dev > 2.0:
        fail("C1: U+%04X(%r) 轮廓最大偏差 %.2f 单位" % (cp, chr(cp), dev))

    # --- C1b：与源几何在同网格上比覆盖率（能抓住填充规则错误，如孔被填死）
    # 两边都是矢量，不必绑定参考图的分辨率：网格按字形大小自适应——小字形（上标数字、
    # 小写带重音）在 1 格 = 0.5 设计单位下只有两三格宽，量化噪声会盖过真实差异。
    span = max(box_design[2] - box_design[0], box_design[3] - box_design[1])
    factor = 2 if span >= 14 else 4
    c1_cols, c1_rows = cols * factor, nrows * factor
    svg_affine = design_affine(placement)
    shapes = [(G.transform_all(cs, svg_affine), odd) for cs, odd in entry.shapes]
    svg_cov = np.array(G.coverage(shapes, window, c1_cols, c1_rows, ss=4))
    m = glyph_affine(placement, box_design[0], lsb, metrics)
    font_cov = np.array(G.coverage([(G.transform_all(contours_f, m), False)],
                                   window, c1_cols, c1_rows, ss=4))
    # 参考网格上的同一字形，供 C2 与对照图使用
    font_cov_ref = np.array(G.coverage([(G.transform_all(contours_f, m), False)],
                                       window, cols, nrows, ss=4))
    c1 = iou_masks(svg_cov > 0.5, font_cov > 0.5)
    # 终端图形是刻意画成细线的（制表线 2.4 设计单位），整数坐标取整在 1.2 单位的笔画上
    # 就是 ±40% 的相对误差；它们的几何精度由闸门 H 负责
    thin = False
    try:
        import build_font as _B
        thin = _B.is_mono_cell(cp)
    except Exception:                                            # noqa: BLE001
        pass
    gate = 0.92 if thin else 0.95
    if c1 < gate:
        fail("C1b: U+%04X(%r) 与源几何 IoU=%.4f 过低（阈值 %.2f）" % (cp, chr(cp), c1, gate))

    # --- C2：与浏览器渲染比。参考渲染是母版设计稿的截图，派生字重没有对应参考，
    #     所以这一项对 thin/bold 不适用（不是"通过"，是"不适用"）。
    #     终端细线字形也不适用：见下方 notes 的说明，几何精度由闸门 H 负责。
    dashed = bool(getattr(entry, "dashed", False))
    if WEIGHT != "regular" or thin or dashed:
        return {"cp": cp, "char": chr(cp), "deviation": dev, "svg_iou": c1,
                "browser_iou": float("nan"), "phase": (0, 0),
                "font_units": (round(gbox[2] - gbox[0], 1), round(gbox[3] - gbox[1], 1)),
                "advance": hmtx[cmap[cp]][0],
                "ref_cov": ref_cov, "font_cov": font_cov_ref, "svg_cov": svg_cov}

    # --- C2：与浏览器渲染比，允许亚像素相位
    # 整数相位用平移掩膜的方式扫（便宜）；iou_shift 是「把字体掩膜平移 (dx,dy)」，
    # 等价于「采样窗口平移 (-dx,-dy)」，细化时必须换算回来，否则越找越偏。
    fmask = font_cov_ref > 0.5
    rmask = ref_cov > 0.5
    best, best_shift = 0.0, (0, 0)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            v = iou_shift(rmask, fmask, dx, dy)
            if v > best:
                best, best_shift = v, (dx, dy)

    # 细笔画落在半像素/四分之一像素上时，整数相位不够用；只在不够好时做亚像素细化
    if best < 0.95:
        bx, by = -best_shift[0], -best_shift[1]      # 换成窗口偏移
        for fy in (-0.5, -0.25, 0.0, 0.25, 0.5):
            for fx in (-0.5, -0.25, 0.0, 0.25, 0.5):
                ox, oy = X0 + bx + fx, Y0 + by + fy
                cov = np.array(G.coverage([(G.transform_all(contours_f, m), False)],
                                          (ox, oy, ox + cols, oy + nrows), cols, nrows, ss=4))
                v = iou_masks(rmask, cov > 0.5)
                if v > best:
                    best, best_shift = v, (bx + fx, by + fy)

    if best < 0.85:
        fail("C2: U+%04X(%r) 与浏览器渲染重叠率 %.3f 过低" % (cp, chr(cp), best))

    # 面积（用高分辨率覆盖率的和近似），用于抓「孔被填死」这类错误
    # 形状一致性看「平均覆盖率差」，而不是总墨量差：字体坐标是整数，每条边最多被取整
    # ±0.5 单位，误差与边缘总长成正比而与面积无关——窄笔多的小字形（₶ ₽）总墨量会差
    # 3~4%，但形状其实没错（IoU 0.958、轮廓偏差 0.65 单位）。真正的错误（填充规则反了、
    # 丢轮廓）会在平均覆盖率上留下 5% 以上的痕迹。
    area_svg = float(svg_cov.sum())
    area_font = float(font_cov.sum())
    mean_diff = float(np.abs(svg_cov - font_cov).mean())
    if mean_diff > 0.02:
        fail("C1b: U+%04X(%r) 覆盖率平均偏差 %.3f（上限 0.02），总墨量差 %.1f%%"
             % (cp, chr(cp), mean_diff,
                100 * abs(area_font - area_svg) / max(area_svg, 1)))

    return {"cp": cp, "char": chr(cp), "deviation": dev, "svg_iou": c1,
            "browser_iou": best, "phase": best_shift,
            "font_units": (round(gbox[2] - gbox[0], 1), round(gbox[3] - gbox[1], 1)),
            "advance": hmtx[cmap[cp]][0],
            "ref_cov": ref_cov, "font_cov": font_cov_ref, "svg_cov": svg_cov}


def check_sizes_and_shapes(metrics):
    """B/C：把编译产物与「源字形」「浏览器渲染的设计样张」分别对齐。"""
    if not REF_DIR.exists():
        notes.append("B/C 跳过：没有参考图目录 %s" % REF_DIR)
        return None

    font = TTFont(str(TTF))
    ctx = (font.getGlyphSet(), font.getBestCmap(), font["hmtx"].metrics)
    entries = source_entries()

    rows, skipped, used = [], 0, set()
    for cp in sorted(entries):
        if cp == 0x20:
            continue
        g = entries[cp]
        stem = sheet_stem(g.sheet)
        arr = reference_image(stem)
        if arr is None:
            skipped += 1
            continue
        used.add(stem)
        row = compare_glyph(cp, g, placement_of(g), arr, metrics, ctx)
        if row is not None:
            rows.append(row)
    font.close()
    if used:
        notes.append("C1b/C2 参考图：%s" % ", ".join(sorted(used)))
    try:
        import build_font as _B
        mono = [cp for cp in source_entries() if _B.is_mono_cell(cp)]
    except Exception:                                            # noqa: BLE001
        mono = []
    dashed_glyphs = [e.codepoint for e in source_entries().values()
                     if getattr(e, "dashed", False)]
    if dashed_glyphs:
        notes.append("C2 跳过 %d 个含虚线的字形（%s）：虚线相位由渲染器决定，"
                     "像素重叠率不可比，几何仍由 C1/C1b 覆盖"
                     % (len(dashed_glyphs), ", ".join("U+%04X" % c for c in dashed_glyphs[:6])))
    if mono:
        notes.append("C2 跳过 %d 个终端细线字形（制表符/箭头/几何图形）：像素重叠率对 2.4 "
                     "单位的线没有分辨力，它们的对格由闸门 H 负责" % len(mono))
    if WEIGHT != "regular":
        delta = metrics["font"].get("weight_delta")
        notes.append("B/C1/C1b 对照的是「%s 字重应有的几何」（母版偏移 %+.2f）"
                     % (WEIGHT, delta or 0.0))
    if skipped:
        notes.append("C1b/C2 跳过 %d 个字形：所在数据表没有 docs/reference/*.png" % skipped)
    if not rows:
        fail("C: 没有任何字形能做几何比对（缺参考图？）")
    return rows


def check_roundtrip(metrics):
    """D. 重新读盘、用真实光栅器（FreeType）渲染整串文本。"""
    font = ImageFont.truetype(str(TTF), 48)
    chars = "".join(chr(c) for c in sorted(expected_codepoints() - {0x20}))
    need = int(font.getlength(chars)) + 40
    img = Image.new("L", (max(need, 200), 90), 255)
    ImageDraw.Draw(img).text((10, 10), chars, font=font, fill=0)
    arr = np.array(img) < 128
    cols = arr.sum(axis=0)
    if cols[:5].any() or cols[-5:].any():
        fail("D: 文本渲染触到画布边缘，advance 可能过大")
    ink = int(arr.sum())
    if ink < 30 * len(chars):
        fail("D: 整串渲染墨量异常 %d（%d 个字形）" % (ink, len(chars)))

    # 「空格不能有墨」只对包含 U+0020 的字体成立；debug 对照字体故意不含空格
    if 0x20 in TTFont(str(TTF)).getBestCmap():
        blank = Image.new("L", (60, 60), 255)
        ImageDraw.Draw(blank).text((10, 10), " ", font=font, fill=0)
        if (np.array(blank) < 128).any():
            fail("D: 空格有墨")

    if not WOFF2.exists():
        fail("D: 缺少 woff2")
        return ink
    woff = TTFont(str(WOFF2))
    ttf = TTFont(str(TTF))
    if woff.getGlyphOrder() != ttf.getGlyphOrder():
        fail("D: woff2 字形顺序与 ttf 不一致")
    if sorted(woff.getBestCmap()) != sorted(ttf.getBestCmap()):
        fail("D: woff2 cmap 与 ttf 不一致")
    woff.close()
    ttf.close()
    return ink


def gpos_kern_pairs(font):
    """把 GPOS 里的 kern 特性还原成 {(左名, 右名): 值}。PairPos format 1 / 2 都读。"""
    if "GPOS" not in font:
        return None, "缺少 GPOS（浏览器与现代引擎只认 GPOS，会忽略老 kern 表）"
    table = font["GPOS"].table
    tags = {r.FeatureTag for r in table.FeatureList.FeatureRecord} if table.FeatureList else set()
    if "kern" not in tags:
        return None, "GPOS 里没有 kern 特性（只有 %s）" % sorted(tags)
    pairs = {}
    for lookup in table.LookupList.Lookup:
        if lookup.LookupType != 2:
            continue
        for st in lookup.SubTable:
            fmt = getattr(st, "Format", None)
            if fmt == 1:
                for first, pset in zip(st.Coverage.glyphs, st.PairSet):
                    for rec in pset.PairValueRecord:
                        v = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                        pairs[(first, rec.SecondGlyph)] = v
            elif fmt == 2:
                for first, c1 in st.ClassDef1.classDefs.items():
                    for second, c2 in st.ClassDef2.classDefs.items():
                        rec = st.Class1Record[c1].Class2Record[c2]
                        v = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                        if v:
                            pairs[(first, second)] = v
    return pairs, None


def hb_width_fn(ttf_path):
    """返回一个「把字符串排出来量总宽（字体单位）」的函数。"""
    import uharfbuzz as hb

    blob = hb.Blob.from_file_path(str(ttf_path))
    face = hb.Face(blob)
    font = hb.Font(face)

    def width(text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf, {"kern": True})
        return sum(pos.x_advance for pos in buf.glyph_positions)

    return width


def check_kerning(metrics):
    """E. 字距：复算几何模型，再用 HarfBuzz 量字体**实际**应用的字距。

    三件事分开验：
      1. 几何模型是现场用同一套代码复算的（不是读构建的声明）
      2. 字体经真实整形引擎排出来的字距，与模型一致（容差随模式：逐字对=0，类压缩=上限）
      3. 收紧之后不许粘住；不可排印的字符之间不许有字距

    不再依赖传统 kern 表：Latin Extended-A 之后它已超过 16 位长度上限，产物只有 GPOS。
    """
    import build_font as B

    km = metrics.get("kerning") or {}
    if not km.get("enabled"):
        notes.append("没有 kerning（--kern off 或等宽模式）")
        return None

    scale = metrics["font"]["design_scale"]
    gmetrics = {int(k, 16): {"lsb": v["lsb"], "rsb": v["rsb"],
                             "ink_width": v["ink_width"], "advance": v["advance"]}
                for k, v in metrics["glyphs"].items()}
    entries = sorted(source_entries().values(), key=lambda g: g.codepoint)
    model = B.compute_kerning(entries, gmetrics, scale)

    tol = 0 if km.get("mode") == "pairs" else B.KERN_CLASS_MAX_ERR
    width = hb_width_fn(TTF)
    font = TTFont(str(TTF))
    cmap, hmtx = font.getBestCmap(), font["hmtx"].metrics

    worst_pair, worst_err = None, 0
    for (left, right), want in model.items():
        lname, rname = cmap.get(ord(left)), cmap.get(ord(right))
        if not lname or not rname:
            continue
        got = width(left + right) - (hmtx[lname][0] + hmtx[rname][0])
        err = abs(got - want)
        if err > worst_err:
            worst_pair, worst_err = (left, right, want, got), err
    if worst_err > tol:
        fail("E: %s%s 实测字距 %d，模型 %d（差 %d > 容差 %d）"
             % (worst_pair[0], worst_pair[1], worst_pair[3], worst_pair[2],
                worst_err, tol))

    # 不可排印的字符之间不许有字距（符号区不该被字母类 kerning 波及）
    symbols = [ch for ch in "€₹₽₿™℃℉§¶©®°±×÷" if ord(ch) in cmap]
    cross = abs(width(symbols[0] + symbols[1]) -
                (hmtx[cmap[ord(symbols[0])]][0] + hmtx[cmap[ord(symbols[1])]][0])) if len(symbols) >= 2 else 0
    if cross:
        fail("E: 符号对 %s%s 被加上了 %d 单位字距" % (symbols[0], symbols[1], cross))

    # 收紧后不许粘住：用模型字对量最近墨距
    gs = font.getGlyphSet()
    used = {n for pair in model for n in (cmap.get(ord(pair[0])), cmap.get(ord(pair[1]))) if n}
    pts = {}
    for name in used:
        rec = RecordingPen()
        gs[name].draw(rec)
        pts[name] = G.sample_outline(G.contours_from_recording(rec.value), step=4.0)
    trees = {n: cKDTree(p) for n, p in pts.items() if len(p)}

    worst, worst_clear = float("inf"), None
    for (left, right), value in model.items():
        ln, rn = cmap.get(ord(left)), cmap.get(ord(right))
        if ln not in trees or rn not in trees:
            continue
        d = float(trees[rn].query(pts[ln] - np.array([hmtx[ln][0] + value, 0.0]), k=1)[0].min())
        if d < worst:
            worst, worst_clear = d, (left, right)
    font.close()
    if worst < 40:
        fail("E: %s%s 收紧后余隙只有 %.1f 单位" % (worst_clear[0], worst_clear[1], worst))

    return {"pairs": len(model), "mode": km.get("mode"), "tol": tol,
            "hb_err": worst_err, "worst_pair": worst_pair,
            "min_clearance": worst, "clear_pair": worst_clear,
            "class_stats": km.get("stats")}


def make_compare_sheet(rows, out_path, cols=4):
    """三联对照：浏览器渲染 | 生成的字体轮廓 | 差异（红=仅参考，绿=仅字体）。

    尺寸按实际字形窗口算，放大后并排刚好放得下——不猜格子大小。
    """
    pad, gap, label_h = 6, 8, 18
    max_w = max(r["ref_cov"].shape[1] for r in rows)
    max_h = max(r["ref_cov"].shape[0] for r in rows)
    zoom = max(1, min(2, 1240 // (3 * max_w + 2 * gap)))
    cell_w = 3 * max_w * zoom + 2 * gap + pad
    cell_h = max_h * zoom + label_h + pad
    nrow = (len(rows) + cols - 1) // cols

    img = Image.new("RGB", (cols * cell_w + pad, nrow * cell_h + 32), "white")
    d = ImageDraw.Draw(img)
    arial = Path("C:/Windows/Fonts/arial.ttf")
    label = ImageFont.truetype(str(arial), 11) if arial.exists() else ImageFont.load_default()
    title = ImageFont.truetype(str(arial), 14) if arial.exists() else label
    d.text((pad, 9), "left: browser rendering of the design sheet    middle: generated font outlines    "
                     "right: diff (red = reference only, green = font only)    x%d" % zoom,
           fill=(50, 50, 50), font=title)

    for idx, row in enumerate(rows):
        cx = pad + (idx % cols) * cell_w
        cy = 32 + (idx // cols) * cell_h
        h, w = row["ref_cov"].shape
        ref = Image.fromarray((255.0 * (1.0 - row["ref_cov"])).astype(np.uint8)).convert("RGB")
        fnt = Image.fromarray((255.0 * (1.0 - row["font_cov"])).astype(np.uint8)).convert("RGB")
        a = row["ref_cov"] > 0.5
        b = row["font_cov"] > 0.5
        rgb = np.full((h, w, 3), 255, dtype=np.uint8)
        rgb[a & b] = (70, 70, 70)
        rgb[a & ~b] = (220, 40, 40)
        rgb[b & ~a] = (20, 150, 60)
        diff = Image.fromarray(rgb)

        x = cx
        for im in (ref, fnt, diff):
            big = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
            img.paste(big, (x, cy))
            x += big.width + gap
        color = (200, 30, 30) if (row["svg_iou"] < 0.995 or row["browser_iou"] < 0.85) else (110, 110, 110)
        d.text((cx, cy + max_h * zoom + 3),
               "0x%02X %r  dev %.2f  src %.3f  browser %.3f"
               % (row["cp"], row["char"], row["deviation"], row["svg_iou"], row["browser_iou"]),
               fill=color, font=label)
        d.line([(cx + cell_w - pad, cy - 2), (cx + cell_w - pad, cy + cell_h - pad)], fill=(235, 235, 235))
    img.save(out_path)
    return out_path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="跳过需要参考截图的 B/C")
    ap.add_argument("--dist", default=None, help="要校验的字体目录（默认 fonts/）")
    ap.add_argument("--weight", choices=("regular", "bold", "thin"), default="regular",
                    help="校验哪个字重（文件名与源字形偏移都跟着变）")
    ap.add_argument("--profile", choices=("text", "debug"), default="text",
                    help="text=正常字体；debug=只含不可见码位的对照字体")
    args = ap.parse_args(argv)

    # 顺序要紧：set_profile 内部会按 profile 覆盖文件名，必须放在 set_weight 之后
    set_weight(args.weight)
    set_profile(args.profile)
    if args.dist:
        global TTF, WOFF2, METRICS
        d = Path(args.dist)
        TTF = d / (FAMILY_STEM + ".ttf")
        WOFF2 = d / (FAMILY_STEM + ".woff2")
        METRICS = d / ("metrics.json" if args.weight == "regular"
                       else "metrics-%s.json" % args.weight)

    if not TTF.exists():
        raise SystemExit("找不到 %s，先跑 build_font.py" % TTF)
    metrics = json.loads(METRICS.read_text(encoding="utf-8"))

    check_rasterizer()
    check_structure(metrics)
    invisible_count = check_invisible(metrics)
    grid = check_grid(metrics)
    canonical_count = check_canonical(metrics)
    ink = check_roundtrip(metrics)
    kern = check_kerning(metrics)
    rows = None if args.quick else check_sizes_and_shapes(metrics)
    if rows == []:
        fail("B/C: 没有可对照的字形——缺 docs/reference/*.png？先跑 build_all.ps1 生成参考渲染")
        rows = None

    def bad(*prefixes):
        return any(f.split(":")[0].strip() in prefixes for f in failures)

    def mark(*prefixes):
        return "FAIL" if bad(*prefixes) else "PASS"

    print("=" * 74)
    print("S 光栅器    :", mark("S"), " 解析图形自检（填充规则 / 绕数 / 面积）")
    print("A 结构      :", mark("A"))
    if rows is not None:
        devs = [r["deviation"] for r in rows]
        svg_iou = [r["svg_iou"] for r in rows]
        br_iou = [r["browser_iou"] for r in rows]
        print("B 映射      :", mark("B"),
              " 包围盒 = 设计包围盒×scale + 边距（±2 单位），%d 字形" % len(rows))
        print("C1 轮廓     :", mark("C1", "C1b"),
              " 与源字形的最大偏差 %.2f 单位（上限 2.00），IoU 最低 %.4f"
              % (max(devs), min(svg_iou)))
        finite = [v for v in br_iou if v == v]        # 跳过项是 nan
        if finite and WEIGHT == "regular":
            print("C2 浏览器   :", mark("C2"),
                  " 独立渲染器重叠率 最低 %.3f 平均 %.3f（%d 个字形，粗粒度交叉校验）"
                  % (min(finite), sum(finite) / len(finite), len(finite)))
        elif WEIGHT == "regular":
            print("C2 浏览器   :", mark("C2"), " 全部字形都不适用（见 note）")
        else:
            print("C2 浏览器   : SKIP  派生字重没有对应的浏览器参考渲染")
        worst = sorted(rows, key=lambda r: -r["deviation"])[:4]
        print("   偏差最大  :", ", ".join("%r %.2f" % (r["char"], r["deviation"]) for r in worst))
        out = make_compare_sheet(rows, ROOT / "docs" / "compare.png")
        print("   对照图    :", out)
    print("D 回归      :", mark("D"), " 整串墨量 %s" % (ink if ink else "-"))
    if canonical_count:
        print("G 规范等价  :", mark("G"),
              " %d 组同名异码字形一致（Å/ANGSTROM、K/KELVIN）" % canonical_count)
    if grid and grid["glyphs"]:
        print("H 对格      :", mark("H"),
              " %d 个终端图形，格子 %d 单位，全部对格%s"
              % (grid["glyphs"], grid["cell"], "" if not grid["bad"] else "（%d 项异常）" % grid["bad"]))
    print("F 不可见    :", mark("F"),
          " %d 个码位：%s" % (invisible_count,
                              "可见方框，宽度按表" if PROFILE == "debug"
                              else "无轮廓，宽度按表（零宽项 advance=0）"))
    if kern:
        st = kern.get("class_stats") or {}
        how = ("%d 类对压缩（左 %d / 右 %d 类）" % (st["class_pairs"], st["left_classes"],
                                                    st["right_classes"])
               if st else "逐字对")
        print("E 字距      :", mark("E"),
              " %d 个 kern 对，%s；HarfBuzz 实测最大偏差 %.0f 单位（容差 %d）；"
              "收紧后最小余隙 %.1f 单位（下限 40）"
              % (kern["pairs"], how, kern["hb_err"], kern["tol"], kern["min_clearance"]))
    for n in notes:
        print("note:", n)
    if failures:
        print("\n失败 %d 项:" % len(failures))
        for f in failures[:40]:
            print("  -", f)
        return 1
    print("\n全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
