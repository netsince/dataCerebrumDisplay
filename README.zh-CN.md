# dataCerebrum Display

[English](README.md) | 简体中文

几何风格的 ASCII 显示字体，从一张 SVG 字形表编译成真正的 TrueType 字体
（TTF + WOFF2），覆盖 `U+0020`–`U+007E`。

这不是字符画。`sources/font.svg` 里是 94 个矢量字形，`tools/build_font.py`
把它们编译成可安装、可上网页、可喂给字幕软件的轮廓字体。

```text
字符集      U+0020 .. U+007E     95 个码位
字族        dataCerebrum Display（Regular）
格式        TrueType (.ttf)、WOFF2 (.woff2)
每 em 单位  1000   cap 680   x-height 480
字距        比例字距，光学边距 + 计算得出的 kerning
```

![样张](docs/specimen.png)

## 安装与使用

**桌面**：双击 `fonts/dataCerebrumDisplay-Regular.ttf` 安装，之后在任意软件里选
`dataCerebrum Display`。

**网页**：

```css
@font-face {
  font-family: "dataCerebrum Display";
  src: url("fonts/dataCerebrumDisplay-Regular.woff2") format("woff2");
  font-display: block;
}
.title { font-family: "dataCerebrum Display", monospace; }
```

完整样张页见 `docs/specimen.html`。

## 目录

```text
sources/font.svg                 唯一输入：94 个矢量字形（U+0021..U+007E）
tools/build_font.py              SVG → TTF + WOFF2 + fonts/metrics.json
tools/verify_font.py             结构 / 几何 / 字距校验
tools/specimen.py                生成 docs/specimen.png 与 docs/specimen.html
tools/probe_browser.py           证明浏览器真的应用了 kerning
tools/svgfont.py                 共享几何层：SVG 解析、矩阵、轮廓
fonts/                           构建产物（已提交，见「可重复构建」）
docs/                            样张、对照图、校验报告、参考渲染
build_all.ps1                    Windows 一条命令跑全流程
Makefile                         非浏览器步骤的可移植等价物
```

## 重新生成与校验

```bash
pip install -r requirements.txt

make fonts      # python tools/build_font.py
make verify     # python tools/verify_font.py
make specimen   # python tools/specimen.py
make all        # 三步全跑
```

Windows 上用 `./build_all.ps1`：它会额外用无头 Edge 重画
`docs/reference-sheet.png`、跑浏览器探针，任何一步不过就整体失败。
`./build_all.ps1 -Svg 新文件.svg` 会先替换设计源。

## 转换流程

1. **解析**：路径交给 `fontTools.svgLib.path`（弧线转三次贝塞尔）。字形页里每个
   格子上的 `translate(...) scale(0.9)` 是版面摆放、不是设计，所以矩阵从分组**内部**
   开始累积，拿到的是作者画图时的设计坐标（基线 y=40，大写高 6..40）。
2. **换算**：全项目只有一处 —— `x_font = (x_design − x_min)·S + lsb`、
   `y_font = (基线 − y_design)·S`，`S = UPM/50 = 20`。
3. **绕向**：一个字形里的多条 path 是求并集，而 TrueType 只有非零规则。按嵌套层数
   重新定向（偶数层顺时针外轮廓、奇数层逆时针孔），`#` 会并、`B` 的孔不会被填死。
4. **曲线**：三次 → 二次（`Cu2QuPen`，误差 ≤ 0.6 单位），坐标按 TrueType 惯例取整。
5. **字距**：按两侧边缘的墨迹覆盖率给光学边距（直边 80、圆弧约 68、斜边约 47），
   再按实测最近墨距算 kerning。详见下节。
6. **打包**：`FontBuilder` 写 `head/hhea/hmtx/maxp/cmap/name/OS-2/post/glyf`，
   另外写传统 `kern` 表 **和** `GPOS` 的 `kern` 特性。

## 字距与 kerning

统一边距会让所有字对的墨迹间隙都等于 160 单位，读起来就是「每个字母各占一个盒子」——
斜边（`AV`、`WA`、`LT`）和 `minimum` 这种词最明显。

- **光学边距**：在字形每一侧取一条细带，看里面多少面积是墨。直边满额 80、圆弧约 68、
  斜边约 47；两侧独立（`L` 是 80/49）。
- **kerning**：按好边距之后，**最近墨距**仍大于「左边距+右边距」，多出来的空白来自
  边缘后退。`kern = −0.30 × 多余量`，向下取 5、单对最多 −60，小于 10 的不进表。
  `HH`/`nn`/`oo` 本来就没多余空白，保持 0。
- **两张表**：传统 `kern`（老桌面软件）与 `GPOS` `kern`（现代引擎）。Chromium 忽略
  老表，所以两张都写、并逐对校验一致；`probe_browser.py` 在 Edge 里量同一串文字的
  DOM 宽度，证明它真的生效。

想换别的字距模型，一个参数的事：

```bash
python tools/build_font.py --bearings uniform --kern off   # 均匀边距
python tools/build_font.py --bearings optical --kern off   # 只做光学边距
python tools/build_font.py --spacing mono --mono-cell 680  # 等宽
```

三种状态并排见 `docs/spacing-variants.png`。

## 校验

