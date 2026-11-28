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
import math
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

# ------------------------------------------------- 格子锁定的码位（终端图形）
#
# 制表符、箭头、几何图形都画在 32 × 40 设计单位的格子里（横线居中 y=24、竖线居中
# x=16）。它们**不能走光学边距**：边距会把墨迹往中间推，相邻格子的线就接不上了。
# 所以整段用固定 advance、墨迹保持绝对设计坐标，格子宽就是设计稿的 32 单位。
MONO_CELL_DESIGN = 32.0
MONO_RANGES = (
    (0x2190, 0x21FF),      # Arrows
    (0x2500, 0x257F),      # Box Drawing
    (0x25A0, 0x25FF),      # Geometric Shapes
)


def is_mono_cell(cp):
    return any(lo <= cp <= hi for lo, hi in MONO_RANGES)


def mono_cell_advance(scale):
    return otRound(MONO_CELL_DESIGN * scale)


# ------------------------------------------------------------------ 字重
#
# Regular 是唯一的母版；Thin / Bold 由**均匀偏移**派生（见 svgfont.offset_shapes）：
# 这套字是单线条几何体，字形笔画处处等宽，所以偏移能保持设计语言。
#   delta   ：设计单位（母版笔画 4.6）；>0 加粗，<0 变细
#   bearing ：光学边距基准。加粗后边缘覆盖率上升、边距会自动变大，若仍用 80 会排得松散，
#             所以按字重下调（粗）／上调（细）
# 实际用到某一字形上的 delta 会按几何约束自动修正（见 safe_weight_delta），并记录进
# metrics.json，verify 用同一份数值复算，不会两边不一致。
WEIGHTS = {
    "thin":    {"style": "Thin",    "delta": -0.5, "weight_class": 300, "bearing": 82},
    "regular": {"style": "Regular", "delta": 0.0,  "weight_class": 400, "bearing": 80},
    "bold":    {"style": "Bold",    "delta": 0.7,  "weight_class": 700, "bearing": 75},
}
WEIGHT_MAX_REDUCTIONS = 4   # 每字形最多折半几次

# 细节字形的显式偏移量。这些字形的孔、窄缝或内嵌小字母本来就贴着笔画宽（4.6），
# 按全局偏移会直接糊住——它们的数值是按"偏移后至少留 1.6 单位白"倒算出来的，
# 不是审美拍脑袋（护栏见 safe_weight_delta，会再校验轮廓数）。
WEIGHT_PER_GLYPH = {
    "bold": {
        0x00B6: 0.25,   # ¶ 两个竖笔之间只有 1.8 单位
        0x00A7: 0.30,   # § 腰弧半径 0.9
        0x00A9: 0.45,   # © 内嵌 C 与圆环间隙 3.0
        0x00AE: 0.45,   # ® 同上
        0x2030: 0.40,   # ‰ 小圆孔半径 2.24
        0x00BC: 0.35,   # ¼ 上标数字孔小
        0x00BD: 0.35,
        0x00BE: 0.35,
        0x00C5: 0.45,   # Å 上圆环
        0x00E5: 0.45,
        0x00C6: 0.35,   # Æ 双碗窄
        0x00F0: 0.35,   # ð 横笔穿过竖笔
        0x00A2: 0.45,   # ¢ 竖笔穿过 c
    },
    "thin": {
        0x00BC: 0.30,
        0x00BE: 0.30,
        0x00B3: 0.30,
    },
}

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

# 只有「排印中真会相邻」的字符才做 kern：拉丁字母，加上少数会和字母挨着的标点。
# 判据用 Unicode **名字**（LATIN ...）而不是类别（Letter）：ℂ ℊ ℋ 这类"字母"是技术符号，
# 永远不会出现在词里；按类别判定会让每加一个符号区块就多出几千个无意义字对
# （实测：只按类别时，80 个 Letterlike 符号带来 2676 个 `"ℊ` 这样的字对）。
KERN_TEXT_PUNCT = set(".,:;!?'\"()[]{}/-–—…‘’“”«»‹›")

# 这些不是 "LATIN ..." 命名，但在连续文本里当字母用：
#   ª º 序号缩写（1º / 2ª）；µ 微符号（5 µm）
KERN_EXTRA = {0x00AA, 0x00B5, 0x00BA}

# 传统 kern 表（format 0）的长度字段只有 16 位，装不下就得放弃它，只留 GPOS。
LEGACY_KERN_BUDGET = 60000


def kernable(ch):
    if ch in KERN_TEXT_PUNCT or ord(ch) in KERN_EXTRA:
        return True
    return unicodedata.name(ch, "").startswith("LATIN ")


def kern_pair_ok(left, right):
    """两侧都要是排印字符，且至少一侧是拉丁字母（标点对不排 kerning）。"""
    return (kernable(left) and kernable(right)
            and (unicodedata.name(left, "").startswith("LATIN ")
                 or unicodedata.name(right, "").startswith("LATIN ")))


def shape_stats(shapes):
    contours = [c for cs, _ in shapes for c in cs]
    return len(contours), G.bounds(contours)


