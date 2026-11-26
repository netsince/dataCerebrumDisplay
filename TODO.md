# TODO — 字符集路线图

当前已交付：**Basic Latin `U+0020–U+007E`（95 个码位，全部）**。
下面是每个字符集的状态与逐码位清单。实时数字用 `python tools/coverage.py` 查看——
它读 `fonts/metrics.json`，不从本文档手抄，所以这里不写会过期的统计。

图例：✅ 已交付 · 🚧 进行中 · ⬜ 待开始 · ⛔ 明确不做

## 总览

| 优先级 | 区块 | 范围 | 区块码位 | 目标 | 要画的轮廓 | 状态 | 数据表 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | Basic Latin | `U+0020–007E` | 95 | 95 | 94 | ✅ | `basic-latin.svg` |
| T1 | Latin-1 Supplement | `U+00A0–00FF` | 96 | 14 | 12 | ⬜ | `latin-1-supplement.svg` |
| T1 | General Punctuation | `U+2000–206F` | 112 | 11 | 11 | ⬜ | `general-punctuation.svg` |
| T1 | Currency Symbols | `U+20A0–20CF` | 48 | 1 | 1 | ⬜ | `currency-symbols.svg` |
| T1 | Letterlike Symbols | `U+2100–214F` | 80 | 1 | 1 | ⬜ | `letterlike-symbols.svg` |
| T1+ | Latin-1 符号补全 | `U+00A1–00BF` | 31 | +17 | 17 | ⬜ | `latin-1-supplement.svg` |
| T2 | Latin-1 字母 | `U+00AA–00FF` | 65 | 65 | ≤65 | ⬜ | `latin-1-supplement.svg` |
| T2 | Latin Extended-A | `U+0100–017F` | 128 | 128 | ≤128 | ⬜ | `latin-extended-a.svg` |
| T3 | Box Drawing | `U+2500–257F` | 128 | 128 | 128 | ⬜ | `mono-box-drawing.svg` |
| T3 | Block Elements | `U+2580–259F` | 32 | 32 | 32 | ⬜ | `mono-block-elements.svg` |
| T3 | Geometric Shapes | `U+25A0–25FF` | 96 | 部分 | ~40 | ⬜ | `mono-geometric-shapes.svg` |
| T3 | Arrows | `U+2190–21FF` | 112 | 部分 | ~30 | ⬜ | `mono-arrows.svg` |
| ⛔ | Greek / Cyrillic | `U+0370–04FF` | ~400 | 0 | 0 | ⛔ | — |
| ⛔ | CJK / Hangul / Emoji | — | 2 万+ | 0 | 0 | ⛔ | — |

T2 的「≤」是因为带变音符号的字母可以由组件合成（见 2.2），不必逐个画。

## 0. 工程前置

任何新区块开工前，这些必须成立。前两项已经在重构里做完。

- [x] 字形数据与版面解耦：`sources/glyphs/*.svg` 纯数据表，多表合并，重复码位报错
- [x] 校验范围从 sources 推导（不再写死 `U+0020..007E`），样张同理
- [x] 每张数据表的参考渲染：`build_all.ps1` 遍历 `sources/glyphs/*.svg` → `docs/reference/<表名>.png`
- [ ] **码位别名**：`cmap` 一对多，`U+00A0` → 空格、`U+00AD` → 空字形
      （`build_font.py` 增加别名表 + verify 检查「别名指向的字形存在且 advance 正确」）
- [ ] **长横类字形的边距特例**：`—` `–` `_` 这类宽墨迹字形，若按统一光学边距算，
      字距会虚；需要给它们单独的边距规则
- [ ] verify 增加一项覆盖率门：`cmap` ⊇ 数据表声明的码位（现在只有 `==`，别名引入后需要放宽）
- [ ] 新表加完后更新 `README` / `README.zh-CN` 的覆盖范围描述

## 1. T1 — 排版必需（27 码位 / 25 轮廓）

### 1.1 Latin-1 Supplement — 14（12 轮廓 + 2 别名）

- [ ] `U+00A0` NBSP — **别名** → 空格字形，不画
- [ ] `U+00AD` SHY 软连字符 — **别名** → 空字形，不画
- [ ] `U+00A2` `¢` CENT — 由 `c` + 竖笔
- [ ] `U+00A3` `£` POUND — 由 `L` + 横笔
- [ ] `U+00A5` `¥` YEN — 由 `Y` + 双横笔
- [ ] `U+00A7` `§` SECTION — 新设计（S 形断口）
- [ ] `U+00A9` `©` COPYRIGHT — `o` 环 + 缩小的 `C`，小尺寸要单独调
- [ ] `U+00AE` `®` REGISTERED — `o` 环 + 缩小的 `R`，同上
- [ ] `U+00B0` `°` DEGREE — `o` 缩小到上标位
- [ ] `U+00B1` `±` PLUS-MINUS — `+` + 下横
- [ ] `U+00B6` `¶` PILCROW — 新设计
- [ ] `U+00B7` `·` MIDDLE DOT — `.` 缩小居中
- [ ] `U+00D7` `×` MULTIPLICATION — `+` 转 45°
- [ ] `U+00F7` `÷` DIVISION — `-` + 上下两点

### 1.2 General Punctuation — 11

