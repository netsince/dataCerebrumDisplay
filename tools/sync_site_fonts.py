#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_site_fonts.py — 把发布用的 WOFF2 复制到 docs/fonts/，让 GitHub Pages 自包含。

为什么复制而不是引用 `../fonts/`：Pages 从 `/docs` 发布，站点根就是 docs/，
`../fonts/` 在服务器上不存在。复制的代价是 100 KB 重复；用脚本复制 + CI 比对，
重复就不会漂移（漂移了 `git diff --exit-code docs/fonts/` 会失败）。
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "fonts"
DST = ROOT / "docs" / "fonts"

NAMES = [
    "dataCerebrumDisplay-Thin.woff2",
    "dataCerebrumDisplay-Regular.woff2",
    "dataCerebrumDisplay-Bold.woff2",
    "dataCerebrumDisplayDebug-Regular.woff2",
]


def main():
    DST.mkdir(parents=True, exist_ok=True)
    changed = []
    for name in NAMES:
        src, dst = SRC / name, DST / name
        if not src.exists():
            raise SystemExit("缺少 %s，先构建字体" % src)
        data = src.read_bytes()
        if not dst.exists() or dst.read_bytes() != data:
            dst.write_bytes(data)
            changed.append(name)
    extra = [p.name for p in DST.glob("*.woff2") if p.name not in NAMES]
    for name in extra:
        (DST / name).unlink()
    print("docs/fonts/ 同步完成：%d 个文件%s" %
          (len(NAMES), ("，更新 " + ", ".join(changed)) if changed else "，无变化"))


if __name__ == "__main__":
    main()