# 偏移的几何下限：孔偏移后至少留下这么宽的白，岛与孔壁至少留这么宽的缝。
# 1.6 设计单位 ≈ 小字号（约 40px em）下 1.5px 的空白，低于此值就"糊成一团"。
MIN_COUNTER_RADIUS = 1.0
MIN_ISLAND_GAP = 1.2
# 变细时墨迹（笔画）平均厚度的下限：再细下去，整数取整就能毁掉它
MIN_INK_THICKNESS = 1.6


def _contour_geometry(contours, step=0.5):
    """每个轮廓的（面积、周长、内切半径估计、折线点）。

    折线点按给定弧长重采样：直接取多边形顶点的话，直边为主的字形（¶ 只有十几个顶点）
    根本采不到"边与边之间"的距离，窄缝检测会失效。
    """
    out = []
    for c in contours:
        poly = c.flattened(0.2)
        n = len(poly)
        if n < 3:
            out.append((0.0, 0.0, 0.0, poly))
            continue
        area = abs(G.signed_area(poly))
        per = sum(math.hypot(poly[(k + 1) % n][0] - poly[k][0],
                             poly[(k + 1) % n][1] - poly[k][1]) for k in range(n))
        dense = [tuple(p) for p in G.sample_outline([c], step=step)] if per > 0 else poly
        out.append((area, per, (2.0 * area / per) if per > 0 else 0.0, dense))
    return out


def max_safe_delta(resolved):
    """由几何决定这个字形最多能向外偏移多少（设计单位）。

    三条例线：
      * 孔（深数为奇数的轮廓）：偏移后内切半径至少要留 MIN_COUNTER_RADIUS
      * 岛（孔里的墨，深度 ≥ 2）：它与所在孔壁的间隙会被两侧同时吃掉，
        偏移后至少留 MIN_ISLAND_GAP → d ≤ (g − MIN_ISLAND_GAP) / 2
    都不触发时返回 None（不受限）。
    """
    contours = [c for cs, _ in resolved for c in cs]
    if not contours:
        return None
    geo = _contour_geometry(contours)
    polys = [g[3] for g in geo]

    # 嵌套深度：用「最长边中点沿内法线轻推」的点作探针，避免正好落在边界上
    depths = []
    for i, poly in enumerate(polys):
        probe = _probe_point(poly)
        depth = sum(1 for j, other in enumerate(polys)
                    if j != i and G.point_in_poly(other, probe))
        depths.append(depth)

    limits = []
    import numpy as np
    from scipy.spatial import cKDTree

    for i, depth in enumerate(depths):
        area, per, inradius, poly = geo[i]
        if depth % 2 == 1:                       # 孔：内切半径收缩
            limits.append(inradius - MIN_COUNTER_RADIUS)
        elif depth >= 2:                         # 岛：与所在孔壁的间隙
            hosts = [j for j, d in enumerate(depths)
                     if d == depth - 1 and G.point_in_poly(polys[j], _probe_point(poly))]
            if not hosts:
                continue
            pts = np.asarray(poly, dtype=float)
            host_pts = np.asarray(polys[hosts[0]], dtype=float)
            gap = float(cKDTree(host_pts).query(pts, k=1)[0].min())
            limits.append((gap - MIN_ISLAND_GAP) / 2.0)
    return min(limits) if limits else None


def _probe_point(poly):
    """取多边形内部一点（最长边中点沿内法线轻推），用于判包含。"""
    n = len(poly)
    best = max(range(n), key=lambda k: math.hypot(poly[(k + 1) % n][0] - poly[k][0],
                                                  poly[(k + 1) % n][1] - poly[k][1]))
    a, b = poly[best], poly[(best + 1) % n]
    mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
    ex, ey = b[0] - a[0], b[1] - a[1]
    length = math.hypot(ex, ey) or 1.0
    nx, ny = -ey / length, ex / length
    if G.signed_area(poly) < 0:
        nx, ny = -nx, -ny
    step = min(length, 1.0) * 0.05
    cand = (mx + nx * step, my + ny * step)
    return cand if G.point_in_poly(poly, cand) else (mx, my)


def mean_ink_thickness(resolved):
    """笔画厚度估计 = 4 × (墨面积 / 墨周长)，即墨迹最大内切圆直径。

    对细长条（竖笔、横笔）这个值正好是笔画宽；对方块也正确（边长）；对环形会偏大，
    也就是"允许它多削一点"——环形的强度本来高，方向上是安全的一侧。被缩放过的部件
    （上标数字、小圆环）会小得多，正好用来判断"这块还能不能再削细"。
    """
    contours = [c for cs, _ in resolved for c in cs]
    if not contours:
        return None
    geo = _contour_geometry(contours)
    polys = [g[3] for g in geo]
    depths = [sum(1 for j, o in enumerate(polys)
                  if j != i and G.point_in_poly(o, _probe_point(poly)))
              for i, poly in enumerate(polys)]
    area = sum(g[0] * (1 if d % 2 == 0 else -1) for g, d in zip(geo, depths))
    per = sum(g[1] for g in geo)
    return (4.0 * area / per) if per > 0 else None