`tools/verify_font.py` 任何一项不过就非零退出，所以 `build_all.ps1` 不可能产出
未经校验的字体。

| 检查 | 在证明什么 | 门限 |
| --- | --- | --- |
| **S** 光栅器自检 | 校验脚本自己的光栅化是对的：已知面积的图形、两种填充规则 | 面积误差 ≤1% |
| **A** 结构 | 表齐全、`cmap` 精确覆盖 `U+0020..U+007E`、每个字形有轮廓、`hmtx.lsb == glyf.xMin` | 全等 |
| **B** 映射 | 从编译产物读回的包围盒 == 设计包围盒 × scale + 该字形 `lsb` | ±2 单位 |
| **C1** 轮廓 | 与源 SVG 的轮廓线（换算回字体单位）的离散 Hausdorff 距离 | ≤2 单位（em 的 0.2%） |
| **C1b** 覆盖 | 同像素网格上的覆盖率与墨量，抓「孔被填死」「绕向反了」 | IoU ≥0.95、墨量差 ≤2% |
| **C2** 独立渲染器 | 与 Edge 渲染原 SVG 的重叠率，容忍亚像素相位 | ≥0.85 |
| **D** 回归 | FreeType 渲染整串 ASCII、空格无墨、WOFF2 与 TTF 一致 | 全等 |
| **E** 字距 | `kern` 与 `GPOS` 逐对一致；收紧后余隙 ≥40；HarfBuzz 实测宽度 = `advance + kern` 预测 | 如上 |

最新结果见 `docs/verify-report.txt`，逐字形对照见 `docs/compare.png`
（左：浏览器渲染；中：本字体轮廓；右：差异）。

**S 存在的理由**：校验脚本自己的光栅化坏了，B/C 会给出「全过」的假象。开发中它先红过
（绕数索引差一位导致内外翻转），后来 C1 又抓到真 bug：TrueType 多点 `qCurveTo` 的
隐式在线中点被漏掉，轮廓偏差 5 单位。

## 可重复构建

`tools/build_font.py` 固定了 `SOURCE_DATE_EPOCH`（2026-01-01T00:00:00Z），同一份源码
每次构建逐字节一致。CI 会重新构建并跑 `git diff --exit-code fonts/`，证明仓库里提交的
字体确实来自提交的源码。想换时间戳就用环境变量覆盖。

## 兼容性

同一份产物在四条互相独立的装载路径上都验过：

- **FreeType**（Pillow）：整串 ASCII 正常成像，无空白字形。
- **HarfBuzz**（Pillow 的 Raqm 后端，也是 Chrome/Firefox/Android 的排版引擎）：
  排出的宽度与 `advance + kern` 预测完全一致。
- **DirectWrite / Skia**（Edge 加载 WOFF2 的 `docs/specimen.html`）：字符集、段落、
  字号梯度都来自本字体，没有回退系统字。
- **GDI+**（`System.Drawing.PrivateFontCollection`）：家族名注册为
  `dataCerebrum Display`，`MeasureString` / `DrawString` 正常。

## 已知取舍

- **只有 ASCII**：`U+0020`–`U+007E`，没有 `·` `—` `“”`；范围外会落到系统回退字体。
- **kerning 逐对写**（约 1800 对，`GPOS` PairPos format 1），没有做类压缩，
  二进制比无 kern 版本大；不做 RTL、竖排、上下文定位。
- **光学边距是量出来的**，不是眼睛调的：一致、可复现，但替代不了专业字体设计师的
  逐字判断——`docs/spacing-variants.png` 就是留给人工复核的。
- **没有 hinting**：只靠抗锯齿，11px 以下会发虚。
- **只有 Regular**：源字形表只有一套轮廓。

## 许可

采用 **font.netSince.com Project Public License (fnSPPL) Version 1**。
版权所有 (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com。

- 全文：[`LICENSE`](LICENSE) 与 <https://font.netsince.com/license/fnSPPL-1.0>
- 归属声明：[`NOTICE`](NOTICE)
- `dataCerebrum Display` 是 **Reserved Font Name**（§3.7(d)）：修改版必须换一个明确
  不同的名字。
- 实际使用时值得先知道的几条：
  - 源码形式按 fnSPPL 分发，且必须保持可构建（§3.2）。
  - 字体二进制要让终端用户在不联网的情况下就能读到许可全文与版权声明（§3.3.2）。
    字体因此在 `name` ID 13 写版权声明与全文位置、ID 14 写 URL，并且每次发布都随包附
    `LICENSE`——2.3 万字符的全文塞不进 name 表的 16 位字符串偏移（编码后约 70 KB 就越界），
    「同包内 plainly named 文件」正是 §3.3.2(c) 允许的满足方式。
  - 把字体当网页字体对外提供属于 Distribution（§3.9），同样的告知义务落在站点上。
  - 改动任何文件都会让你的作品成为 Modified Version，其源码形式一旦公开发布，
    整个作品即按 fnSPPL 授权（§3.6）。

这是项目自有许可，不属于 OSI / FSF 认可的许可证，GitHub 不会给它标准许可证徽标。
这是政策选择，不是疏漏。

## 致谢

- 字形设计：`dataCerebrum`（`sources/font.svg`）
- 构建流水线与校验：netSince.com