- [ ] `U+2013` `–` EN DASH — 由 `-` 延到 0.5 em
- [ ] `U+2014` `—` EM DASH — 由 `-` 延到 1 em（注意 §0 的边距特例）
- [ ] `U+2018` `‘` — 新设计（弯钩）
- [ ] `U+2019` `’` — 同上，镜像
- [ ] `U+201C` `“` — 同上，双联
- [ ] `U+201D` `”` — 同上，镜像
- [ ] `U+2020` `†` DAGGER — 竖笔 + 横笔
- [ ] `U+2021` `‡` DOUBLE DAGGER — 双横笔
- [ ] `U+2022` `•` BULLET — `.` 放大居中
- [ ] `U+2026` `…` ELLIPSIS — 三连 `.`，收紧
- [ ] `U+2030` `‰` PER MILLE — `%` + 一个点

### 1.3 Currency Symbols — 1

- [ ] `U+20AC` `€` EURO — `C` + 双横笔
      （注意：`¢ £ ¥` 不在这个区块，在 Latin-1 Supplement）

### 1.4 Letterlike Symbols — 1

- [ ] `U+2122` `™` TRADE MARK — 缩小的 `T` + `M`，小尺寸要单独调
      （`© ®` 不在这个区块，在 Latin-1 Supplement）

### 1.5 可选：一次补全 Latin-1 的符号区（+17）

Latin-1 非字母码位共 31 个，上面占了 14 个。补齐剩下 17 个：

- [ ] `U+00A1` `¡` · `U+00BF` `¿`（西语倒问叹）
- [ ] `U+00A4` `¤` · `U+00A6` `¦` · `U+00AC` `¬` · `U+00AF` `¯`
- [ ] `U+00AA` `ª` · `U+00BA` `º`（序数标记，相当于缩小上标字母）
- [ ] `U+00AB` `«` · `U+00BB` `»`（法德书名号）
- [ ] `U+00B2` `²` · `U+00B3` `³` · `U+00B9` `¹`（上标数字）
- [ ] `U+00BC` `¼` · `U+00BD` `½` · `U+00BE` `¾`（分数）
- [ ] `U+00B5` `µ`（micro sign，字形同希腊 mu）

**先不做**：`U+00A8` `¨` · `U+00B4` `´` · `U+00B8` `¸` —— 这三个是间隔附加符号，
属于 T2 的组件体系，单独做会和其他部件对不齐。

### 1.6 待你拍板

- [ ] **引号形态**：弯引号（排版惯例）还是直角风格（和现有直线语汇统一）？我建议弯的。
- [ ] **是否并入 1.5 的 +17**（含 `« »`）：并入后 T1 总计 46 码位 / 44 轮廓。

## 2. T2 — 西欧完整（193 码位，可合成到 ≤193 轮廓）

### 2.1 附加符号组件（约 12 个，画一次复用）

- [ ] acute 锐音符 · grave 钝音符 · circumflex 抑扬符 · tilde 波浪符 · diaeresis 分音符
- [ ] ring 上圆环 · cedilla 下加符 · caron 弯钩 · macron 长音 · breve 短音
- [ ] dot above 上点 · ogonek 尾钩

### 2.2 合成覆盖

- [ ] Latin-1 的 62 个带符号字母（`À Á Â … ÿ`）
- [ ] Latin Extended-A 里可由「基字母 + 组件」组成的部分（约占 128 的 70%）
- 决策：**预组合**（生成独立轮廓，简单、兼容性最好）还是 **`GPOS` mark 定位**
  （体积小、能组合任意符号，但旧软件不一定支持）？倾向预组合。

### 2.3 必须单独设计的特例（合成不出来）

- [ ] `ß ẞ ð Ð þ Þ æ Æ œ Œ ı ſ ŋ ĸ` 等约 12 个

## 3. T3 — 终端 / ASCII art（另发等宽变体）

前提：**必须等宽**，否则方块拼不上。`build_font.py --spacing mono --mono-cell 680`
已经能出等宽版本，这一批应该单独发布为 `DataCerebrum Display Mono`。

- [ ] Box Drawing `U+2500–257F`（128）—— 线要正好落在字格中线/边缘
- [ ] Block Elements `U+2580–259F`（32）—— `█ ▓ ▒ ░` 必须满格无缝
- [ ] Geometric Shapes `U+25A0–25FF`（挑常用约 40）—— `■ ▲ ● ◆ ○ ◇ □ △ ·`
- [ ] Arrows `U+2190–21FF`（挑常用约 30）—— `← → ↑ ↓ ↔ ↕`
- [ ] 等宽变体的配套：`name` 表改族名、`metrics.json` 记录 spacing 模式、样张出两份

## 4. 明确不做

- ⛔ **Greek / Cyrillic**：工作量大（约 400 码位），且几何无衬线做西里尔容易「不像这套字」
- ⛔ **CJK / Hangul / Emoji**：2 万+ 码位，手绘数据表承载不了，也不是这套字体的定位

## 5. 每个区块的 Definition of Done

一个区块算交付，必须同时满足：

- [ ] `make fonts` 通过，`fonts/metrics.json` 的 `coverage` 更新
- [ ] `make verify` 八项全过（含新码位的 C1/C1b/C2）
- [ ] `docs/reference/<表名>.png` 已生成（`build_all.ps1` 自动做）
- [ ] `make specimen` 重出样张，字符集网格包含新字符
- [ ] `README` / `README.zh-CN` 的覆盖范围描述更新
- [ ] 提交信息写明：新增码位数、新增轮廓数、kerning 对数变化、字体体积变化
- [ ] 本文件的复选框勾掉，总览表状态改成 ✅