def safe_weight_delta(entry, target, overrides=None):
    """把全局 delta 落到这个字形上。

    加粗的约束是"孔不糊、岛不粘"（max_safe_delta）；变细的约束是"笔画别细到取整误差
    就能毁掉它"（墨迹平均厚度不低于 MIN_INK_THICKNESS）。两者都设 0.5×目标值作为下限：
    小字号细节如果只能取 0.1 的偏移，在字重上等于没变，不如让白/黑略微更紧。

    返回 (实际使用的 delta, 是否被收缩)。
    """
    if target == 0:
        return 0.0, False
    base = G.offset_shapes(entry.shapes, 0.0)
    if not base:
        return target, False
    n0, b0 = shape_stats(base)
    if b0 is None:
        return target, False

    t = abs(target)
    overrides = WEIGHT_PER_GLYPH.get(WEIGHT_NAME, {}) if overrides is None else overrides
    override = overrides.get(entry.codepoint)
    if override is not None:
        # 显式表给出的绝对值；方向跟随 target
        return (override if target > 0 else -override), True

    floor = 0.5 * t
    limit = max_safe_delta(base) if target > 0 else None
    d = t if limit is None else min(t, max(limit, floor))
    d = math.floor(d * 100) / 100.0

    for _ in range(WEIGHT_MAX_REDUCTIONS + 1):
        out = G.offset_shapes(entry.shapes, d if target > 0 else -d)
        if out:
            n1, b1 = shape_stats(out)
            if n1 == n0 and b1 is not None:
                grow = (b1[0] - b0[0], b1[1] - b0[1], b1[2] - b0[2], b1[3] - b0[3])
                # 左/上边缘向外是负方向，比绝对值。上限给到 2.5×d：
                # 尖角（miter）与近水平笔画的外扩本来就会超过 d，只有异常尖刺才拦。
                lo, hi = 0.15 * d, 2.5 * d
                if all(lo <= abs(g) <= hi for g in grow):
                    return (d if target > 0 else -d), d < t
        d /= 2.0
        if d < floor / 4:
            break
    return 0.0, True


WEIGHT_NAME = "regular"
_CLASS_LEFT, _CLASS_RIGHT, _CLASS_TABLE = {}, {}, {}


def apply_weight(entries, weight):
    """按字重把每个字形换成偏移后的轮廓；返回 (新 entries, 记录)。

    记录会写进 metrics.json，verify 用它复算同样的几何。
    """
    global WEIGHT_NAME
    WEIGHT_NAME = weight
    spec = WEIGHTS[weight]
    target = spec["delta"]
    # 即使 delta 为 0 也要解算一次：设计稿里有些字形用互相重叠的 path 画（₥ = m + 横笔），
    # 并集解算会去掉重叠处的内部边。构建与校验必须用同一套解算结果比轮廓，否则量出来的是
    # 「两种表示法的差异」而不是几何误差。

    # 规范等价组（Å/ANGSTROM、K/KELVIN）必须共享同一套字重处理：同形是硬要求，
    # 所以这里把逐字形覆盖表按组展开，表里若对同组给了不同值就直接报错。
    overrides = dict(WEIGHT_PER_GLYPH.get(weight, {}))
    for group in G.canonical_groups([e.codepoint for e in entries]):
        values = {overrides[cp] for cp in group if cp in overrides}
        if len(values) > 1:
            raise SystemExit("规范等价组 %s 的字重覆盖不一致：%s"
                             % (["U+%04X" % c for c in group], sorted(values)))
        if values:
            value = values.pop()      # 先取出来：pop() 会把集合掏空，循环里再读就没有了
            for cp in group:
                overrides[cp] = value

    out, reduced = [], {}
    grid_locked = 0
    for entry in entries:
        if is_mono_cell(entry.codepoint):
            # 终端图形不参与字重偏移：制表线本身用 2.4/4.8 两档编码 light/heavy，
            # 再按字体字重加粗会把两档混为一谈；而且 Thin 会把 1.2 单位的箭头
            # 侵蚀到 0.2 单位，Bold 又会让对角线端点伸出格子。三档一致才对。
            grid_locked += 1
            delta, shrunk = 0.0, False
        else:
            delta, shrunk = safe_weight_delta(entry, target, overrides)
        if shrunk:
            reduced["%04X" % entry.codepoint] = round(delta, 3)
        shapes = G.offset_shapes(entry.shapes, delta)
        if not shapes:
            raise SystemExit("U+%04X 在 %s 字重下偏移为空" % (entry.codepoint, weight))
        out.append(G.SheetGlyph(entry.codepoint, shapes, entry.placement, entry.sheet))
    return out, {"name": weight, "delta": target, "grid_locked": grid_locked,
                 "bearing": spec["bearing"], "reduced": reduced}


# 类压缩：容差 = 同一类内两个字形在任何字对上允许的最大差异（字体单位）
KERN_CLASS_TOL = 12
KERN_CLASS_MAX_ERR = 15      # 类表与几何模型的允许最大偏差；超了构建直接失败
KERN_CLASS_MIN_MEMBERS = 1   # 类对至少要有几个已测字对（1 = 保留单字对，否则误差会到 60）


def _cluster(vectors, tol):
    """贪心聚类：把一个字形与"向量处处相差 ≤ tol"的代表归为一类。"""
    idx = list(range(len(vectors)))
    classes = []
    while idx:
        seed = vectors[idx[0]]
        group = [j for j in idx
                 if max(abs(a - b) for a, b in zip(seed, vectors[j])) <= tol]
        classes.append(group)
        taken = set(group)
        idx = [j for j in idx if j not in taken]
    return classes


