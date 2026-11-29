<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg">
  <img alt="dataCerebrum Display —— 几何显示字体，Thin / Regular / Bold 三档" src="docs/readme/hero.svg" width="100%">
</picture>

# dataCerebrum Display

一套面向**代码标牌、终端横幅、标题与界面文案**的几何显示字体。从一个母版派生三档字重，
覆盖九个 Unicode 区块共 877 个码位，提供 TrueType 与 WOFF2。

[![build](https://img.shields.io/github/actions/workflow/status/netsince/dataCerebrumDisplay/ci.yml?branch=main&label=build)](.github/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/netsince/dataCerebrumDisplay?label=release)](https://github.com/netsince/dataCerebrumDisplay/releases)
[![license](https://img.shields.io/badge/license-fnSPPL%201.0-E8382A)](LICENSE)

| | |
| --- | --- |
| **字族** | `dataCerebrum Display` —— 另有 `dataCerebrum Display Debug` |
| **字重** | Thin 300 · Regular 400 · Bold 700 |
| **覆盖** | 877 个码位，`U+0020–U+25FF`，九个区块 |
| **格式** | TrueType（`.ttf`）、WOFF2（`.woff2`） |
| **字距** | 光学边距 + 类压缩的 GPOS kerning |
| **许可** | fnSPPL 1.0 —— 可商用、可修改、可再分发；保留声明，字体名保留 |

仓库里所有图片都由**已发布二进制的轮廓**排出来，所以文档不可能展示字体里没有的字形。

## 安装

**桌面** —— 从 [Releases](https://github.com/netsince/dataCerebrumDisplay/releases) 下载 zip，
安装 `dataCerebrumDisplay-Regular.ttf`（需要就再加 `-Thin` / `-Bold`），在软件里选字族
`dataCerebrum Display`。

**网页** —— 复制 `fonts/*.woff2`，把发布包里的 `css/font-face.css` 粘进去：

```css
@font-face {
  font-family: "dataCerebrum Display";
  src: url("dataCerebrumDisplay-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: block;      /* 显示字体不该在闪动中替换 */
}
h1 { font-family: "dataCerebrum Display", ui-monospace, monospace; }
```

**编辑器与终端** —— 按名字选字族即可，没有别的配置。

| 位置 | 设置 |
| --- | --- |
| VS Code | `"editor.fontFamily": "dataCerebrum Display"` |
| JetBrains IDE | Settings → Editor → Font → `dataCerebrum Display` |
| Windows Terminal | `"font": { "face": "dataCerebrum Display" }` |
| iTerm2 | Profiles → Text → Font → `dataCerebrum Display` |
| 仅 CSS | `font-family: "dataCerebrum Display", monospace` |

这是一套**比例字体**，不是等宽字体。但制表符、箭头、几何图形锁在 640 单位的格子上，
所以终端图画和表格仍然对得齐；拉丁文按光学字距排。

<!-- status:begin -->

## 字符集与支持情况

覆盖率按**已分配码位**计算——未分配的槽位不是工作缺口，它们在 Unicode 里本来就是空的。下表由 `fonts/metrics.json` 现场生成，跑 `python tools/coverage.py` 可复现。

| 区块 | 范围 | 已分配 | 已覆盖 | 状态 |
| --- | --- | --- | --- | --- |
| Basic Latin | `U+0020–U+007E` | 95 | 95 | 已交付 |
| Latin-1 Supplement | `U+00A0–U+00FF` | 96 | 96 | 已交付 |
| Latin Extended-A | `U+0100–U+017F` | 128 | 128 | 已交付 |
| General Punctuation | `U+2000–U+206F` · 1 未分配 | 111 | 109 | 已交付 · 2 已分配但未编码 |
| Currency Symbols | `U+20A0–U+20CF` · 15 未分配 | 33 | 33 | 已交付 |
| Letterlike Symbols | `U+2100–U+214F` | 80 | 80 | 已交付 |
| Arrows | `U+2190–U+21FF` | 112 | 112 | 已交付 |
| Box Drawing | `U+2500–U+257F` | 128 | 128 | 已交付 |
| Block Elements | `U+2580–U+259F` | 32 | 0 | 计划中 |
| Geometric Shapes | `U+25A0–U+25FF` | 96 | 96 | 已交付 |
| Greek and Coptic | `U+0370–U+03FF` · 9 未分配 | 135 | 0 | 明确不做 |
| Cyrillic | `U+0400–U+04FF` | 256 | 0 | 明确不做 |
| **合计（已交付区块）** | — | 879 | 877 | |

上表之外：**38** 个不可见码位（空格与格式控制符）已编码但没有轮廓，**1** 个码位是别名（不换行空格 → 空格），**7** 个码位明确不编码——U+2028/U+2029 是行/段分隔符，U+2065、U+20C1–U+20C4 未分配。

## 字体文件的用途

下面每个文件都由同一批数据表构建；体积与数量直接从二进制读取。

| 文件 | 字族 / 字重 | 码位 | 字形 | 体积 | 用途 |
| --- | --- | --- | --- | --- | --- |
| `dataCerebrumDisplay-Bold.ttf` | dataCerebrum Display Bold (700) | 877 | 852 | 87.4 KB | Bold（700），由母版按 +0.7 设计单位均匀向外偏移派生 |
| `dataCerebrumDisplay-Bold.woff2` | — | — | — | 25.0 KB | 同一款字体的 Web 版本（WOFF2），与每个字重并列发布 |
| `dataCerebrumDisplay-Regular.ttf` | dataCerebrum Display Regular (400) | 877 | 852 | 90.0 KB | 母版。其余字重都由它派生，本文件里所有字距数字都出自它的 metrics |
| `dataCerebrumDisplay-Regular.woff2` | — | — | — | 24.5 KB | 同一款字体的 Web 版本（WOFF2），与每个字重并列发布 |
| `dataCerebrumDisplay-Thin.ttf` | dataCerebrum Display Thin (300) | 877 | 852 | 85.4 KB | Thin（300），由母版按 −0.5 设计单位均匀向内偏移派生 |
| `dataCerebrumDisplay-Thin.woff2` | — | — | — | 25.0 KB | 同一款字体的 Web 版本（WOFF2），与每个字重并列发布 |
| `dataCerebrumDisplayDebug-Regular.ttf` | dataCerebrum Display Debug Regular (400) | 38 | 38 | 6.0 KB | Debug 对照字体。只含那 38 个不可见码位，把它们画成卡尺与方框；把一段文字切成这款字体就能看清里面有哪些不可见字符。不要用它排版正文 |
| `dataCerebrumDisplayDebug-Regular.woff2` | — | — | — | 2.2 KB | 同一款字体的 Web 版本（WOFF2），与每个字重并列发布 |

`fonts/metrics*.json` 不是字体：它们是构建清单（逐字形度量、kerning 类表、源文件哈希），校验器与海报都从这里取数。

## 后续规划

已完成、下一步、以及明确不做的范围。逐码位清单在 [TODO.md](TODO.md)。

| 项目 | 状态 | 说明 |
| --- | --- | --- |
| 拉丁、标点、货币、letterlike、终端区块 | 已完成 | 877 个码位、9 个区块，三档字重加一款 debug 字体 |
| Block Elements `U+2580–259F` | 下一步 | 32 个码位——`█ ▓ ▒ ░` 与八分块，终端区块的最后一块；需要和制表符一样的格子锁定 |
| 类压缩 kerning | 已完成 | 7501 个字对压缩进 GPOS 类表 |
| 可变字体（`wght` 轴） | 下一步 | 需要两个控制点兼容的母版；偏移派生的轮廓不满足，所以三档以静态文件发布 |
| 希腊文 / 西里尔 | 明确不做 | 那是改设计任务书，不是补覆盖率 |
| CJK / 谚文 / Emoji | 明确不做 | 数万个字形 |

<!-- status:end -->

## 展示

| | |
| --- | --- |
| [样张](docs/specimen.svg) | 877 个字形按区块铺排，另含字重、尺寸与度量 |
| [字重对照](docs/weights.svg) | Thin / Regular / Bold 并排 |
| [瑞士风海报](docs/poster-swiss.svg) | 白纸、12 栏网格、单点红 |
| [终端版海报](docs/poster-terminal.svg) | 边框由字体自己的制表符拼成 |
| [规格海报](docs/poster.svg) | 深色 A 系列，含度量工程图 |
| [刻字铝板](docs/poster-plate.jpg) | 字形“铣”进拉丝铝板；离屏渲染，不依赖 3D 软件 |
| [许可文档](docs/license.html) | fnSPPL 1.0，用它所覆盖的字体排版 |

<details>
<summary><b>转换流程</b></summary>

输入是 SVG 字形表，输出是 TrueType。二进制里没有手调的数字：`fonts/metrics.json` 里每一项
都是从字形表产生的轮廓上量出来的。

1. **解析** —— 收集 `<g id="uXXXX">` 及其变换栈；解析 `<use>`/`<defs>`（带变音符号的字母由
   组件拼装）、保留 `<path fill-rule="evenodd">`、把描边路径按稿上给的线宽/线角/线帽/虚线
   换算成轮廓。
2. **解算** —— 每个字形内的多条路径求并集，避免重叠处留下内部边。
3. **换算** —— 一处仿射把设计坐标映射到字体单位：
   `x = (x − x_min)·S + lsb`、`y = (基线 − y)·S`，`S = UPM / 50 = 20`。
4. **绕向** —— TrueType 只有非零规则，所以按嵌套层数规整绕向：偶数层顺时针、奇数层逆时针。
5. **曲线** —— 三次曲线用 `Cu2QuPen` 转二次，误差上限 0.6 单位。
6. **字距** —— 两侧各取一条细带量墨迹覆盖率（直边 80、圆边 ≈68、斜边 ≈47），再量实际最近
   墨距，把多余的空白收回 30%，按 5 取整、单对最多 −60。
7. **组装** —— `FontBuilder` 写出各表，外加 GPOS 的 `kern` 特性。

</details>

<details>
<summary><b>字重：一个母版，两个派生</b></summary>

`Regular` 是唯一母版，`Thin`（−0.5 设计单位）与 `Bold`（+0.7）由轮廓沿法线均匀偏移得到——
这套字是单线条的，均匀偏移能保持设计语言。

每个字形的偏移量不是手调的，而是由几何卡出来的：孔的内切半径 ≥1.6 单位、岛与孔壁间隙
≥1.6 单位、变细时墨迹平均厚度 ≥1.6 单位。构建拒绝发布误差超过给定上限的产物。

终端区块完全不参与偏移：它们本身用细线/重线编码字重，且三档必须落在同一个格子上。

因为偏移来自布尔运算，三档是独立的静态文件而不是可变字体——插值要求控制点兼容，偏移做
不到这点。

</details>

<details>
<summary><b>不可见码位与 debug 伴随字体</b></summary>

空格与格式控制符没有轮廓，但有宽度，所以被编码成"带声明宽度的空字形"：13 个固定宽度空格、
25 个零宽控制符（共用一个空字形），以及作为空格别名的 `U+00A0`。这些宽度的唯一来源是
`tools/build_font.py` 里的一张表，校验按同表复算并与二进制比对。

`dataCerebrum Display Debug` 把这 38 个码位**画出来**——跨度正好等于 advance 的卡尺、
带标签的方框。把一段文字切成它，就能看清里面到底有哪些不可见字符。一个码位不可能既是空白
又是图形，这正是它必须是第二款字体的原因。

七个码位**明确不编码**：`U+2028`/`U+2029` 是行/段分隔符，`U+2065`、`U+20C1–U+20C4` 未分配。
编码它们等于抢占未来的标准。

</details>

<details>
<summary><b>终端区块</b></summary>

箭头、制表符、几何图形都画在同一套 **32 × 40 设计单位的格子**上（细线 2.4 单位、重线 4.8；
横线在中线 y=24、竖线在 x=16）。这些码位**锁定格子**：所有字重的 advance 都是
`32 × design_scale` = 640 单位，轮廓保持格内绝对坐标——光学边距会把墨迹往中间推，相邻格子
就接不上了。

闸门 H 检查的是对格而不是像素：advance 处处等于格子宽；伸到边上的墨迹必须落在该边中线上且
每段笔画粗细在范围内（这才是角与 T 型能拼接的原因）；三条对角线至少覆盖格子的 85%。

</details>

<details>
<summary><b>校验与可重复构建</b></summary>

每档字重跑十道闸门：光栅器自检、结构、度量映射、与源轮廓的偏差、与**浏览器渲染设计稿**的
覆盖率 IoU、整串回归、字距是否真的被应用（用 HarfBuzz 实测）、不可见码位宽度、规范等价
字形一致、终端对格。期望覆盖范围来自源数据表，所以新字形一存在就被校验。

构建逐字节可重复：固定 `SOURCE_DATE_EPOCH`，CI 重建后跑 `git diff --exit-code fonts/`，
手改过的二进制或漂移的生成器都会让构建失败。

```bash
make fonts verify        # 构建三档 + debug，然后校验
./build_all.ps1          # 完整管线：参考渲染、浏览器探针、文档
```

</details>

## 参与

先读 [CONTRIBUTING.md](CONTRIBUTING.md) —— 怎么加字形、怎么重新导入设计稿，以及许可证对派生
字体有哪些要求。Issue 与 PR 都有模板；报字形问题时给出码位和"你看到时的字号截图"最省事。

## 许可

以 **font.netSince.com Project Public License 1.0** 发布——它是 nSPPL 面向 Font Software 的
官方派生许可。简言之：可商用、可研究、可修改、可再分发；每一份副本都要保留许可与版权声明；
**dataCerebrum Display** 这个名称保留给版权持有人。

许可证也用它所覆盖的字体呈现了一遍：[`docs/license.html`](docs/license.html) 用
dataCerebrum Display 排全文，带自动生成的目录与打印样式。它由 `LICENSE` 生成，并逐词比对，
所以呈现的文本不会和具有法律效力的文件脱节。

## 致谢

- 字形设计：`dataCerebrum`
- 版权 © 2026 AIXIAOJI, ROKO, Yang borui, netSince.com
- 构建依赖 [fontTools](https://github.com/fonttools/fonttools)、
  [skia-pathops](https://github.com/fonttools/skia-pathops)、
  [HarfBuzz](https://github.com/harfbuzz/harfbuzz)；`docs/` 里每个数字都从二进制生成
