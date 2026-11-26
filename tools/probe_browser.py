"""probe_browser.py — 确认浏览器真的把 kerning 用上了。

只认 GPOS 的引擎（Chrome/Edge/Firefox/Safari）会忽略传统 kern 表，所以「字体里有 kern」
不等于「网页上生效」。这里生成一份 --kern off 的对照字体，用 Edge 量同一串文字在两种字体下的
DOM 宽度：有 kern 的那版必须明显更窄。

    python probe_browser.py          # 退出码 0 = 生效；1 = 没生效或量不出来
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TMP = HERE / "_probe"
TMP.mkdir(exist_ok=True)

subprocess.run([sys.executable, str(HERE / "build_font.py"), "--out", str(TMP / "plain"), "--kern", "off"],
               check=True, stdout=subprocess.DEVNULL)

TEMPLATE = """<!DOCTYPE html><meta charset=utf-8>
<style>
@font-face { font-family: K; src: url("@@KERN@@") format("woff2"); }
@font-face { font-family: P; src: url("@@PLAIN@@") format("woff2"); }
body { margin: 0; }
span { font-size: 100px; font-kerning: normal; white-space: pre; }
</style>
<body><div id=out>pending</div>
<script>
(async () => {
  const text = "AVATAR WAVE To Yo AVA LT";
  await document.fonts.load("100px K");
  await document.fonts.load("100px P");
  await document.fonts.ready;
  function width(fam) {
    const s = document.createElement("span");
    s.style.fontFamily = fam;
    s.textContent = text;
    document.body.appendChild(s);
    const w = s.getBoundingClientRect().width;
    s.remove();
    return w;
  }
  const wk = width("K"), wp = width("P");
  document.getElementById("out").textContent =
    "RESULT kern=" + wk.toFixed(2) + " plain=" + wp.toFixed(2);
})();
</script>
"""

html = (TEMPLATE
        .replace("@@KERN@@", (ROOT / "fonts" / "dataCerebrumDisplay-Regular.woff2").as_uri())
        .replace("@@PLAIN@@", (TMP / "plain" / "dataCerebrumDisplay-Regular.woff2").as_uri()))
page = TMP / "probe.html"
page.write_text(html, encoding="utf-8")

EDGE = [
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def main():
    edge = next((p for p in EDGE if Path(p).exists()), None)
    if not edge:
        print("没找到 Edge，跳过浏览器探针")
        return 0
    out = subprocess.run([edge, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                          "--virtual-time-budget=6000", "--dump-dom", page.as_uri()],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"RESULT kern=([\d.]+) plain=([\d.]+)", out.stdout)
    if not m:
        print("量不出结果（DOM 里没有 RESULT），检查字体是否加载成功")
        return 1
    wk, wp = float(m.group(1)), float(m.group(2))
    print(f"浏览器实测：kern 版 {wk:.2f} px / 无 kern 版 {wp:.2f} px，收紧 {wp - wk:+.2f} px")
    if wp - wk > 1:
        print("结论：kerning 生效（走 GPOS）")
        return 0
    print("结论：浏览器没有应用 kerning —— GPOS 有问题")
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