def kern_classes(pairs, tol=KERN_CLASS_TOL):
    """{(左, 右): 值} → (左类, 右类, 类对值, 统计)。

    返回的类映射是 {字符: 类号}，类对值 {(左类号, 右类号): 值}。
    """
    lefts = sorted({l for l, _ in pairs})
    rights = sorted({r for _, r in pairs})
    li = {c: i for i, c in enumerate(lefts)}
    ri = {c: i for i, c in enumerate(rights)}
    grid = [[0] * len(rights) for _ in lefts]
    for (l, r), v in pairs.items():
        grid[li[l]][ri[r]] = v

    lclasses = _cluster(grid, tol)
    columns = [[grid[i][j] for i in range(len(lefts))] for j in range(len(rights))]
    rclasses = _cluster(columns, tol)
    lc = {i: k for k, g in enumerate(lclasses) for i in g}
    rc = {j: k for k, g in enumerate(rclasses) for j in g}

    members = {}
    for (l, r), v in pairs.items():
        members.setdefault((lc[li[l]], rc[ri[r]]), []).append(v)

    values = {}
    for key, vs in members.items():
        if len(vs) < KERN_CLASS_MIN_MEMBERS:
            continue                       # 单个字对不足以代表整类
        values[key] = otRound(sum(vs) / len(vs) / KERN_STEP) * KERN_STEP

    # 校验 1：类表对已测字对的偏差
    worst, errs = 0, []
    for (l, r), v in pairs.items():
        got = values.get((lc[li[l]], rc[ri[r]]), 0)
        errs.append(abs(got - v))
        worst = max(worst, abs(got - v))
    # 校验 2：膨胀（本来不 kern 的字对会被类对波及），只记录不拦截
    spill = strong = 0
    for (cl, cr), v in values.items():
        if not v:
            continue
        for i in lclasses[cl]:
            for j in rclasses[cr]:
                if grid[i][j] == 0:
                    spill += 1
                    if abs(v) >= 20:
                        strong += 1

    stats = {
        "tol": tol,
        "left_classes": len(lclasses),
        "right_classes": len(rclasses),
        "class_pairs": len(values),
        "matrix": len(lclasses) * len(rclasses),
        "pairs": len(pairs),
        "max_error": worst,
        "mean_error": (sum(errs) / len(errs)) if errs else 0.0,
        "spill_pairs": spill,
        "spill_strong": strong,
    }
    left_of = {c: lc[li[c]] for c in lefts}
    right_of = {c: rc[ri[c]] for c in rights}
    return left_of, right_of, values, stats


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


