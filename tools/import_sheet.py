#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""import_sheet.py — 把「样张式」字形表里的字形抽出来，另存成一张纯数据表。

样张（`sources/design-sheet.svg`）是给人看的：有表头、网格线、行列标签、品牌图，
字形按版面摆放在格子里。拿它当构建输入有两个问题：

  * 加一个字要重排 16 列网格、加行、改标签、改 viewBox —— 改版式而不是改字；
  * 校验和构建都得知道「容器叫什么、在第几行」。

数据表（`sources/glyphs/*.svg`）只有字形分组本身：一张表可以只放一个区块的字符，
加字就是往末尾追加一个 `<g id="uXXXX">`，版面与设计彻底分开。

    python tools/import_sheet.py sources/design-sheet.svg sources/glyphs/basic-latin.svg
    python tools/import_sheet.py in.svg out.svg --container ascii-glyphs --columns 16

字形几何**逐字节原样搬运**（path 的 d、fill-rule、元素自身 transform 都不动），
所以从旧样张切出来的数据表，构建结果与原来完全一致。
"""

from __future__ import annotations

import argparse
import shutil
from xml.etree import ElementTree as ET

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import svgfont as G  # noqa: E402

SVG_NS = "http://www.w3.org/2000/svg"
CELL_W, CELL_H = 46, 58
MARGIN = 24


def extract(source, containers=None):
    """返回 ([(codepoint, element)], defs)。元素是深拷贝；defs 用于 <use> 引用。

    containers 可以是单个 id 或 id 列表（一张样张常把不同性质的码位分成几段）。
    """
    root = ET.parse(source).getroot()
    if containers is None:
        scopes = [root]
    elif isinstance(containers, str):
        scopes = [containers]
    else:
        scopes = list(containers)

    found = {}
    for container in scopes:
        scope = root if container is None else G.find_container(root, container)
        if scope is None:
            raise SystemExit("找不到容器 <g id=%r>：%s" % (container, source))
        if container is not None and scope.get("transform"):
            raise SystemExit("容器带 transform，坐标假设不成立：%s" % container)
        for el in scope.iter():
            if G.localname(el.tag) != "g":
                continue
            m = G.GLYPH_ID.match(el.get("id") or "")
            if not m:
                continue
            cp = int(m.group(1), 16)
            if cp in found:
                if el is found[cp]:
                    continue                      # 同一个元素被两个容器覆盖，无害
                raise SystemExit("重复码位 U+%04X" % cp)
            found[cp] = el
    if not found:
        raise SystemExit("没有找到任何 <g id=\"uXXXX\">：%s" % source)

    defs = next((el for el in root.iter() if G.localname(el.tag) == "defs"), None)
    return sorted(found.items()), defs


def build_sheet(items, title, columns, defs=None):
    """把字形分组按网格重新摆一遍，写出一张只含数据的最小 SVG。

    defs 原样带过来：设计稿里基础字母/附加符号放在 <defs>，字形用 <use> 引用它们，
    搬走 <use> 而丢了 defs 会直接烂掉。
    """
    ET.register_namespace("", SVG_NS)
    rows = (len(items) + columns - 1) // columns
    width = MARGIN * 2 + columns * CELL_W
    height = MARGIN * 2 + rows * CELL_H

    root = ET.Element("{%s}svg" % SVG_NS, {
        "viewBox": "0 0 %d %d" % (width, height),
        "width": str(width),
        "height": str(height),
    })
    root.append(ET.Comment(
        " 数据表：只放字形，构建时只读 <g id=\"uXXXX\">。容器与分组上的 transform 只是"
        "排版位置，不参与设计坐标；设计坐标约定为 y 向下、基线 y=40、大写高 6..40。"
        f" 当前 {len(items)} 个字形。 <defs> 里的部件供 <use> 引用。 "))
    if defs is not None:
        root.append(defs)

    container = ET.SubElement(root, "{%s}g" % SVG_NS, {"id": "glyphs", "fill": "#000000"})
    for idx, (cp, el) in enumerate(items):
        col, row = idx % columns, idx // columns
        x = MARGIN + col * CELL_W
        y = MARGIN + row * CELL_H
        group = ET.SubElement(container, "{%s}g" % SVG_NS, {
            "id": "u%04X" % cp, "transform": "translate(%g, %g)" % (x, y)})
        for child in el:
            group.append(child)  # 原样搬（同一棵树里的元素，这里先摘后挂）

    ET.indent(root, space="  ")
    return ET.ElementTree(root), width, height


def main(argv=None):
    here = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description="样张式字形表 -> 纯数据表")
    ap.add_argument("source", nargs="?", default=str(here / "sources" / "design-sheets" / "basic-latin.svg"))
    ap.add_argument("output", nargs="?", default=str(here / "sources" / "glyphs" / "basic-latin.svg"))
    ap.add_argument("--container", nargs="+", default=["ascii-glyphs"],
                    help="样张里装字形的容器 id，可给多个（留空 = 全文档扫描）")
    ap.add_argument("--columns", type=int, default=16, help="数据表每行放几个字形")
    ap.add_argument("--assigned-only", action="store_true",
                    help="丢弃 Unicode 未分配的码位（Cn）——编码它们等于抢占未来标准")
    args = ap.parse_args(argv)

    items, defs = extract(args.source, args.container or None)

    if args.assigned_only:
        import unicodedata as ud
        dropped = [(cp, el) for cp, el in items if ud.category(chr(cp)) == "Cn"]
        items = [(cp, el) for cp, el in items if ud.category(chr(cp)) != "Cn"]
        if dropped:
            print("丢弃未分配码位: %s" % ", ".join("U+%04X" % cp for cp, _ in dropped))
    tree, width, height = build_sheet(items, Path(args.output).name, args.columns, defs)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out, encoding="utf-8", xml_declaration=False)
    # ElementTree 不写 XML 声明，补一行（也方便区分这是生成物）
    text = out.read_text(encoding="utf-8")
    out.write_text("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n" + text,
                   encoding="utf-8", newline="\n")

    cps = [cp for cp, _ in items]
    print("字形 %d 个  U+%04X..U+%04X" % (len(cps), cps[0], cps[-1]))
    print("写出 %s（%d x %d）" % (out, width, height))


if __name__ == "__main__":
    main()
