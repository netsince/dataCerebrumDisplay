#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""license_page.py — 用这套字重新呈现 fnSPPL 1.0。

输出两件：
  docs/license.html  HTML 里是**真文字**（可选中/搜索/读屏）——许可证是法律文本，
                     不能做成轮廓图，否则复制不了、读屏也读不到。
  docs/license-cover.svg
                     封面用轮廓（HarfBuzz 排版 + 字形路径），和海报同一套语气。

条款结构从 LICENSE 现场解析：大写短行 = 章节标题，`1.1` 这类编号 = 条款，其余合并成段。
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import poster as P  # noqa: E402

LICENSE = ROOT / "LICENSE"
OUT_HTML = ROOT / "docs" / "license.html"
OUT_COVER = ROOT / "docs" / "license-cover.svg"

FAMILY = "dataCerebrum Display"
LICENSE_URL = "https://licenses.netsince.com/fnSPPL-1.0"

INK = "#111111"
DIM = "#787878"
LINE = "#E1E1E1"
PAPER = "#FAFAF7"
ACC = "#E8382A"

CLAUSE = re.compile(r"^(\d+(?:\.\d+)*)\s+(.*)$")


# ------------------------------------------------------------------ 解析
def parse(text):
    lines = text.splitlines()
    doc = {"title": [], "tagline": "", "copyright": "", "notices": "", "sections": []}

    # 前导：标题两行 / 说明 / 版权 / 通知
    idx = 0
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    while idx < len(lines) and lines[idx].strip():
        doc["title"].append(lines[idx].strip())
        idx += 1
        if len(doc["title"]) == 2:
            break
    rest = [l for l in lines[idx:] if l.strip()]
    if rest:
        doc["tagline"] = rest[0].strip()
    for line in rest[1:]:
        if line.strip().startswith("Copyright"):
            doc["copyright"] = line.strip()
        elif line.strip().startswith("Requests for"):
            doc["notices"] = line.strip()

    current = None
    buf = []
    for line in lines:
        s = line.strip()
        if not s:
            if buf and current is not None:
                current["blocks"].append(tuple(buf))
                buf = []
            continue
        if s.startswith("Copyright") or s.startswith("Requests for"):
            continue
        if s == doc["tagline"] or s in doc["title"]:
            continue
        # 章节标题：全大写、短、不以句号结尾
        if s.isupper() and len(s) < 60 and not s.endswith("."):
            if buf and current is not None:
                current["blocks"].append(tuple(buf))
                buf = []
            current = {"name": s, "blocks": []}
            doc["sections"].append(current)
            continue
        if current is not None:
            buf.append(s)
    if buf and current is not None:
        current["blocks"].append(tuple(buf))
    return doc


def blocks_of(section):
    """把章节内容整理成 [(kind, number, text)]：clause 合并成一段，其余是普通段落。"""
    out = []
    for raw in section["blocks"]:
        joined = " ".join(raw)
        m = CLAUSE.match(joined)
        if m:
            out.append(("clause", m.group(1), m.group(2)))
        elif len(raw) > 1 and CLAUSE.match(raw[0]):
            # 编号在首行、内容续行
            m = CLAUSE.match(raw[0])
            out.append(("clause", m.group(1), " ".join([m.group(2)] + list(raw[1:]))))
        else:
            out.append(("para", "", joined))
    return out


def words(s):
    return re.findall(r"\S+", s)


def check_roundtrip(doc, source_text):
    """把解析结果按文档顺序拼回去，和要求它覆盖的原文字比对。"""
    pieces = []
    pieces.extend(doc["title"])
    pieces.append(doc["tagline"])
    pieces.append(doc["copyright"])
    pieces.append(doc["notices"])
    for sec in doc["sections"]:
        pieces.append(sec["name"])
        for kind, num, text in blocks_of(sec):
            if kind == "clause":
                pieces.append(num)
            pieces.append(text)
    rendered = words(" ".join(pieces))
    original = words(" ".join(
        line for line in source_text.splitlines() if line.strip()))
    if rendered != original:
        # 找出第一处不同，报出来
        for i, (a, b) in enumerate(zip(rendered, original)):
            if a != b:
                raise SystemExit("license 自检失败：第 %d 个词不同（呈现 %r / 原文 %r）"
                                 % (i, a, b))
        raise SystemExit("license 自检失败：词数不同（呈现 %d / 原文 %d）"
                         % (len(rendered), len(original)))
    return len(rendered)


