#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""svgfont.py — 矢量字形表（SVG）的几何共享层。

只做一件事：把 SVG 里画好的字形变成「轮廓几何」，供 build_font.py（造字体）、
verify_font.py（校验）、specimen.py（出样张）共同使用。

轮廓的表示刻意与 SVG 无关：
    Contour(start=(x,y), segs=[("L", (x,y)), ("C", (x1,y1), (x2,y2), (x,y)), ...])
坐标系是字体坐标系（y 向上、基线 y=0、单位 = 每 em 的设计单位），
所以这里的输出可以直接喂给 TrueType。

路径解析交给 fontTools.svgLib.path（第三方、久经考验，弧线自动转三次贝塞尔），
本模块只负责：仿射变换、轮廓方向、扁平化、光栅化覆盖率。
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path

IDENTITY = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

# ------------------------------------------------------------------ 仿射矩阵


def mat_mul(m, n):
    a1, a2, a3, a4, a5, a6 = m
    b1, b2, b3, b4, b5, b6 = n
    return (a1 * b1 + a3 * b2, a2 * b1 + a4 * b2,
            a1 * b3 + a3 * b4, a2 * b3 + a4 * b4,
            a1 * b5 + a3 * b6 + a5, a2 * b5 + a4 * b6 + a6)


def apply(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


_TRANSFORM = re.compile(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)")
_NUMBERS = re.compile(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")


def parse_transform(text):
    """SVG transform 属性 → 单个 2x3 矩阵（与浏览器一致的左到右复合顺序）。"""
    m = IDENTITY
    if not text:
        return m
    for name, raw in _TRANSFORM.findall(text):
        v = [float(x) for x in _NUMBERS.findall(raw)]
        if name == "matrix" and len(v) >= 6:
            t = tuple(v[:6])
        elif name == "translate":
            t = (1.0, 0.0, 0.0, 1.0, v[0] if v else 0.0, v[1] if len(v) > 1 else 0.0)
        elif name == "scale":
            sx = v[0] if v else 1.0
            sy = v[1] if len(v) > 1 else sx
            t = (sx, 0.0, 0.0, sy, 0.0, 0.0)
        elif name == "rotate":
            a = math.radians(v[0] if v else 0.0)
            ca, sa = math.cos(a), math.sin(a)
            t = (ca, sa, -sa, ca, 0.0, 0.0)
            if len(v) >= 3:
                t = mat_mul(mat_mul((1.0, 0.0, 0.0, 1.0, v[1], v[2]), t),
                            (1.0, 0.0, 0.0, 1.0, -v[1], -v[2]))
        elif name == "skewX":
            t = (1.0, 0.0, math.tan(math.radians(v[0] if v else 0.0)), 1.0, 0.0, 0.0)
        elif name == "skewY":
            t = (1.0, math.tan(math.radians(v[0] if v else 0.0)), 0.0, 1.0, 0.0, 0.0)
        else:
            continue
        m = mat_mul(m, t)
    return m

# ---------------------------------------------------------------------- 轮廓


class Contour:
    """一条闭合轮廓：起点 + 线段/三次贝塞尔段。"""

    __slots__ = ("start", "segs")

    def __init__(self, start):
        self.start = start
        self.segs = []

    def line_to(self, p):
        self.segs.append(("L", p))

    def curve_to(self, c1, c2, p):
        self.segs.append(("C", c1, c2, p))

    def quad_to(self, c, p):
        """二次贝塞尔升阶为三次（TrueType 只有二次，这里统一用三次再降阶）。"""
        x0, y0 = self._current()
        self.curve_to((x0 + 2.0 / 3.0 * (c[0] - x0), y0 + 2.0 / 3.0 * (c[1] - y0)),
                      (p[0] + 2.0 / 3.0 * (c[0] - p[0]), p[1] + 2.0 / 3.0 * (c[1] - p[1])), p)

    def _current(self):
        return self.segs[-1][-1] if self.segs else self.start

    # -- 输出 ----------------------------------------------------------
    def points(self):
        """所有锚点与控制点（含起点），用于粗略包围盒与去重。"""
        out = [self.start]
        for seg in self.segs:
            out.extend(seg[1:])
        return out

    def draw(self, pen):
        pen.moveTo(self.start)
        for seg in self.segs:
            if seg[0] == "L":
                pen.lineTo(seg[1])
            else:
                pen.curveTo(seg[1], seg[2], seg[3])
        pen.closePath()

    def transformed(self, m):
        c = Contour(apply(m, *self.start))
        for seg in self.segs:
            c.segs.append((seg[0],) + tuple(apply(m, *p) for p in seg[1:]))
        return c

    def flattened(self, tol=0.5):
        """自适应折线化，tol 为字体单位下的最大弦高误差。"""
        out = [self.start]
        cur = self.start
        for seg in self.segs:
            if seg[0] == "L":
                p = seg[1]
                out.append(p)
                cur = p
            else:
                _flatten_cubic(cur, seg[1], seg[2], seg[3], out, tol)
                cur = seg[3]
        # 去掉与起点重合的收尾点、以及相邻重复点
        clean = []
        for p in out:
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-9:
                clean.append(p)
        if len(clean) > 1 and math.hypot(clean[0][0] - clean[-1][0],
                                         clean[0][1] - clean[-1][1]) <= 1e-9:
            clean.pop()
        return clean


def _flatten_cubic(p0, p1, p2, p3, out, tol, depth=0):
    dx, dy = p3[0] - p0[0], p3[1] - p0[1]
    seg2 = dx * dx + dy * dy
    d1 = abs((p1[0] - p0[0]) * dy - (p1[1] - p0[1]) * dx)
    d2 = abs((p2[0] - p0[0]) * dy - (p2[1] - p0[1]) * dx)

    def mid(a, b):
        return ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)

    if depth < 18 and (seg2 <= 1e-12 or max(d1, d2) ** 2 > tol * tol * seg2):
        p01, p12, p23 = mid(p0, p1), mid(p1, p2), mid(p2, p3)
        p012, p123 = mid(p01, p12), mid(p12, p23)
        c = mid(p012, p123)
        _flatten_cubic(p0, p01, p012, c, out, tol, depth + 1)
        _flatten_cubic(c, p123, p23, p3, out, tol, depth + 1)
        return
    out.append(p3)


def contours_from_d(d):
    """SVG path 的 d 字符串 → 轮廓列表（尚未做任何坐标变换）。"""
    rec = RecordingPen()
    parse_path(d, rec)
    return contours_from_recording(rec.value)


def contours_from_recording(value):
    """pen 录制结果 → 轮廓列表。字体侧的轮廓（二次贝塞尔）也走这里。"""
    contours = []
    cur = None

    def finish():
        nonlocal cur
        if cur is not None and cur.segs:
            contours.append(cur)
        cur = None

    for op, args in value:
        if op == "moveTo":
            finish()
            cur = Contour(args[0])
        elif op in ("lineTo", "curveTo", "qCurveTo") and cur is None:
            # TrueType / pathops 允许省略首点的 moveTo：曲线自己带着起点
            pts = [p for p in args if p is not None]
            if not pts:
                continue
            cur = Contour(pts[0])
            if op == "lineTo":
                cur.line_to(args[0])
            elif op == "curveTo":
                cur.curve_to(*args)
            else:
                _dispatch_qcurve(cur, args)
        elif op == "lineTo":
            cur.line_to(args[0])
        elif op == "curveTo":
            cur.curve_to(*args)
        elif op == "qCurveTo":
            _dispatch_qcurve(cur, args)
        elif op in ("closePath", "endPath"):
            finish()
        else:  # pragma: no cover - 防御
            raise ValueError("unsupported pen op: %s" % op)
    finish()
    return [c for c in contours if len(c.segs) >= 2]


def _dispatch_qcurve(cur, args):
    """二次曲线：支持 TrueType 的「末点为 None 表示闭合并隐含起点」写法。"""
    pts = list(args)
    closed = bool(pts) and pts[-1] is None
    if closed:
        pts = [p for p in pts if p is not None]
        if not pts:
            return
        # 隐式起点 = 首尾两个控制点的中点；整条轮廓是闭合环
        start = (((pts[-1][0] + pts[0][0]) / 2.0), ((pts[-1][1] + pts[0][1]) / 2.0)) \
            if len(pts) >= 2 else pts[0]
        if not cur.segs and (cur.start[0] != start[0] or cur.start[1] != start[1]):
            cur.start = start
        for k in range(len(pts)):
            c0 = pts[k]
            c1 = pts[(k + 1) % len(pts)]
            cur.quad_to(c0, ((c0[0] + c1[0]) / 2.0, (c0[1] + c1[1]) / 2.0))
        return
    if len(pts) == 1:
        cur.line_to(pts[0])
    elif len(pts) == 2:
        cur.quad_to(pts[0], pts[1])
    else:
        for k in range(len(pts) - 2):
            c0, c1 = pts[k], pts[k + 1]
            cur.quad_to(c0, ((c0[0] + c1[0]) / 2.0, (c0[1] + c1[1]) / 2.0))
        cur.quad_to(pts[-2], pts[-1])


def transform_all(contours, m):
    return [c.transformed(m) for c in contours]

# ------------------------------------------------------------------ 描边
#
# 设计稿里既有"面"（fill）也有"线"（fill="none" + stroke）。字体只认面，所以线要按
# stroke-width / stroke-linecap / stroke-linejoin 加粗成轮廓。文件本身把几何写死了，
# 这里只做换算，不做猜测。

_STROKE_CAPS = {"butt": "BUTT_CAP", "round": "ROUND_CAP", "square": "SQUARE_CAP"}
_STROKE_JOINS = {"miter": "MITER_JOIN", "round": "ROUND_JOIN", "bevel": "BEVEL_JOIN"}


def _centerline_d(tag, el):
    """把可描边的图元换算成中心线路径（d 字符串）。"""
    if tag == "path":
        return el.get("d") or ""
    if tag == "line":
        return "M %s,%s L %s,%s" % (el.get("x1") or 0, el.get("y1") or 0,
                                    el.get("x2") or 0, el.get("y2") or 0)
    if tag == "rect":
        x, y = float(el.get("x") or 0), float(el.get("y") or 0)
        w, h = float(el.get("width") or 0), float(el.get("height") or 0)
        if w <= 0 or h <= 0:
            return ""
        return "M %g,%g H %g V %g H %g Z" % (x, y, x + w, y + h, x)
    if tag in ("circle", "ellipse"):
        cx, cy = float(el.get("cx") or 0), float(el.get("cy") or 0)
        if tag == "circle":
            rx = ry = float(el.get("r") or 0)
        else:
            rx, ry = float(el.get("rx") or 0), float(el.get("ry") or 0)
        if rx <= 0 or ry <= 0:
            return ""
        return ("M %g,%g A %g,%g 0 1,0 %g,%g A %g,%g 0 1,0 %g,%g Z"
                % (cx - rx, cy, rx, ry, cx + rx, cy, rx, ry, cx - rx, cy))
    raise ValueError("描边只支持 path/line/rect/circle/ellipse，遇到 <%s>" % tag)


def parse_dasharray(value):
    """SVG 的 stroke-dasharray → [float] 或 None。"""
    if not value or value.strip().lower() == "none":
        return None
    return [float(v) for v in _NUMBERS.findall(value)]


def stroke_to_contours(d, width, cap="butt", join="miter", miter_limit=4.0,
                       dash_array=None, dash_offset=0.0):
    """路径 → 描边轮廓。开路径保持开放（用 parse_path，尊重 Z），虚线按 dasharray 断。"""
    import pathops

    center = pathops.Path()
    parse_path(d, center.getPen())
    cap_enum = getattr(pathops.LineCap, _STROKE_CAPS.get((cap or "butt").strip(), "BUTT_CAP"))
    join_enum = getattr(pathops.LineJoin, _STROKE_JOINS.get((join or "miter").strip(), "MITER_JOIN"))
    center.convertConicsToQuads()
    center.stroke(float(width), cap_enum, join_enum, float(miter_limit),
                  dash_array or None, float(dash_offset))
    center.convertConicsToQuads()
    rec = RecordingPen()
    center.draw(rec)
    return contours_from_recording(rec.value)


# ------------------------------------------------------------------ 图元形状

_KAPPA = 4.0 * (math.sqrt(2.0) - 1.0) / 3.0


def rect_contours(x, y, w, h):
    c = Contour((x, y))
    c.line_to((x + w, y))
    c.line_to((x + w, y + h))
    c.line_to((x, y + h))
    return [c]


def circle_contours(cx, cy, r):
    """四段三次贝塞尔近似整圆。"""
    k = _KAPPA * r
    c = Contour((cx + r, cy))
    c.curve_to((cx + r, cy + k), (cx + k, cy + r), (cx, cy + r))
    c.curve_to((cx - k, cy + r), (cx - r, cy + k), (cx - r, cy))
    c.curve_to((cx - r, cy - k), (cx - k, cy - r), (cx, cy - r))
    c.curve_to((cx + k, cy - r), (cx + r, cy - k), (cx + r, cy))
    return [c]


def ellipse_contours(cx, cy, rx, ry):
    kx, ky = _KAPPA * rx, _KAPPA * ry
    c = Contour((cx + rx, cy))
    c.curve_to((cx + rx, cy + ky), (cx + kx, cy + ry), (cx, cy + ry))
    c.curve_to((cx - kx, cy + ry), (cx - rx, cy + ky), (cx - rx, cy))
    c.curve_to((cx - rx, cy - ky), (cx - kx, cy - ry), (cx, cy - ry))
    c.curve_to((cx + kx, cy - ry), (cx + rx, cy - ky), (cx + rx, cy))
    return [c]


def polygon_contour(points):
    if len(points) < 3:
        return []
    c = Contour(points[0])
    for p in points[1:]:
        c.line_to(p)
    return [c]


def localname(tag):
    return tag.rsplit("}", 1)[-1]


def collect_shapes(el, m, out, resolver=None, depth=0, dashed=None):
    """把一棵 SVG 子树摊平成 [(contours, evenodd)]，坐标为调用方给的空间。

    resolver 是 {id: element}，用于解析 <use href="#...">——设计稿常把基础字母和
    附加符号放进 <defs>，再用 <use> 拼出带变音符号的字母。
    """
    tag = localname(el.tag)
    m2 = mat_mul(m, parse_transform(el.get("transform")))
    if tag in ("g", "a", "switch", "symbol"):
        for child in el:
            collect_shapes(child, m2, out, resolver, depth, dashed)
        return
    if tag == "use":
        if resolver is None or depth > 16:
            raise ValueError("无法解析 <use>：缺少 defs 或引用过深")
        href = (el.get("href") or el.get("{http://www.w3.org/1999/xlink}href") or "").strip()
        target = resolver.get(href.lstrip("#"))
        if target is None:
            raise ValueError("<use> 引用了不存在的 id：%r" % href)
        x = float(el.get("x") or 0.0)
        y = float(el.get("y") or 0.0)
        # SVG 语义：被引用内容先按 x/y 平移，再受 use 自身 transform 影响
        collect_shapes(target, mat_mul(m2, (1.0, 0.0, 0.0, 1.0, x, y)), out, resolver,
                   depth + 1, dashed)
        return
    if tag in ("text", "title", "desc", "style", "defs", "metadata"):
        return  # 字面无贡献（<line> 不在此列：它只有描边，交给下面的描边分支）
    odd = (el.get("fill-rule") or "").strip() == "evenodd"
    if el.get("fill", "").strip().lower() == "none":
        stroke = (el.get("stroke") or "").strip()
        if not stroke or stroke.lower() == "none":
            return  # 既无填充也无描边：表格线、辅助框之类，不是字形
        width = float(el.get("stroke-width") or 1.0)
        cap = el.get("stroke-linecap") or "butt"
        join = el.get("stroke-linejoin") or "miter"
        d = _centerline_d(tag, el)
        if not d:
            return
        dashes = parse_dasharray(el.get("stroke-dasharray"))
        if dashes and dashed is not None:
            dashed.add(True)              # 这个字形含虚线：像素比对不适用
        stroked = stroke_to_contours(
            d, width, cap, join, dash_array=dashes,
            dash_offset=float(el.get("stroke-dashoffset") or 0.0))
        stroked = [c for c in stroked if len(c.segs) >= 2]
        if stroked:
            out.append((transform_all(stroked, m2), False))
        return
    contours = []
    if tag == "path":
        contours = contours_from_d(el.get("d") or "")
    elif tag == "rect":
        if el.get("rx") or el.get("ry"):
            raise ValueError("rounded rect not supported yet: %r" % el.attrib)
        w = float(el.get("width") or 0)
        h = float(el.get("height") or 0)
        if w > 0 and h > 0:
            contours = rect_contours(float(el.get("x") or 0), float(el.get("y") or 0), w, h)
    elif tag == "circle":
        r = float(el.get("r") or 0)
        if r > 0:
            contours = circle_contours(float(el.get("cx") or 0), float(el.get("cy") or 0), r)
    elif tag == "ellipse":
        rx, ry = float(el.get("rx") or 0), float(el.get("ry") or 0)
        if rx > 0 and ry > 0:
            contours = ellipse_contours(float(el.get("cx") or 0), float(el.get("cy") or 0), rx, ry)
    elif tag in ("polygon", "polyline"):
        vals = [float(v) for v in _NUMBERS.findall(el.get("points") or "")]
        contours = polygon_contour(list(zip(vals[0::2], vals[1::2])))
    else:
        raise ValueError("unsupported element inside glyph sheet: <%s>" % tag)
    contours = [c for c in contours if len(c.segs) >= 2]
    if contours:
        out.append((transform_all(contours, m2), odd))


# ----------------------------------------------------------------- 字形表读取
#
# 一张「字形表」就是若干个 <g id="uXXXX"> 分组：
#   * 分组自身的 transform 是版面摆放，不属于字形设计，因此矩阵从分组**内部**开始累积，
#     拿到的就是作者画图时的设计坐标（y 向下、基线 y=40、大写高 6..40）。
#   * 除分组以外的任何东西（表格线、行标签、标题、品牌图）都不参与构建。
# 于是「数据表」和「样张」可以是两种文件：数据表极简、便于加字；样张可以随便排版。

GLYPH_ID = re.compile(r"^u([0-9A-Fa-f]{4})$")


class SheetGlyph:
    """字形表里的一个格子。shapes 的坐标 = 该字形自己的设计坐标（未受版面摆放影响）。"""

    __slots__ = ("codepoint", "shapes", "placement", "sheet", "dashed")

    def __init__(self, codepoint, shapes, placement, sheet="", dashed=False):
        self.codepoint = codepoint
        self.shapes = shapes          # [(contours, evenodd)]
        self.placement = placement    # 字形页里的 translate/scale，仅用于说明
        self.sheet = sheet            # 来自哪张表（多表合并时用于报错定位）
        self.dashed = dashed          # 含虚线描边：相位由渲染器决定，像素比对不适用

    def contours(self):
        return [c for cs, _ in self.shapes for c in cs]


def find_container(root, sheet_id):
    for el in root.iter():
        if localname(el.tag) == "g" and el.get("id") == sheet_id:
            return el
    return None


def load_sheet(svg_path, sheet_id=None):
    """读一张字形表。sheet_id 给定时只取该容器内的字形，否则全文档扫描。"""
    root = ET.parse(svg_path).getroot()
    scope = root
    if sheet_id:
        scope = find_container(root, sheet_id)
        if scope is None:
            raise ValueError("no <g id=%r> in %s" % (sheet_id, svg_path))
        if scope.get("transform"):
            raise ValueError("sheet group carries a transform; offset assumption broken")

    glyphs = []
    seen = set()
    resolver = {el.get("id"): el for el in root.iter() if el.get("id")}
    for el in scope.iter():
        if localname(el.tag) != "g":
            continue
        m = GLYPH_ID.match(el.get("id") or "")
        if not m:
            continue
        cp = int(m.group(1), 16)
        if cp in seen:
            raise ValueError("%s: duplicate glyph U+%04X" % (svg_path, cp))
        seen.add(cp)
        shapes = []
        dashed = set()
        for sub in el:
            collect_shapes(sub, IDENTITY, shapes, resolver, dashed=dashed)
        glyphs.append(SheetGlyph(cp, shapes, el.get("transform") or "", str(svg_path),
                                 dashed=bool(dashed)))
    glyphs.sort(key=lambda g: g.codepoint)
    return glyphs


def resolve_sheets(sources):
    """文件 / 目录 / 路径列表 → 排好序的路径列表。"""
    if isinstance(sources, (str, Path)):
        sources = [sources]
    paths = []
    for src in sources:
        src = Path(src)
        if src.is_dir():
            found = sorted(p for p in src.glob("*.svg") if p.is_file())
            if not found:
                raise ValueError("no .svg files in %s" % src)
            paths.extend(found)
        elif src.is_file():
            paths.append(src)
        else:
            raise ValueError("sheet not found: %s" % src)
    # 去重但保持顺序
    seen, ordered = set(), []
    for p in paths:
        rp = p.resolve()
        if rp not in seen:
            seen.add(rp)
            ordered.append(p)
    return ordered


def load_sheets(sources, sheet_id=None):
    """读多张表并合并。返回 (glyphs, [(path, count), ...])。

    跨表重复的码位直接报错——加字时最怕的就是两张表都写了同一个码位。
    """
    paths = resolve_sheets(sources)
    merged = {}
    per_sheet = []
    for path in paths:
        glyphs = load_sheet(path, sheet_id)
        per_sheet.append((path, len(glyphs)))
        for g in glyphs:
            if g.codepoint in merged:
                raise ValueError("U+%04X 同时出现在 %s 和 %s"
                                 % (g.codepoint, merged[g.codepoint].sheet, g.sheet))
            merged[g.codepoint] = g
    if not merged:
        raise ValueError("no glyphs found in %s" % ", ".join(str(p) for p in paths))
    return [merged[cp] for cp in sorted(merged)], per_sheet


def bounds(contours):
    """轮廓的精确包围盒（曲线走极值求解，不是控制点包络）。"""
    pen = BoundsPen(None)
    for c in contours:
        c.draw(pen)
    return pen.bounds  # (xMin, yMin, xMax, yMax) 或 None


def signed_area(poly):
    """折线多边形的有向面积；字体坐标系（y 向上）里顺时针为负。"""
    area = 0.0
    n = len(poly)
    for k in range(n):
        x0, y0 = poly[k]
        x1, y1 = poly[(k + 1) % n]
        area += x0 * y1 - x1 * y0
    return area / 2.0


def point_in_poly(poly, pt):
    x, y = pt
    inside = False
    n = len(poly)
    for k in range(n):
        x0, y0 = poly[k]
        x1, y1 = poly[(k + 1) % n]
        if (y0 > y) != (y1 > y):
            t = (y - y0) / (y1 - y0)
            if x < x0 + t * (x1 - x0):
                inside = not inside
    return inside


def normalize_directions(contours, tol=0.5):
    """让同一 path 内的轮廓按嵌套层数交替方向：偶数层顺时针（外轮廓），奇数层逆时针（孔）。

    这样把所有 path 合并成一个字形、用 nonzero 填充规则时，
    重叠的独立形状（比如 '#' 的两笔）自然求并集，而反方向的孔会被抵消。
    """
    polys = [c.flattened(tol) for c in contours]
    depths = []
    for i, poly in enumerate(polys):
        probe = _interior_probe(poly)
        depth = 0
        for j, other in enumerate(polys):
            if i != j and point_in_poly(other, probe):
                depth += 1
        depths.append(depth)

    out = []
    for c, poly, depth in zip(contours, polys, depths):
        want_clockwise = (depth % 2 == 0)
        area = signed_area(poly)
        if (area > 0) == want_clockwise:  # 面积>0 是逆时针，需要顺时针时方向要反过来
            out.append(_reversed_contour(c))
        else:
            out.append(c)
    return out


def _interior_probe(poly):
    """取一个确定落在多边形内部的点：用最长边中点沿内法线挪一点点。"""
    best = None
    n = len(poly)
    for k in range(n):
        a, b = poly[k], poly[(k + 1) % n]
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if best is None or d > best[0]:
            best = (d, a, b)
    _, a, b = best
    mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
    ex, ey = b[0] - a[0], b[1] - a[1]
    length = math.hypot(ex, ey) or 1.0
    nx, ny = -ey / length, ex / length
    area = signed_area(poly)
    if area < 0:  # 顺时针：内法线指向右侧
        nx, ny = -nx, -ny
    step = min(length, 1.0) * 0.02
    cand = (mx + nx * step, my + ny * step)
    return cand if point_in_poly(poly, cand) else (mx, my)


def _reversed_contour(c):
    """沿轮廓反向：段顺序倒转、每段控制点顺序倒转。"""
    verts = [c.start]
    ops = []
    for seg in c.segs:
        if seg[0] == "L":
            verts.append(seg[1])
            ops.append(("L",))
        else:
            verts.extend(seg[1:])
            ops.append(("C",))

    # 构造 (起点, 段) 序列以便倒序重建
    seq = []
    idx = 0
    pos = verts[0]
    for op in ops:
        if op[0] == "L":
            seq.append(("L", pos, verts[idx + 1]))
            idx += 1
            pos = verts[idx]
        else:
            seq.append(("C", pos, verts[idx + 1], verts[idx + 2], verts[idx + 3]))
            idx += 3
            pos = verts[idx]

    new_start = pos
    out = Contour(new_start)
    for kind, *pts in reversed(seq):
        if kind == "L":
            out.line_to(pts[0])
        else:  # (p0, c1, c2, p3) 倒过来是 p3 --c2,c1--> p0
            out.curve_to(pts[2], pts[1], pts[0])
    return out

# ------------------------------------------------------------------ 字重偏移
#
# 本字体是单线条（等粗）几何体，所以「Bold / Thin」可以由 Regular 母版**均匀偏移**得到：
# 把每个字形解算成填充区域，再沿轮廓法向外扩/内缩 delta。细节字形（©®‰¶ 这类小孔、
# 内嵌字母）靠逐字形覆盖表收小偏移量，见 build_font.py 的 WEIGHT_OFFSETS。


def offset_shapes(shapes, delta):
    """把 [(contours, evenodd)] 解算成区域后按 delta 偏移（>0 加粗，<0 变细）。

    返回新的 shapes（单个 nonzero 区域）：pathops 已按各 path 自己的填充规则解算过，
    所以孔和并集都已生效，后续不需要再靠绕向表达。
    """
    import pathops

    region = None
    for contours, odd in shapes:
        p = pathops.Path()
        pen = p.getPen()
        for c in contours:
            c.draw(pen)
        p.fillType = pathops.FillType.EVEN_ODD if odd else pathops.FillType.WINDING
        p.simplify()
        region = p if region is None else pathops.op(region, p, pathops.PathOp.UNION)
    if region is None:
        return []

    if abs(delta) < 1e-9:                 # 只要解算结果，不做偏移
        rec = RecordingPen()
        region.convertConicsToQuads()
        region.draw(rec)
        contours = contours_from_recording(rec.value)
        return [(contours, False)] if contours else []

    stroked = pathops.Path()
    region.draw(pathops.PathPen(stroked))
    stroked.stroke(2.0 * abs(delta), pathops.LineCap.BUTT_CAP,
                   pathops.LineJoin.MITER_JOIN, 4.0)
    stroked.convertConicsToQuads()
    op = pathops.PathOp.UNION if delta > 0 else pathops.PathOp.DIFFERENCE
    out = pathops.op(region, stroked, op)
    out.convertConicsToQuads()

    rec = RecordingPen()
    out.draw(rec)
    contours = contours_from_recording(rec.value)
    return [(contours, False)] if contours else []


# ------------------------------------------------------------------ 规范等价
#
# Unicode 里有些码位是"同一个字符的两种写法"（Å U+00C5 与 ANGSTROM SIGN U+212B、
# K U+004B 与 KELVIN SIGN U+212A）。排版上它们必须同形，否则同一段文本换个码位就变形。
#
# 这里从 Unicode 数据**推导**等价关系（NFD 相同即等价），而不是手写清单：
#   * 用 NFD（规范分解）而不是 NFKD（兼容分解）——后者会把 ª 归到 a、℃ 归到 C，
#     那些是"长得像但语义不同"，本来就不该同形


def canonical_groups(codepoints):
    """把码位按规范等价（NFD 相同）分组，只返回成员数 > 1 的组。"""
    import unicodedata as ud

    buckets = {}
    for cp in codepoints:
        key = ud.normalize("NFD", chr(cp))
        buckets.setdefault(key, []).append(cp)
    return [tuple(sorted(v)) for v in buckets.values() if len(v) > 1]


# ------------------------------------------------------------------ 光栅化


def sample_outline(contours, step=4.0, flat_tol=0.25):
    """沿轮廓按弧长均匀取点（当前坐标系），用于量两条轮廓线之间的距离。"""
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
    if not pts:
        return np.zeros((0, 2))
    return np.asarray(pts, dtype=float)


def _edges_of(contours, flat_tol=0.25):
    """轮廓 → (x0, y0, x1, y1) 边数组；水平边对射线法无贡献，直接丢弃。"""
    ax, ay, bx, by = [], [], [], []
    for c in contours:
        poly = c if isinstance(c, list) else c.flattened(flat_tol)
        n = len(poly)
        for k in range(n):
            xa, ya = poly[k]
            xb, yb = poly[(k + 1) % n]
            if ya != yb:
                ax.append(xa)
                ay.append(ya)
                bx.append(xb)
                by.append(yb)
    return (np.asarray(ax, dtype=float), np.asarray(ay, dtype=float),
            np.asarray(bx, dtype=float), np.asarray(by, dtype=float))


def coverage(shapes, window, cols, rows, ss=3):
    """覆盖率矩阵（0..1，float 数组）。

    逐扫描线求交点、用 searchsorted 判定每个采样点是否在内部：
    每条扫描线只做一次 numpy 排序，不再对每个像素跑 Python 循环。
    非零绕数用方向累积，奇偶规则用交点计数的奇偶，与 SVG 的两种填充规则一致。

    shapes: [(contours, evenodd)]，同一字形的多个 shape 求并集。
    window: (x0, y0, x1, y1) 采样范围。
    """
    x0, y0, x1, y1 = window
    cw, ch = (x1 - x0) / cols, (y1 - y0) / rows
    xs = x0 + (np.arange(cols * ss) + 0.5) * (cw / ss)
    ys = y0 + (np.arange(rows * ss) + 0.5) * (ch / ss)
    inside = np.zeros((len(ys), len(xs)), dtype=bool)
    flat_tol = min(cw, ch) / 8.0   # 折线化误差远小于一格，避免面积系统性偏小

    for contours, evenodd in shapes:
        ax, ay, bx, by = _edges_of(contours, flat_tol)
        if not len(ax):
            continue
        dy_sign = np.where(by > ay, 1, -1).astype(np.int32)
        for j, y in enumerate(ys):
            straddle = (ay > y) != (by > y)
            if not straddle.any():
                continue
            ya, yb = ay[straddle], by[straddle]
            t = (y - ya) / (yb - ya)
            xc = ax[straddle] + t * (bx[straddle] - ax[straddle])
            order = np.argsort(xc, kind="stable")
            xc = xc[order]
            idx = np.searchsorted(xc, xs, side="right")  # 该点左侧的交点个数
            if evenodd:
                row = (idx % 2) == 1
            else:
                wind = np.concatenate(([0], np.cumsum(dy_sign[straddle][order])))
                row = wind[idx] != 0
            inside[j] |= row

    cov = inside.reshape(rows, ss, cols, ss).mean(axis=(1, 3))
    return np.clip(cov, 0.0, 1.0)

