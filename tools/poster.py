"""把字体里的文字变成 SVG 轮廓路径，并生成一张机能风宣传海报。

为什么不用 <text font-family=...>：海报要"打开就长得对"，不能依赖读者装了这套字体。
所以用 HarfBuzz 排好版（含 kerning），再把每个字形取成路径，最终 SVG 里没有 <text>。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = {
    "thin": ROOT / "fonts" / "dataCerebrumDisplay-Thin.ttf",
    "regular": ROOT / "fonts" / "dataCerebrumDisplay-Regular.ttf",
    "bold": ROOT / "fonts" / "dataCerebrumDisplay-Bold.ttf",
}

# ---------------------------------------------------------------- 字体与排版
_cache = {}


def load(weight):
    if weight not in _cache:
        path = str(FONTS[weight])
        blob = hb.Blob.from_file_path(path)
        face = hb.Face(blob)
        font = hb.Font(face)
        tt = TTFont(path)
        _cache[weight] = {
            "tt": tt,
            "hb": font,
            "upem": tt["head"].unitsPerEm,
            "order": tt.getGlyphOrder(),
            "glyphset": tt.getGlyphSet(),
        }
    return _cache[weight]


def shape(weight, text, size, tracking=0.0, features=None):
    """返回 (字形的 SVG 路径列表, 总宽)。tracking 单位 = em 的千分比。"""
    f = load(weight)
    if not text:
        return [], 0.0
    buf = hb.Buffer()
    buf.add_str(text)
    # 纯符号串（制表符、方块）推不出 script，会让 shape 直接失败；
    # 海报里全是拉丁排印，显式指定方向与 script 最可预测
    buf.direction = "ltr"
    buf.script = "Latn"
    buf.language = "en"
    hb.shape(f["hb"], buf, features or {"kern": True, "liga": True})
    if buf.glyph_infos is None:
        raise RuntimeError("HarfBuzz 整形失败: %r" % text[:40])
    scale = size / f["upem"]
    pen_paths = []
    x = 0.0
    track = tracking / 1000.0 * size
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = f["order"][info.codepoint]
        d = glyph_path(f, name)
        pen_paths.append({
            "d": d,
            "x": x + pos.x_offset * scale,
            "y": -pos.y_offset * scale,
            "adv": pos.x_advance * scale,
        })
        x += pos.x_advance * scale + track
    total = x - track if pen_paths else 0.0
    return pen_paths, total


def glyph_path(f, name):
    key = ("path", id(f), name)
    if key in _cache:
        return _cache[key]
    rec = DecomposingRecordingPen(f["glyphset"])
    f["glyphset"][name].draw(rec)
    spen = SVGPathPen(f["glyphset"], ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
    rec.replay(spen)
    d = spen.getCommands()
    _cache[key] = d
    return d


def run_svg(weight, text, x, y, size, tracking=0.0, fill="currentColor",
            anchor="start", features=None):
    """一段文字的 SVG 片段：每个字形一个 <path>，共享一个 <g> 的平移。"""
    glyphs, width = shape(weight, text, size, tracking, features)
    if anchor == "end":
        x -= width
    elif anchor == "middle":
        x -= width / 2.0
    scale = size / load(weight)["upem"]
    parts = ['<g transform="translate(%.2f %.2f)" fill="%s">' % (x, y, fill)]
    for g in glyphs:
        if not g["d"]:
            continue
        parts.append('<path transform="translate(%.2f %.2f) scale(%.6f %.6f)" d="%s"/>'
                     % (g["x"], g["y"], scale, -scale, g["d"]))
    parts.append("</g>")
    return "\n".join(parts), width


def text_width(weight, text, size, tracking=0.0):
    return shape(weight, text, size, tracking)[1]
