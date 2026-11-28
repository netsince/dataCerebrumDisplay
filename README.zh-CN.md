# dataCerebrum Display

[English](README.md) | 简体中文

几何风格的 ASCII 显示字体，从一张 SVG 字形表编译成真正的 TrueType 字体
（TTF + WOFF2），覆盖 `U+0020`–`U+007E`。

这不是字符画。`sources/glyphs/` 下的数据表里是矢量字形，`tools/build_font.py`
把它们编译成可安装、可上网页、可喂给字幕软件的轮廓字体。

```text
字符集      U+0020 .. U+214F     541 个码位
字族        dataCerebrum Display（另有 " Display Debug"）
字重        Thin / Regular / Bold
格式        TrueType (.ttf)、WOFF2 (.woff2)
每 em 单位  1000   cap 680   x-height 480
字距        比例字距，光学边距 + 计算得出的 kerning
```

![样张](docs/specimen.png)

目前覆盖 Basic Latin、Latin-1 Supplement、Latin Extended-A、General Punctuation、
Currency Symbols 与 Letterlike Symbols——541 个码位，包含欧洲语言排版需要的整套重音字母、
排版引号与破折号、全部已分配的货币符号（`€ £ ¥ ₹ ₽ ₿ ₺ ₴`…）、不可见的间距/格式字符，以及技术排版用的字母类符号（`™ ℃ № ℂ ℊ ℓ`、双线大写、Å/Ω/K 那批）。接下来要加哪些区块
（Latin Extended-A、等宽终端字符集）以及逐码位清单都在 [TODO.md](TODO.md)；
当前二进制里到底有什么，跑 `python tools/coverage.py` 看。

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
sources/glyphs/*.svg             构建输入：字形数据表，一个区块一个文件
sources/controls/*.svg           不可见码位画成可见方框（只给 debug 构建用）
sources/design-sheets/*.svg      原始设计样张（仅供参照，不参与构建）
tools/import_sheet.py            样张 → 数据表
tools/build_font.py              数据表 → TTF + WOFF2 + fonts/metrics.json
tools/verify_font.py             结构 / 几何 / 字距校验
tools/specimen.py                生成 docs/specimen.png 与 docs/specimen.html
tools/probe_browser.py           证明浏览器真的应用了 kerning
tools/svgfont.py                 共享几何层：SVG 解析、矩阵、轮廓
tools/coverage.py                按区块报告当前覆盖（字体里到底有什么）
fonts/                           构建产物（已提交，见「可重复构建」）
                                 <字族>-Thin/-Regular/-Bold.ttf + metrics-<字重>.json
docs/                            样张、字重对照、海报、比较图、校验报告
docs/reference/<表名>.png        每张数据表的浏览器渲染（校验基准）
build_all.ps1                    Windows 一条命令跑全流程
Makefile                         非浏览器步骤的可移植等价物
TODO.md                          字符集路线图：加哪些区块、哪些码位、下一步是什么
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
`docs/reference/*.png`、跑浏览器探针，任何一步不过就整体失败。
`./build_all.ps1 -Svg 新文件.svg` 会先替换设计源。

## 加一个字形

字形几何放在 `sources/glyphs/` 下的**数据表**里，一个 Unicode 区块一个文件（diff 小）。
构建时多张表自动合并；同一个码位出现在两张表里会直接报错。

1. 往对应表末尾追加一个分组（或新建 `sources/glyphs/*.svg`）：

   ```svg
   <g id="u2014" transform="translate(24, 24)">
     <path d="M 2,16.5 L 26,16.5 L 26,22.5 L 2,22.5 Z" />
   </g>
   ```

   字形可以用**描边**画而不是填充——`fill="none"` 配 `stroke` / `stroke-width` /
   `stroke-linecap` / `stroke-linejoin`（`⅌` 就是这样画的）。构建时把描边换算成轮廓：
   SVG 已经把线定义清楚了，不需要猜；开路径保持开放。带 `stroke-dasharray` 的描边
   元素按装饰跳过，因为虚线轮廓对字形没有意义。

   设计坐标：y 向下，基线 `y=40`，大写高 `6..40`。分组上的 `transform` 只是它在这张
   表里摆在哪，构建时会忽略；`uXXXX` 分组以外的内容（网格线、标签、标题）也一律忽略。

2. `make fonts` —— 覆盖范围、`cmap`、advance、边距、kerning 全部跟着数据表走，
   代码里没有任何写死的码位。
3. `make verify` —— 期望覆盖范围从数据表推导，新字形一出现就自动纳入校验。浏览器交叉
   校验（C1b/C2）需要参考图：`./build_all.ps1` 会为每张表生成一份到 `docs/reference/`。
   没有参考图时这两项会**跳过并写明**，不会假装通过。
4. `make specimen` 刷新样张。

手上是样张而不是数据表？`python tools/import_sheet.py in.svg sources/glyphs/extra.svg`
会把几何原样搬进一张数据表。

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
  边缘后退。`kern = −0.30 × 多余量`，向下取 5、单对最多 −60。只对「排印相邻」的
字符生成——判据是 Unicode **名字**以 `LATIN` 开头，加上会挨着字母的标点（`ª º µ`
在连续文本里当字母用，按名字单列进白名单）。若按 Unicode **类别**判定，每个技术符号
都会和整个字母表配成字对：仅 80 个 Letterlike 码位就产生了 2676 个 `"ℊ` 这样的噪声。
小于 15 单位（1.5% em，肉眼不可辨）的不进表。
这样表里是几千对而不是几万对。
  `HH`/`nn`/`oo` 本来就没多余空白，保持 0。
- **类压缩**：Latin Extended-A 进来后模型产出约 7500 个字对，占 GPOS 的绝大部分。
  把「对任何伙伴的 kern 行为都在容差内一致」的字形并成类，类值取成员均值再取整。
  当前产物的实测：

  | 容差 | 类数（左×右） | GPOS | 字体 | 最大误差 | 膨胀 |
  | --- | --- | --- | --- | --- | --- |
  | 4 | 130 × 113 | 31 KB | 82 KB | 0 | 0 |
  | 12（默认） | 91 × 79 | 16 KB | 67 KB | 10 单位（1% em） | 0 |
  | 16 | 49 × 45 | 6 KB | 57 KB | 15 单位 | 6208 对 |
  | 逐字对 | — | 22 KB | 73 KB | 0 | 0 |

  容差 12 是最后一个**零膨胀**（模型本来不动的字对不会被波及）的设置；16 能再把表砍一半，
  但会让约 9% 的未测字对获得最多 20 单位——那是改设计，不是压缩。构建拒绝发布误差超过
  `KERN_CLASS_MAX_ERR` 的产物；校验会重新算一遍模型，再**用 HarfBuzz 整形二进制**确认。
- **只有一张表**：`GPOS`。传统 `kern` 表只在小字对集合时写（老桌面软件用），超出 16 位
  长度字段就跳过——有 Latin Extended-A 之后一直如此，构建会明说。Chromium 忽略
  老表，所以两张都写、并逐对校验一致；`probe_browser.py` 在 Edge 里量同一串文字的
  DOM 宽度，证明它真的生效。

想换别的字距模型，一个参数的事：

```bash
python tools/build_font.py --bearings uniform --kern off   # 均匀边距
python tools/build_font.py --bearings optical --kern off   # 只做光学边距
python tools/build_font.py --spacing mono --mono-cell 680  # 等宽
```

三种状态并排见 `docs/spacing-variants.png`。

## 字重

`Regular` 是唯一的母版，`Thin` / `Bold` 由**轮廓沿法线均匀偏移**派生（这套字是
单线条几何体，笔画处处等宽，所以偏移能保持设计语言）：

| 字重 | 偏移量 | 笔画 | usWeightClass |
| --- | --- | --- | --- |
| Thin | −0.5 设计单位 | 4.6 → 3.6 | 300 |
| Regular | 0（母版） | 4.6 | 400 |
| Bold | +0.7 设计单位 | 4.6 → 6.0 | 700 |

每个字形实际用的偏移量不是手调的，而是**由几何卡出来的**，保证细节不在偏移里烂掉：

* 孔的内切半径 ≥1.6 单位、岛（孔里的墨）与孔壁的间隙 ≥1.6 单位，否则自动缩小偏移
  （Bold 下 10 个字形被收敛，如 `‰ © Å ¼`；同时设了「不低于目标值一半」的下限，
  免得它们在字重上等于没变）；
* 变细时墨迹平均厚度 ≥1.6 单位，`¼ ¾` 因此不会被削成发丝；
* 偏移后轮廓数必须不变（孔被吞掉、笔画被切断都说明偏移过头了）。

用到的每个偏移量都写进 `metrics-<字重>.json`，校验按同一份记录复算几何——构建和
校验不会各算一套。一处诚实的缺口：浏览器交叉校验（C2）比对的是**母版**设计稿的渲染，
所以派生字重上这一项**跳过**；C1/C1b 仍然证明编译出的轮廓等于该字重应有的几何
（Bold 最大偏差 0.66 单位）。

有一个字形必须重画才能让字重成立：`¶` 原本是一条闭合轮廓、实心碗、两支之间只有
1.8 单位——Bold 一加就缩到 0.4，整个字糊成一块。现在改成有孔的碗、4.6 宽竖笔、
4.6 的缝（宽度 19.5 → 13.6），设计稿与数据表同步修改。

因为偏移来自布尔运算，三个字重是**独立的静态字族**而不是可变字体：插值要求三条轮廓
的控制点结构完全对应，偏移做不到这点。

## 不可见码位

空格和格式控制符没有轮廓，但有宽度——它们不是通常意义上的"字形"。编码了 38 个：

| 分组 | 码位 | 轮廓 | advance |
| --- | --- | --- | --- |
| 固定宽度空格 | U+2000–2006, 2009, 200A, 202F, 205F | 无 | `INVISIBLE_SPACES`（em 比例） |
| figure / punctuation space | U+2007, U+2008 | 无 | 与 `0` / `.` 同宽——语义就是"一样宽" |
| 零宽控制符 | U+200B–200F, 202A–202E, 2060–2064, 2066–206F | 无 | 0，共用一个空字形 |
| 不换行空格 | U+00A0 | 无 | 与空格同宽 |

七个码位**明确不编码**：`U+2028`/`U+2029` 是行/段分隔符（换行语义，不是形状），
`U+2065`、`U+20C1`–`U+20C4` 是未分配码位——编码它们等于抢占将来的标准。两道独立闸门：
`import_sheet --assigned-only` 在抽取时按 Unicode 数据丢弃未分配码位（设计稿常给这些
空槽也画占位图形），`UNENCODED` 让构建再拒一次；校验发现它们出现在 cmap 里就报错。

宽度表是唯一来源：文字字体的 advance 与 debug 构建都取它，校验再按表复算并与二进制比对，
所以"表改了、字体没重建"会被抓住（`F: U+2003 advance=1000，应为 900`）。

### debug 对照字体

`dataCerebrum Display Debug` 把这 38 个码位**画出来**：固定宽度空格画成跨度正好等于
advance 的卡尺，控制符画成带标记的方框。它存在的理由很简单——一个码位不可能既是空白
又是图形；想看排版里到底有没有这些字符，就把那段文字切成这款字体。

宽度同样取自同一张表，只有一处刻意例外：25 个零宽控制符在 debug 字体里按墨迹给宽度，
否则方框会盖在相邻字符上。这个例外只用于显示——文字字体里它们仍是 0。

## 海报

`docs/poster.svg` 是一张用这套字本身排的宣传页。里面的文字**是轮廓而不是 `<text>`**：
`tools/poster_build.py` 先用 HarfBuzz 排好版（所以 kerning 生效），再把每个字形写成路径，
因此即使读者机器上没装这套字，打开也一样。上面的数字（码位数、kern 对数、区块构成、
cap/x-height）在构建时从 `fonts/metrics.json` 读取，海报不会和字体脱节。

`docs/poster-terminal.svg` 是第二张：横版「终端版」，边框、引导线、分隔线全部由字体自己的
制表符拼成——它能对齐，靠的正是闸门 H。

`docs/poster-swiss.svg` 是第三张：白底黑字、12 栏网格、唯一一个红色强调的国际主义风格。
三张都从 `fonts/metrics.json` 取数，随 `make specimen` 重出。

## 校验

`tools/verify_font.py` 任何一项不过就非零退出，所以 `build_all.ps1` 不可能产出
未经校验的字体。

| 检查 | 在证明什么 | 门限 |
| --- | --- | --- |
| **S** 光栅器自检 | 校验脚本自己的光栅化是对的：已知面积的图形、两种填充规则 | 面积误差 ≤1% |
| **A** 结构 | 表齐全、`cmap` 恰好等于 `sources/glyphs` 里的码位加上合成的空格、每个字形有轮廓、`hmtx.lsb == glyf.xMin` | 全等 |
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
- **kerning 逐对写**（Latin Extended-A 进来后约 7000 对，`GPOS` PairPos format 1），没有做类压缩，
  二进制比无 kern 版本大；不做 RTL、竖排、上下文定位。
- **光学边距是量出来的**，不是眼睛调的：一致、可复现，但替代不了专业字体设计师的
  逐字判断——`docs/spacing-variants.png` 就是留给人工复核的。
- **没有 hinting**：只靠抗锯齿，11px 以下会发虚。
- **字重是派生的，不是画的**：对单线条几何体合理，但连笔处、粗细对比没有任何光学补偿。
  可变字体需要两个控制点兼容的母版，所以三个字重以静态文件发布。

## 许可

采用 **font.netSince.com Project Public License (fnSPPL) Version 1**。
版权所有 (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com。

- 全文：[`LICENSE`](LICENSE) 与 <https://licenses.netsince.com/fnSPPL-1.0>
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

- 字形设计：`dataCerebrum`（`sources/design-sheets/`）
- 构建流水线与校验：netSince.com
