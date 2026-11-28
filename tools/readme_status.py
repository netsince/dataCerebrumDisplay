"""把「字符集支持情况 / 后续规划 / 每个字体文件的用途」写进 README。

这三节不手写：数字全部现场从 fonts/metrics*.json 与二进制读出来，构建时重写。
README 里用 <!-- status:begin --> / <!-- status:end --> 标记生成区。
"""
from __future__ import annotations

import json
import unicodedata as ud
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
BEGIN, END = "<!-- status:begin -->", "<!-- status:end -->"

# 区块顺序：与 README 的叙述一致（先拉丁，再标点/符号，最后终端）
BLOCKS = [
    ("Basic Latin", 0x0020, 0x007E, "delivered"),
    ("Latin-1 Supplement", 0x00A0, 0x00FF, "delivered"),
    ("Latin Extended-A", 0x0100, 0x017F, "delivered"),
    ("General Punctuation", 0x2000, 0x206F, "delivered"),
    ("Currency Symbols", 0x20A0, 0x20CF, "delivered"),
    ("Letterlike Symbols", 0x2100, 0x214F, "delivered"),
    ("Arrows", 0x2190, 0x21FF, "delivered"),
    ("Box Drawing", 0x2500, 0x257F, "delivered"),
    ("Block Elements", 0x2580, 0x259F, "planned"),
    ("Geometric Shapes", 0x25A0, 0x25FF, "delivered"),
    ("Greek and Coptic", 0x0370, 0x03FF, "out"),
    ("Cyrillic", 0x0400, 0x04FF, "out"),
]

FILE_PURPOSE = {
    "dataCerebrumDisplay-Regular.ttf": (
        "the master. All other weights are derived from this file, and every spacing "
        "figure in this README comes from its metrics",
        "母版。其余字重都由它派生，本文件里所有字距数字都出自它的 metrics"),
    "dataCerebrumDisplay-Thin.ttf": (
        "Thin (300), derived from the master by a −0.5 design-unit outline offset",
        "Thin（300），由母版按 −0.5 设计单位均匀向内偏移派生"),
    "dataCerebrumDisplay-Bold.ttf": (
        "Bold (700), derived by a +0.7 design-unit outline offset",
        "Bold（700），由母版按 +0.7 设计单位均匀向外偏移派生"),
    "dataCerebrumDisplayDebug-Regular.ttf": (
        "Debug companion. Contains only the 38 invisible codepoints, drawn as calipers "
        "and boxes so you can see them; switch a run of text to this family to inspect "
        "a document's invisible characters. Not for setting text",
        "Debug 对照字体。只含那 38 个不可见码位，把它们画成卡尺与方框；把一段文字切成"
        "这款字体就能看清里面有哪些不可见字符。不要用它排版正文"),
}


def metrics_files():
    """所有 metrics*.json → [(path, data)]，普通字重在前。"""
    files = sorted(FONTS.glob("metrics*.json"),
                   key=lambda p: (0 if p.name == "metrics.json" else 1, p.name))
    return [(p, json.loads(p.read_text(encoding="utf-8"))) for p in files]


def codepoints_of(m):
    cps = {0x20} | {int(k, 16) for k in m["glyphs"]}
    cps |= {int(k, 16) for k in m.get("aliases", {})}
    cps |= {int(k, 16) for k in m.get("invisible", {})}
    return cps


def assigned(lo, hi):
    return [cp for cp in range(lo, hi + 1) if ud.category(chr(cp)) != "Cn"]


def font_info(path):
    f = TTFont(str(path), lazy=True)
    try:
        info = {
            "family": f["name"].getDebugName(1) or "",
            "style": f["name"].getDebugName(2) or "",
            "weight": f["OS/2"].usWeightClass,
            "codepoints": len(f.getBestCmap()),
            "glyphs": len(f.getGlyphOrder()) - 1,
            "size": path.stat().st_size,
        }
    finally:
        f.close()
    return info