# ------------------------------------------------------------------ HTML
def build_html(doc):
    title = doc["title"][0] if doc["title"] else "License"
    version = doc["title"][1] if len(doc["title"]) > 1 else ""
    short = "fnSPPL"
    m = re.search(r"\(([a-zA-Z]+)\)", title)
    if m:
        short = m.group(1)

    toc = "\n".join(
        '<li><a href="#s%d"><span class="n">%02d</span>%s</a></li>'
        % (i, i + 1, html.escape(sec["name"]))
        for i, sec in enumerate(doc["sections"]))

    body = []
    for i, sec in enumerate(doc["sections"]):
        body.append('<section id="s%d">' % i)
        body.append('<h2><span class="num">%02d</span>%s</h2>' % (i + 1, html.escape(sec["name"])))
        for kind, num, text in blocks_of(sec):
            if kind == "clause":
                body.append('<p class="cl"><span class="cn">%s</span>%s</p>'
                            % (html.escape(num), html.escape(text)))
            else:
                body.append("<p>%s</p>" % html.escape(text))
        body.append("</section>")

    doc_html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} {html.escape(version)}</title>
<style>
  @font-face {{
    font-family: "{FAMILY}";
    src: url("../fonts/dataCerebrumDisplay-Regular.woff2") format("woff2");
    font-weight: 400; font-display: block;
  }}
  @font-face {{
    font-family: "{FAMILY}";
    src: url("../fonts/dataCerebrumDisplay-Bold.woff2") format("woff2");
    font-weight: 700; font-display: block;
  }}
  @font-face {{
    font-family: "{FAMILY}";
    src: url("../fonts/dataCerebrumDisplay-Thin.woff2") format("woff2");
    font-weight: 300; font-display: block;
  }}
  :root {{ --ink: {INK}; --dim: {DIM}; --line: {LINE}; --paper: {PAPER}; --acc: {ACC}; }}
  * {{ box-sizing: border-box; }}
  body {{
    background: var(--paper); color: var(--ink); margin: 0;
    font-family: "{FAMILY}", ui-monospace, monospace;
    font-size: 15px; line-height: 1.62;
    -webkit-font-smoothing: antialiased;
  }}
  .page {{ max-width: 1180px; margin: 0 auto; padding: 64px 56px 96px; }}
  .meta {{
    display: flex; justify-content: space-between; gap: 24px;
    font-size: 9px; letter-spacing: .18em; text-transform: uppercase; color: var(--dim);
    border-bottom: 1.5px solid var(--ink); padding-bottom: 10px;
  }}
  .masthead {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 48px; align-items: end;
               margin: 46px 0 12px; }}
  .mark {{ font-weight: 700; font-size: clamp(64px, 11vw, 132px); line-height: .92;
           letter-spacing: -.03em; margin: 0; }}
  .ver {{ font-weight: 300; font-size: 28px; letter-spacing: .06em; color: var(--dim); }}
  .fullname {{ font-size: 19px; margin: 14px 0 0; max-width: 34em; }}
  .facts {{ font-size: 11px; letter-spacing: .04em; }}
  .facts div {{ display: flex; justify-content: space-between; gap: 16px;
                border-bottom: 1px solid var(--line); padding: 5px 0; }}
  .facts span:first-child {{ color: var(--dim); letter-spacing: .16em; text-transform: uppercase;
                             font-size: 9px; }}
  .lede {{ font-size: 17px; max-width: 46em; margin: 26px 0 0; }}
  .lede b {{ font-weight: 700; }}
  nav {{ margin: 42px 0 8px; border-top: 1.5px solid var(--ink); padding-top: 14px; }}
  nav p {{ font-size: 9px; letter-spacing: .2em; text-transform: uppercase; color: var(--acc);
           margin: 0 0 10px; }}
  nav ol {{ list-style: none; margin: 0; padding: 0; columns: 2; column-gap: 56px; }}
  nav li {{ margin: 0 0 7px; font-size: 12px; }}
  nav a {{ color: var(--ink); text-decoration: none; display: flex; gap: 12px; }}
  nav a:hover {{ color: var(--acc); }}
  nav .n {{ color: var(--dim); font-size: 10px; letter-spacing: .08em; min-width: 18px; }}
  main {{ margin-top: 34px; }}
  section {{ margin: 0 0 34px; }}
  h2 {{
    font-size: 12px; letter-spacing: .2em; text-transform: uppercase; font-weight: 700;
    margin: 34px 0 14px; padding-top: 12px; border-top: 1px solid var(--line);
    display: flex; gap: 16px; align-items: baseline;
  }}
  h2 .num {{ color: var(--acc); font-size: 10px; letter-spacing: .12em; }}
  p {{ margin: 0 0 12px; max-width: 62em; }}
  p.cl {{ padding-left: 54px; text-indent: -54px; }}
  p.cl .cn {{ color: var(--dim); font-size: 12px; letter-spacing: .06em;
              display: inline-block; width: 54px; text-indent: 0; }}
  footer {{
    margin-top: 56px; border-top: 1.5px solid var(--ink); padding-top: 14px;
    display: flex; justify-content: space-between; gap: 24px; flex-wrap: wrap;
    font-size: 10px; color: var(--dim); letter-spacing: .1em;
  }}
  footer a {{ color: var(--ink); text-decoration: none; border-bottom: 1px solid var(--line); }}
  .bib {{ font-size: 10px; color: var(--dim); letter-spacing: .1em; margin-top: 8px; }}
  @media print {{
    body {{ background: #fff; font-size: 10.5pt; }}
    .page {{ padding: 0; max-width: none; }}
    nav, .facts {{ break-inside: avoid; }}
    section {{ break-inside: auto; }}
    h2 {{ break-after: avoid; }}
    a {{ color: var(--ink); }}
  }}
  @media (max-width: 820px) {{
    .masthead {{ grid-template-columns: 1fr; gap: 24px; }}
    nav ol {{ columns: 1; }}
    .page {{ padding: 36px 22px 60px; }}
  }}
</style>
</head>
<body>
<div class="page">

  <div class="meta">
    <span>{html.escape(short)} · Font Software License</span>
    <span>{html.escape(version)}</span>
    <span>{html.escape(doc["copyright"].replace("Copyright (c) ", "© "))}</span>
  </div>

  <div class="masthead">
    <div>
      <h1 class="mark">{html.escape(short)}</h1>
      <p class="fullname">{html.escape(title)}<br><span class="ver">{html.escape(version)}</span></p>
    </div>
    <div class="facts">
      <div><span>Publisher</span><span>netSince.com</span></div>
      <div><span>Applies to</span><span>Font Software</span></div>
      <div><span>Derived from</span><span>nSPPL 3</span></div>
      <div><span>Text</span><span>{LICENSE_URL.replace("https://", "")}</span></div>
    </div>
  </div>

  <p class="lede">{html.escape(doc["tagline"])}</p>
  <p class="bib">{html.escape(doc["notices"])}</p>

  <nav>
    <p>Contents</p>
    <ol>{toc}</ol>
  </nav>

  <main>
  {chr(10).join(body)}
  </main>

  <footer>
    <span>Set in {FAMILY} — a geometric display face built from vector glyph sheets.</span>
    <span><a href="{LICENSE_URL}">{LICENSE_URL}</a></span>
    <span>{html.escape(doc["copyright"])}</span>
  </footer>
</div>
</body>
</html>
"""
    OUT_HTML.write_text(doc_html, encoding="utf-8", newline="\n")
    return OUT_HTML


# ------------------------------------------------------------------ 封面（矢量）
def build_cover(doc):
    title = doc["title"][0] if doc["title"] else "License"
    version = doc["title"][1] if len(doc["title"]) > 1 else ""
    m = re.search(r"\(([a-zA-Z]+)\)", title)
    short = m.group(1) if m else "fnSPPL"

    W, H = 1000, 1000
    M = 60
    CW = W - 2 * M
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">'
             % (W, H, W, H),
             '<rect width="%d" height="%d" fill="%s"/>' % (W, H, PAPER)]

    def text(weight, s, x, y, size, fill=INK, tracking=0, anchor="start"):
        svg, w = P.run_svg(weight, s, x, y, size, tracking=tracking, fill=fill, anchor=anchor)
        parts.append(svg)
        return w

    def rule(y, color=INK, w=1.5, x1=M, x2=W - M):
        parts.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="%s" stroke-width="%.1f"/>'
                     % (x1, y, x2, y, color, w))

    def covered(s):
        cmap = P.load("regular")["tt"].getBestCmap()
        return "".join(ch for ch in s if ord(ch) in cmap or ch == " ")

    # 报头：红标记放在 "FONT SOFTWARE LICENSE" 下方，不压版本号
    text("regular", covered("FONT SOFTWARE LICENSE"), M, 84, 10, DIM, 200)
    text("regular", covered(version.upper()), W - M, 84, 10, DIM, 200, anchor="end")
    parts.append('<rect x="%d" y="94" width="120" height="4" fill="%s"/>' % (M, ACC))
    rule(108)

    # 大字标
    mark = covered(short)
    _, w0 = P.run_svg("bold", mark, 0, 0, 100, tracking=-30)
    text("bold", mark, M - 6, 352, 100 * (CW + 10) / w0, INK, -30)

    text("regular", covered("Public License for Font Software"), M, 396, 21, INK, -4)
    text("thin", covered("font.netSince.com Project Public License"), M, 426, 21, DIM, -4)

    rule(462, INK, 1.2)

    facts = [
        ("PUBLISHER", "netSince.com"),
        ("DERIVED FROM", "nSPPL Version 3"),
        ("APPLIES TO", "Font Software"),
        ("TEXT", "licenses.netsince.com/fnSPPL-1.0"),
    ]
    y = 496
    for key, val in facts:
        text("regular", covered(key), M, y, 9, DIM, 180)
        text("regular", covered(val), W - M, y, 12, INK, 60, anchor="end")
        y += 10
        rule(y, LINE, 1.0)
        y += 20

    # 目录：结构性内容，不替许可证做法律摘要
    y += 24
    text("regular", covered("CONTENTS"), M, y, 9, ACC, 200)
    text("regular", covered("%d SECTIONS" % len(doc["sections"])), W - M, y, 9, DIM, 160,
         anchor="end")
    y += 14
    rule(y, INK, 1.2)
    y += 24
    half = (len(doc["sections"]) + 1) // 2
    for i, sec in enumerate(doc["sections"]):
        col, row = i // half, i % half
        x = M + col * (CW / 2 + 10)
        yy = y + row * 22
        text("regular", covered("%02d" % (i + 1)), x, yy, 9, DIM, 80)
        text("regular", covered(sec["name"]), x + 24, yy, 11, INK, 60)

    # 页脚
    fy = H - M
    rule(fy - 26, INK, 1.2)
    text("regular", covered(doc["copyright"].replace("Copyright (c) ", "© ")), M, fy - 6, 10, INK, 40)
    text("regular", covered("Full text: docs/license.html"), W - M, fy - 6, 10, DIM, 40,
         anchor="end")

    parts.append("</svg>")
    OUT_COVER.write_text("\n".join(parts) + "\n", encoding="utf-8", newline="\n")
    return OUT_COVER


def main():
    source = LICENSE.read_text(encoding="utf-8")
    doc = parse(source)
    n = check_roundtrip(doc, source)
    print(build_html(doc))
    print(build_cover(doc))
    print("自检通过：%d 个词与 LICENSE 逐词一致" % n)
    print("章节 %d 个，条款 %d 条"
          % (len(doc["sections"]),
             sum(1 for s in doc["sections"] for k, _, _ in blocks_of(s) if k == "clause")))


if __name__ == "__main__":
    main()