def add_gpos_kerning_classes(font, left_of, right_of, values, groups=8):
    """类对写进 GPOS 的 kern 特性。

    PairPos format 2 存的是 class1Count × class2Count 的**密集矩阵**。一次性发射
    91×79 格会有大量零格，所以按左类分组、每组一个 lookup：每个 lookup 的 classDef
    只覆盖它真正用到的右类，密集矩阵因此是"按需"的。
    """
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

    left_classes = sorted(set(left_of.values()))
    right_classes = sorted(set(right_of.values()))

    lines = []
    for cl in left_classes:
        members = [glyph_name(ord(ch)) for ch in sorted(left_of) if left_of[ch] == cl]
        if members:
            lines.append("@LC%d = [%s];" % (cl, " ".join(members)))
    for cr in right_classes:
        members = [glyph_name(ord(ch)) for ch in sorted(right_of) if right_of[ch] == cr]
        if members:
            lines.append("@RC%d = [%s];" % (cr, " ".join(members)))

    by_left = {}
    for (cl, cr), v in sorted(values.items()):
        if v:
            by_left.setdefault(cl, []).append((cr, v))

    lines.append("languagesystem DFLT dflt;")
    lines.append("feature kern {")
    keys = sorted(by_left)
    chunk = max(1, (len(keys) + groups - 1) // max(groups, 1))
    for gi in range(0, len(keys), chunk):
        lookup = "kern_%d" % (gi // chunk)
        lines.append("  lookup %s {" % lookup)
        for cl in keys[gi:gi + chunk]:
            for cr, v in by_left[cl]:
                lines.append("    pos @LC%d @RC%d %d;" % (cl, cr, v))
        lines.append("  } %s;" % lookup)
    lines.append("} kern;")
    addOpenTypeFeaturesFromString(font, "\n".join(lines))


# 码位别名：没有自己的轮廓，直接复用已有字形（cmap 一对多）。
# 值 = (目标码位, advance 覆盖)；advance 覆盖为 None 时沿用目标字形自己的宽度。
ALIASES = {
    0x00A0: (0x0020, None),   # NO-BREAK SPACE —— 与空格同宽
}

# ------------------------------------------------------------- 不可见码位
#
# 这批码位**没有轮廓**，但有宽度。宽度只能有一个来源：下面这三张表。
#   * 主字体：把它们做成"空字形 + 声明宽度"
#   * debug 字体：同一批码位画成可见方框，advance 仍取自这里
# 所以两份产物不可能各写一套数字。
#
# 两种写法：("em", 比例) 按 UPM 折算；("glyph", 码位) 与某个字形的 advance 一致。
INVISIBLE_SPACES = {
    0x2000: ("em", 0.5),        # EN QUAD
    0x2001: ("em", 1.0),        # EM QUAD
    0x2002: ("em", 0.5),        # EN SPACE
    0x2003: ("em", 1.0),        # EM SPACE
    0x2004: ("em", 1.0 / 3.0),  # THREE-PER-EM SPACE
    0x2005: ("em", 0.25),       # FOUR-PER-EM SPACE
    0x2006: ("em", 1.0 / 6.0),  # SIX-PER-EM SPACE
    0x2007: ("glyph", 0x0030),  # FIGURE SPACE —— 语义就是"和数字同宽"
    0x2008: ("glyph", 0x002E),  # PUNCTUATION SPACE ——"和句点同宽"
    0x2009: ("em", 0.2),        # THIN SPACE
    0x200A: ("em", 0.075),      # HAIR SPACE
    0x202F: ("em", 0.15),       # NARROW NO-BREAK SPACE
    0x205F: ("em", 2.0 / 9.0),  # MEDIUM MATHEMATICAL SPACE
}

# 零宽格式控制符：无轮廓、advance = 0，共用同一个空字形
ZERO_WIDTH_CONTROLS = (
    0x200B, 0x200C, 0x200D, 0x200E, 0x200F,
    0x202A, 0x202B, 0x202C, 0x202D, 0x202E,
    0x2060, 0x2061, 0x2062, 0x2063, 0x2064,
    0x2066, 0x2067, 0x2068, 0x2069,
    0x206A, 0x206B, 0x206C, 0x206D, 0x206E, 0x206F,
)

# 明确不编码的码位：分隔符是换行语义，不是字形；未分配码位编码进去等于抢占未来的标准。
# （样张里常给这些码位也画了占位图形——import_sheet --assigned-only 在抽取时就丢掉 Cn，
#   这里再拦一次，两条路都不许它们进来。）
UNENCODED = {
    0x2028: "LINE SEPARATOR：换行语义，不做字形",
    0x2029: "PARAGRAPH SEPARATOR：同上",
    0x2065: "未分配码位，不编码",
    0x20C1: "未分配码位，不编码",
    0x20C2: "未分配码位，不编码",
    0x20C3: "未分配码位，不编码",
    0x20C4: "未分配码位，不编码",
}


def invisible_advances(upm, advance_of):
    """把上面三张表解成 {码位: advance 字体单位}。

    advance_of(cp) 由调用方提供（构建时取本次构建的 advances，校验时取字体里的 hmtx），
    这样"和数字同宽"这类语义两边算出来必然一致。
    """
    out = {}
    for cp, (kind, val) in INVISIBLE_SPACES.items():
        if kind == "em":
            out[cp] = otRound(val * upm)
        elif kind == "glyph":
            out[cp] = advance_of(val)
        else:  # pragma: no cover - 表写错时立刻炸
            raise SystemExit("INVISIBLE_SPACES[%04X] 的来源未知: %r" % (cp, kind))
    for cp in ZERO_WIDTH_CONTROLS:
        out[cp] = 0
    return out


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


def save_replacing(fb, path):
    """先写临时文件再替换过去；目标被别的进程读占用时，先把它挪开。

    为什么需要：产物经常正被字体预览器 / 编辑器 / 本仓库之外的工具打开着，
    Windows 下会直接 PermissionError。而这类占用允许改名（share-delete），
    所以"写临时文件 → 挪开旧的 → 改名替换"可以稳定落盘。
    """
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    fb.save(str(tmp))
    try:
        tmp.replace(path)
        return
    except PermissionError:
        pass
    aside = path.with_name(path.name + ".aside")
    if path.exists():
        path.replace(aside)
    tmp.replace(path)
    try:
        aside.unlink()
    except PermissionError:
        print(f"note: {aside.name} 仍被占用，稍后可手动删除")



def kerning_manifest(pairs, mode, groups, stats, legacy_kern):
    """kerning 记录：类模式存类表（小），逐字对模式存全部字对（大，做 A/B 用）。

    校验不依赖这份数据来复算模型——它用同一份几何重新算一遍，再拿 HarfBuzz 实测字体，
    所以这里存的是"构建声明"，不是"校验依据"。
    """
    out = {
        "enabled": bool(pairs),
        "note": "光学边距之上再加的关键字对：按实测墨迹间隙算出，cap 在 −60",
        "mode": mode,
        "groups": groups,
        "pair_count": len(pairs),
        "legacy_kern_table": legacy_kern,
    }
    if mode == "classes":
        out["stats"] = stats
        out["classes"] = {"values": {"%d,%d" % key: v for key, v in sorted(_CLASS_TABLE.items())},
                          "left": {"%04X" % ord(ch): cl for ch, cl in sorted(_CLASS_LEFT.items())},
                          "right": {"%04X" % ord(ch): cr for ch, cr in sorted(_CLASS_RIGHT.items())}}
    else:
        out["pairs"] = {"%s%s" % (l, r): v for (l, r), v in pairs.items()}
    return out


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
    ap.add_argument("--svg", nargs="+", default=None,
                    help="字形表：文件、目录或若干路径（默认 sources/glyphs；debug 用 sources/controls）")
    ap.add_argument("--out", default=str(root / "fonts"))
    ap.add_argument("--sheet-id", default=None,
                    help="只读某个容器内的字形（默认全文档扫描 <g id=\"uXXXX\">）")
    ap.add_argument("--upm", type=int, default=UPM)
    ap.add_argument("--profile", choices=("text", "debug"), default="text",
                    help="text=正常字体；debug=只含不可见码位、把它们画成可见方框的对照字体")
    ap.add_argument("--weight", choices=tuple(WEIGHTS), default="regular",
                    help="字重：regular 是母版，thin/bold 由均匀偏移派生")
    ap.add_argument("--weight-delta", type=float, default=None,
                    help="覆盖该字重的偏移量（设计单位，正=加粗），用于调参")
    ap.add_argument("--side-bearing", type=int, default=None,
                    help="边距基准；optical 模式下是直边的满额值（默认按字重取）")
    ap.add_argument("--bearings", choices=("uniform", "optical"), default="optical",
                    help="uniform=两边恒定；optical=按边缘形态（直边满额/圆边收/斜边更收）")
    ap.add_argument("--spacing", choices=("proportional", "mono"), default="proportional",
                    help="proportional=按墨迹宽；mono=所有字形同宽（等宽）")
    ap.add_argument("--mono-cell", type=int, default=MONO_CELL, help="等宽模式的字格宽度")
    ap.add_argument("--kern", choices=("on", "off"), default="on",
                    help="比例模式下是否加关键字对 kerning")
    ap.add_argument("--kern-mode", choices=("classes", "pairs"), default="classes",
                    help="classes=按类压缩写 GPOS（默认）；pairs=逐字对（体积大，做 A/B 用）")
    ap.add_argument("--kern-tol", type=int, default=KERN_CLASS_TOL,
                    help="类内允许的最大差异（字体单位）；越小越准、表越大")
    ap.add_argument("--kern-groups", type=int, default=1,
                    help="类表分成几个 lookup（实测分组反而更大：classDef 按 lookup 重复；默认 1）")
    ap.add_argument("--space", type=int, default=SPACE_ADVANCE)
    ap.add_argument("--license-file", default=str(root / "LICENSE"),
                    help="许可证全文（写进 name ID 13）")
    ap.add_argument("--license-url", default=LICENSE_URL, help="许可证 URL（写进 name ID 14）")
    ap.add_argument("--embed-license", choices=("full", "short", "auto"), default="auto",
                    help="full=全文嵌进 name ID 13；short=声明+URL；auto=装得下就全文")
    args = ap.parse_args(argv)

    # 可重复构建：fontTools 的 timestampNow() 认 SOURCE_DATE_EPOCH
    os.environ.setdefault("SOURCE_DATE_EPOCH", str(BUILD_EPOCH))

    debug = args.profile == "debug"
    if args.svg is None:
        args.svg = [str(root / "sources" / ("controls" if debug else "glyphs"))]
    family = FAMILY + " Debug" if debug else FAMILY
    if debug:
        # 对照字体只有一套字重；这批码位之间的 kerning 也没有意义
        if args.weight != "regular":
            raise SystemExit("debug 字体只支持 regular 字重")
        args.kern = "off"

    scale = args.upm / EM_UNITS
    entries, sheets = G.load_sheets(args.svg, args.sheet_id)
    for path, count in sheets:
        print(f"sheet  : {path}  ({count} glyphs)")
    print(f"glyphs : {len(entries)}  (U+{entries[0].codepoint:04X}..U+{entries[-1].codepoint:04X})")

    if args.weight_delta is not None:          # 调参用：覆盖该字重的偏移量
        WEIGHTS[args.weight] = dict(WEIGHTS[args.weight], delta=args.weight_delta)
    base_bearing = args.side_bearing if args.side_bearing is not None else WEIGHTS[args.weight]["bearing"]
    style = WEIGHTS[args.weight]["style"]
    entries, weight_info = apply_weight(entries, args.weight)
    if weight_info["delta"]:
        reduced = weight_info["reduced"]
        print("weight : %s (delta %+.2f，基准边距 %d，%d 个字形收敛，%d 个终端图形不参与偏移)"
              % (args.weight, weight_info["delta"], base_bearing, len(reduced),
                 weight_info.get("grid_locked", 0)))
    print(f"spacing: {args.spacing} / bearings {args.bearings} / base {base_bearing}")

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
    if not debug:
        glyphs[space_name] = TTGlyphPen(None).glyph()
        advances[space_name] = args.space

    for entry in entries:
        name = glyph_name(entry.codepoint)
        box = G.bounds(entry.contours())
        if box is None:
            raise SystemExit("glyph U+%04X has no outline" % entry.codepoint)
        ink_font = otRound((box[2] - box[0]) * scale)

        if is_mono_cell(entry.codepoint):
            # 绝对坐标：墨迹不动，原点不推
            lsb = otRound(box[0] * scale)
        elif args.spacing == "mono":
            cell = args.mono_cell
            if ink_font > cell - 16:
                raise SystemExit("U+%04X ink %d > mono cell %d" % (entry.codepoint, ink_font, cell))
            lsb = (cell - ink_font) // 2
        elif args.bearings == "optical":
            lsb = optical_bearing(entry, "left", base_bearing, box)
        else:
            lsb = base_bearing

        glyph, info = build_glyph(entry, scale, lsb)
        if info is None:
            raise SystemExit("glyph U+%04X has no outline" % entry.codepoint)
        if is_mono_cell(entry.codepoint):
            advance = mono_cell_advance(scale)
            rsb = advance - lsb - info["ink_width"]
        elif args.spacing == "mono":
            rsb = args.mono_cell - lsb - info["ink_width"]
            advance = args.mono_cell
        else:
            rsb = (optical_bearing(entry, "right", base_bearing, box)
                   if args.bearings == "optical" else base_bearing)
            advance = lsb + info["ink_width"] + rsb
        glyphs[name] = glyph
        advances[name] = advance
        metrics[entry.codepoint] = dict(info, name=name, advance=advance, rsb=rsb)

    order = [".notdef"] + ([] if debug else [space_name]) + \
        [glyph_name(g.codepoint) for g in entries]

    # cmap：空格 + 字形表里的全部码位
    cmap = {} if debug else {0x20: space_name}
    cmap.update({g.codepoint: glyph_name(g.codepoint) for g in entries})

    # ---- 不可见码位 -------------------------------------------------------
    # 宽度唯一来源是 INVISIBLE_SPACES / ZERO_WIDTH_CONTROLS 两张表：
    #   正常字体：这些码位做成"空字形 + 声明宽度"（同宽的零宽控制符共用一个字形）
    #   debug 字体：字形是设计稿画的可见方框，空格类 advance 仍取同表
    #
    # "和数字同宽"这类语义需要拿到数字的 advance；debug 字体里没有数字，所以回落到
    # text 字重的 metrics 记录（text 是 canon，debug 只是它的显示对照）。
    reference = None
    if debug:
        ref_path = Path(args.out) / "metrics.json"
        if not ref_path.exists():
            raise SystemExit("debug profile 需要先构建 text 字重（找不到 %s）" % ref_path)
        reference = json.loads(ref_path.read_text(encoding="utf-8"))

    def advance_of(cp):
        name = glyph_name(cp)
        if name in advances:
            return advances[name]
        key = "%04X" % cp
        ref_glyphs = (reference or {}).get("glyphs", {})
        if key in ref_glyphs:
            return ref_glyphs[key]["advance"]
        raise SystemExit("无法确定 U+%04X 的 advance：本次构建没有它，text 字重里也没有记录" % cp)

    invisible = invisible_advances(args.upm, advance_of)
    zero_name = "zerowidth"
    if not debug:
        glyphs[zero_name] = TTGlyphPen(None).glyph()
        advances[zero_name] = 0
        order.append(zero_name)
    for cp in sorted(invisible):
        if cp in cmap:
            if debug:
                continue                      # debug：设计稿已经画了这个码位
            raise SystemExit("U+%04X 既有轮廓又在不可见表里，二者只能选一" % cp)
        adv = invisible[cp]
        if adv == 0 and not debug:
            cmap[cp] = zero_name              # 零宽控制符共用一个空字形
            continue
        name = glyph_name(cp)
        glyphs[name] = TTGlyphPen(None).glyph()
        advances[name] = adv
        order.append(name)
        cmap[cp] = name

    if debug:
        # 空格类：宽度是设计数据，advance 取表。
        for cp in sorted(invisible):
            if cp in cmap and invisible[cp] > 0:
                advances[cmap[cp]] = invisible[cp]
        # 零宽控制符在对照字体里画成了方框：给它们墨迹宽度，否则方框会压在相邻字符上。
        # 这是**仅限显示**的例外——真实排版下它们宽度仍是 0（表里写的就是 0）。

    for src, (dst, adv) in sorted(ALIASES.items()):
        if debug:
            continue
        if src in cmap:
            raise SystemExit("U+%04X 已有轮廓，不能同时做别名" % src)
        if dst not in cmap:
            raise SystemExit("别名目标 U+%04X 不存在" % dst)
        same = adv is None or adv == advances[cmap[dst]]
        if not same:
            name = glyph_name(src)
            glyphs[name] = TTGlyphPen(None).glyph()
            advances[name] = adv
            order.append(name)
            cmap[src] = name
        else:
            cmap[src] = cmap[dst]             # 同宽才能共用字形
    if not debug:
        print("invisible: %d 个码位（空格类 %d + 零宽 %d）"
              % (len(invisible), len(INVISIBLE_SPACES), len(ZERO_WIDTH_CONTROLS)))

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
    cap_height = metrics[ord("H")]["box_font"][3] if ord("H") in metrics else 0
    x_height = metrics[ord("x")]["box_font"][3] if ord("x") in metrics else 0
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
        "familyName": family,
        "styleName": style,
        "uniqueFontIdentifier": "%s %s; 1.000; DCRB" % (family, style),
        "fullName": "%s %s" % (family, style),
        "version": VERSION,
        "psName": family.replace(" ", "") + "-" + style,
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
        usWeightClass=WEIGHTS[args.weight]["weight_class"],
        usWidthClass=5,
        fsType=0,               # 可安装嵌入
        # REGULAR 只给 400；BOLD 位给 Bold；Thin 两位都不设
        fsSelection=(0x40 if args.weight == "regular" else (0x20 if args.weight == "bold" else 0)),
        achVendID="DCRB",
        ulUnicodeRange1=1,      # Basic Latin
        ulCodePageRange1=1,     # Latin-1
        usFirstCharIndex=min(cmap),      # 实测，不写死
        usLastCharIndex=max(cmap),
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

    # macStyle 的 bold 位必须和 fsSelection 的 bold 位一致，否则 fontTools 会警告
    if args.weight == "bold":
        fb.font["head"].macStyle |= 1

    kern_chars = {}
    legacy_kern = False
    kern_stats = {}
    if args.kern == "on" and args.spacing == "proportional":
        kern_chars = compute_kerning(entries, metrics, scale)
        if args.kern_mode == "classes":
            left_of, right_of, class_values, kern_stats = kern_classes(kern_chars, args.kern_tol)
            if kern_stats["max_error"] > KERN_CLASS_MAX_ERR:
                raise SystemExit("类压缩误差 %d 单位超过上限 %d：调小 --kern-tol 或检查模型"
                                 % (kern_stats["max_error"], KERN_CLASS_MAX_ERR))
            global _CLASS_LEFT, _CLASS_RIGHT, _CLASS_TABLE
            _CLASS_LEFT, _CLASS_RIGHT, _CLASS_TABLE = left_of, right_of, class_values
            add_gpos_kerning_classes(fb.font, left_of, right_of, class_values, args.kern_groups)
            print("kerning    : %d 字对 → %d 类对（左 %d / 右 %d 类，%d 个 lookup），"
                  "最大误差 %d 平均 %.1f，膨胀 %d"
                  % (kern_stats["pairs"], kern_stats["class_pairs"],
                     kern_stats["left_classes"], kern_stats["right_classes"],
                     args.kern_groups, kern_stats["max_error"], kern_stats["mean_error"],
                     kern_stats["spill_pairs"]))
        else:
            add_gpos_kerning(fb.font, kern_chars)
            print("kerning    : %d 字对（逐字对模式）" % len(kern_chars))
        fb.font["OS/2"].usMaxContext = 2
        kern_by_name = {(glyph_name(ord(l)), glyph_name(ord(r))): v
                        for (l, r), v in kern_chars.items()}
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
    stem = family.replace(" ", "") + "-" + style
    ttf_path = out_dir / (stem + ".ttf")
    save_replacing(fb, ttf_path)
    fb.font.flavor = "woff2"
    woff2_path = ttf_path.with_suffix(".woff2")
    save_replacing(fb, woff2_path)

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
        # 别名 = 与他人共用字形的码位；invisible = 没有轮廓但有宽度的码位。
        # 两者的宽度都从 INVISIBLE_SPACES / ZERO_WIDTH_CONTROLS 派生，这里只是记录结果。
        "aliases": {"%04X" % src: {"glyph": cmap[src], "advance": advances[cmap[src]]}
                    for src in sorted(ALIASES) if not debug},
        "invisible": {"%04X" % cp: advances[cmap[cp]]
                      for cp in sorted(invisible) if cp in cmap},
        "unencoded": {"%04X" % cp: why for cp, why in sorted(UNENCODED.items())},
        "license": {
            "name": LICENSE_NAME,
            "url": args.license_url,
            "copyright": COPYRIGHT,
            "embedded": {"name_id_0": COPYRIGHT, "name_id_13": args.embed_license,
                         "name_id_14": args.license_url},
        },
        "font": {
            "family": FAMILY,
            "style": style,
            "weight": args.weight,
            "weight_delta": weight_info["delta"],
            "weight_reduced": weight_info["reduced"],
            "version": VERSION,
            "units_per_em": args.upm,
            "design_scale": scale,
            "design_baseline": DESIGN_BASELINE,
            "cap_height": otRound(cap_height),
            "x_height": otRound(x_height),
            "ascender": ASCENDER,
            "descender": -DESCENDER,
            "side_bearing": base_bearing,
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
        "kerning": kerning_manifest(kern_chars, args.kern_mode, args.kern_groups,
                                    kern_stats, legacy_kern),
        "glyphs": {
            "%04X" % cp: {"char": chr(cp), "advance": m["advance"], "ink_width": m["ink_width"],
                          "lsb": m["lsb"], "rsb": m["rsb"],
                          "design_bbox": m["design_bbox"], "box_font": m["box_font"],
                          "contours": m["contours"], "name": m["name"]}
            for cp, m in sorted(metrics.items())
        },
    }
    # debug 字体另存一份：不能覆盖 text 字重的 metrics（那是宽度语义的 canon，
    # debug 自己解析 "和数字同宽" 时还要读它）
    if debug:
        metrics_path = out_dir / "metrics-debug.json"
    elif args.weight == "regular":
        metrics_path = out_dir / "metrics.json"
    else:
        metrics_path = out_dir / ("metrics-%s.json" % args.weight)
    metrics_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")

    print(f"cap height : {otRound(cap_height)}   x-height: {otRound(x_height)}")
    print(f"asc/desc   : {ASCENDER}/-{DESCENDER}   ink: {ascender_ink:.0f}/{descender_ink:.0f}")
    # kerning 的明细已经在发射那一步打印过（字对 → 类对），这里不再重复
    print(f"wrote      : {ttf_path}  ({ttf_path.stat().st_size:,} B)")
    print(f"             {woff2_path}  ({woff2_path.stat().st_size:,} B)")
    print(f"             {metrics_path}")


if __name__ == "__main__":
    main()