def build(lang, cps_main, main):
    """生成一段 markdown（lang = "en" / "zh"）。"""
    L = {
        "en": dict(
            sets="## Character sets",
            sets_intro=(
                "Coverage is measured against **assigned** codepoints — unassigned slots "
                "are not a gap in the work, they are empty in Unicode. Figures below are "
                "generated from `fonts/metrics.json`; run `python tools/coverage.py` to "
                "reproduce them."),
            h=("Block", "Range", "Assigned", "Covered", "Status"),
            unassigned_cell="%d unassigned",
            not_encoded="%d assigned but not encoded",
            total="Total (delivered blocks)",
            ok="delivered", plan="planned", out="out of scope",
            unassigned="unassigned slots", tail=(
                "Beyond the block table: **{inv}** invisible codepoints (spaces and format "
                "controls) are encoded without outlines, **{alias}** codepoint is an alias "
                "(no-break space → space), and **{unenc}** codepoints are deliberately not "
                "encoded — U+2028/U+2029 are line/paragraph separators and U+2065, "
                "U+20C1–U+20C4 are unassigned."),
            files="## Font files",
            files_intro=(
                "Every file below is built from the same sheets; sizes and counts are read "
                "from the binaries themselves."),
            fh=("File", "Family / style", "Codepoints", "Glyphs", "Size", "What it is for"),
            woff="the same font for the web (WOFF2); ships next to every weight",
            metrics_note=(
                "`fonts/metrics*.json` are not fonts: they are the build manifests "
                "(per-glyph metrics, kerning classes, source hashes) that verification and "
                "the posters read from."),
            road="## Roadmap",
            road_intro=(
                "What is done, what is next and what is deliberately out of scope. The "
                "codepoint-by-codepoint checklist lives in [TODO.md](TODO.md)."),
            rh=("Item", "Status", "Notes"),
            r_done="done", r_next="next", r_out="out of scope",
        ),
        "zh": dict(
            sets="## 字符集与支持情况",
            sets_intro=(
                "覆盖率按**已分配码位**计算——未分配的槽位不是工作缺口，它们在 Unicode 里"
                "本来就是空的。下表由 `fonts/metrics.json` 现场生成，"
                "跑 `python tools/coverage.py` 可复现。"),
            h=("区块", "范围", "已分配", "已覆盖", "状态"),
            unassigned_cell="%d 未分配",
            not_encoded="%d 已分配但未编码",
            total="合计（已交付区块）",
            ok="已交付", plan="计划中", out="明确不做",
            unassigned="未分配槽位", tail=(
                "上表之外：**{inv}** 个不可见码位（空格与格式控制符）已编码但没有轮廓，"
                "**{alias}** 个码位是别名（不换行空格 → 空格），**{unenc}** 个码位明确不编码"
                "——U+2028/U+2029 是行/段分隔符，U+2065、U+20C1–U+20C4 未分配。"),
            files="## 字体文件的用途",
            files_intro="下面每个文件都由同一批数据表构建；体积与数量直接从二进制读取。",
            fh=("文件", "字族 / 字重", "码位", "字形", "体积", "用途"),
            woff="同一款字体的 Web 版本（WOFF2），与每个字重并列发布",
            metrics_note=(
                "`fonts/metrics*.json` 不是字体：它们是构建清单（逐字形度量、kerning 类表、"
                "源文件哈希），校验器与海报都从这里取数。"),
            road="## 后续规划",
            road_intro=(
                "已完成、下一步、以及明确不做的范围。逐码位清单在 [TODO.md](TODO.md)。"),
            rh=("项目", "状态", "说明"),
            r_done="已完成", r_next="下一步", r_out="明确不做",
        ),
    }[lang]

    out = [BEGIN, "", L["sets"], "", L["sets_intro"], ""]
    out.append("| " + " | ".join(L["h"]) + " |")
    out.append("|" + "|".join([" --- "] * len(L["h"])) + "|")
    total_assigned = total_covered = 0
    for name, lo, hi, state in BLOCKS:
        a = assigned(lo, hi)
        if not a:
            continue
        got = [cp for cp in a if cp in cps_main]
        if state == "delivered":
            # 合计只算已交付区块：把"计划中/不做"的码位混进来会让覆盖数字失真
            total_assigned += len(a)
            total_covered += len(got)
        total_cps = hi - lo + 1
        if state == "delivered":
            status = L["ok"]
        elif state == "planned":
            status = L["plan"]
        else:
            status = L["out"]
        range_cell = "`U+%04X–U+%04X`" % (lo, hi)
        if total_cps != len(a):
            # 区块范围里有未分配槽位：标在范围列，别混进"状态"
            range_cell += " · " + L["unassigned_cell"] % (total_cps - len(a))
        if state == "delivered" and len(got) < len(a):
            status += " · " + L["not_encoded"] % (len(a) - len(got))
        out.append("| %s | %s | %d | %d | %s |"
                   % (name, range_cell, len(a), len(got), status))
    out.append("| **%s** | — | %d | %d | |" % (L["total"], total_assigned, total_covered))
    out.append("")
    out.append(L["tail"].format(
        inv=len(main.get("invisible", {})),
        alias=len(main.get("aliases", {})),
        unenc=len(main.get("unencoded", {}))))
    out.append("")

    # ---- 字体文件
    out.append(L["files"])
    out.append("")
    out.append(L["files_intro"])
    out.append("")
    out.append("| " + " | ".join(L["fh"]) + " |")
    out.append("|" + "|".join([" --- "] * len(L["fh"])) + "|")
    for path in sorted(FONTS.glob("*.ttf")):
        info = font_info(path)
        purpose = FILE_PURPOSE.get(path.name, ("", ""))[0 if lang == "en" else 1]
        out.append("| `%s` | %s %s (%d) | %d | %d | %.1f KB | %s |"
                   % (path.name, info["family"], info["style"], info["weight"],
                      info["codepoints"], info["glyphs"], info["size"] / 1024, purpose))
        woff = path.with_suffix(".woff2")
        if woff.exists():
            out.append("| `%s` | — | — | — | %.1f KB | %s |"
                       % (woff.name, woff.stat().st_size / 1024, L["woff"]))
    out.append("")
    out.append(L["metrics_note"])
    out.append("")

    # ---- 后续规划
    out.append(L["road"])
    out.append("")
    out.append(L["road_intro"])
    out.append("")
    out.append("| " + " | ".join(L["rh"]) + " |")
    out.append("|" + "|".join([" --- "] * len(L["rh"])) + "|")
    be = assigned(0x2580, 0x259F)
    if lang == "en":
        rows = [
            ("Latin, punctuation, currency, letterlike, terminal blocks",
             L["r_done"], "%d codepoints in %d blocks, three weights plus the debug family"
             % (len(cps_main), sum(1 for b in BLOCKS if b[3] == "delivered"))),
            ("Block Elements `U+2580–259F`", L["r_next"],
             "%d codepoints — `█ ▓ ▒ ░` and the eighth-block bars; the last terminal block. "
             "Needs the same cell lock as Box Drawing" % len(be)),
            ("Class-based kerning", L["r_done"],
             "%d pairs compressed into the GPOS class table" % main["kerning"]["pair_count"]),
            ("Variable font (`wght`)", L["r_next"],
             "needs two point-compatible masters; derived outlines are not, so the three "
             "weights ship as static files"),
            ("Greek / Cyrillic", L["r_out"], "changes the design brief, not the coverage"),
            ("CJK / Hangul / Emoji", L["r_out"], "tens of thousands of glyphs"),
        ]
    else:
        rows = [
            ("拉丁、标点、货币、letterlike、终端区块", L["r_done"],
             "%d 个码位、%d 个区块，三档字重加一款 debug 字体"
             % (len(cps_main), sum(1 for b in BLOCKS if b[3] == "delivered"))),
            ("Block Elements `U+2580–259F`", L["r_next"],
             "%d 个码位——`█ ▓ ▒ ░` 与八分块，终端区块的最后一块；需要和制表符一样的格子锁定"
             % len(be)),
            ("类压缩 kerning", L["r_done"],
             "%d 个字对压缩进 GPOS 类表" % main["kerning"]["pair_count"]),
            ("可变字体（`wght` 轴）", L["r_next"],
             "需要两个控制点兼容的母版；偏移派生的轮廓不满足，所以三档以静态文件发布"),
            ("希腊文 / 西里尔", L["r_out"], "那是改设计任务书，不是补覆盖率"),
            ("CJK / 谚文 / Emoji", L["r_out"], "数万个字形"),
        ]
    for row in rows:
        out.append("| %s | %s | %s |" % row)
    out += ["", END]
    return "\n".join(out)


def write_readme(path, block):
    t = path.read_text(encoding="utf-8")
    if BEGIN not in t or END not in t:
        raise SystemExit("%s 缺少 %s / %s 标记" % (path.name, BEGIN, END))
    head, rest = t.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    path.write_text(head + block + tail, encoding="utf-8", newline="\n")


def main():
    ms = metrics_files()
    main_m = next(m for p, m in ms if p.name == "metrics.json")
    cps_main = codepoints_of(main_m)
    write_readme(ROOT / "README.md", build("en", cps_main, main_m))
    write_readme(ROOT / "README.zh-CN.md", build("zh", cps_main, main_m))
    print("README 两处状态区已刷新（%d 个码位）" % len(cps_main))


if __name__ == "__main__":
    main()
