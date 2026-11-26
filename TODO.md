# TODO — 字符集路线图

已交付：**Basic Latin**、**Latin-1 Supplement**、**General Punctuation** —— 262 个码位。
实时数字用 `python tools/coverage.py` 查看（读 `fonts/metrics.json`，不从本文档手抄）。

图例：✅ 已交付 · 🚧 进行中 · ⬜ 待开始 · ⛔ 明确不做

## 总览

| 区块 | 范围 | 区块码位 | 已覆盖 | 状态 | 数据表 |
| --- | --- | --- | --- | --- | --- |
| Basic Latin | `U+0020–007E` | 95 | 95 | ✅ | `basic-latin.svg` |
| Latin-1 Supplement | `U+00A0–00FF` | 96 | 96（95 轮廓 + NBSP 别名） | ✅ | `latin-1-supplement.svg` |
| General Punctuation | `U+2000–206F` | 112 | 71 | ✅ 可见字形全有，余 41 为空白/格式字符 | `general-punctuation.svg` |
| Currency Symbols | `U+20A0–20CF` | 48 | 0 | ⬜ 至少补 `€` | — |
| Letterlike Symbols | `U+2100–214F` | 80 | 0 | ⬜ 至少补 `™` | — |
| Latin Extended-A | `U+0100–017F` | 128 | 0 | ⬜ | — |
| Box Drawing | `U+2500–257F` | 128 | 0 | ⬜ 需等宽变体 | — |
| Block Elements | `U+2580–259F` | 32 | 0 | ⬜ 需等宽变体 | — |
| Geometric Shapes | `U+25A0–25FF` | 96 | 0 | ⬜ 挑常用 | — |
| Arrows | `U+2190–21FF` | 112 | 0 | ⬜ 挑常用 | — |
| Greek / Cyrillic | `U+0370–04FF` | ~400 | 0 | ⛔ | — |
| CJK / Hangul / Emoji | — | 2 万+ | 0 | ⛔ | — |

## 已完成（记录用）

- [x] **数据表与版面解耦**：`sources/glyphs/*.svg` 纯数据表，多表合并，重复码位报错
- [x] **校验范围从 sources 推导**，样张同理；不再写死 `U+0020..007E`
- [x] **每张数据表的参考渲染**：`build_all.ps1` 遍历 `sources/glyphs/*.svg` → `docs/reference/<表名>.png`
- [x] **`<use>` / `<defs>` 支持**：设计稿用组件拼带变音符号的字母（`É` = `b-E` + `m-acute`），
      解析器现在按 SVG 语义解析引用并保留 defs
- [x] **码位别名**：`U+00A0` → 空格字形（cmap 一对多）；verify 检查别名不带轮廓
- [x] **传统 kern 表容量守卫**：字对太多时自动只写 GPOS，避免 16 位长度字段溢出
- [x] **kerning 只对「排印相邻」的字符生成**：字母 + 少数标点；`´ ⁄ ′ ‾` 这类符号不再对全表生成字对
- [x] Latin-1 Supplement 整块（95 字形，含 `¢ £ ¥ § © ® ° ± ¶ · × ÷ « » ¼ ½ ¾ ¿ ¡ ² ³ µ` 与 62 个带符号字母）
- [x] General Punctuation 可见字形（71 个：引号、破折、剑号、项目符号、省略号、千分号、素数、书名号…）

## 下一步

### 1. 补齐 T1 剩下的两个符号（最小改动）

- [ ] `U+20AC` `€` EURO —— 由 `C` + 双横笔（Currency Symbols 区块）
- [ ] `U+2122` `™` TRADE MARK —— 缩小 `T` + `M`（Letterlike Symbols 区块）
- [ ] 顺手：`U+00A4` `¤` 已在 Latin-1 表里，确认它和 `€ £ ¥ ¢` 的笔画粗细一致

### 2. 空格类码位（General Punctuation 剩下的 41 个）

这批不是"没画"，而是**宽度不同的空白**，需要「别名 + 自定义 advance」：

- [ ] `U+2002` en space（0.5 em）· `U+2003` em space（1 em）· `U+2009` thin space · `U+200A` hair space
- [ ] `U+2000–2001` · `U+2004–2008` 其余固定宽度空格
- [ ] `U+200B` ZWSP / `U+200C` ZWNJ / `U+200D` ZWJ / `U+2060` WORD JOINER → 零宽别名
- [ ] `U+202F` NNBSP · `U+205F` 中数学空格 → 别名到空格
- [ ] `U+2028–202E`、`U+2061–206F` 为分隔符/双向控制/不可见算子，**不做字形**
- 工程：`ALIASES` 需要支持「同一字形、不同 advance」，实现方式是在别名表里带宽度覆盖

### 3. Latin Extended-A（128 个）

- [ ] 依赖 Latin-1 表里已有的组件（`m-acute` `m-circ` `m-ring` `m-ced` 等），按同样的 `<use>` 方式拼
- [ ] 需要新增组件：caron `ˇ`、macron `¯`、breve `˘`、ogonek `˛`、dot above `˙`、stroke
- [ ] 必须单独设计的：`Ł ł Ħ ħ Đ đ Ŧ ŧ ı ſ Ŋ ŋ` 等约 12 个

### 4. T3 等宽变体（另发 `DataCerebrum Display Mono`）

前提：**必须等宽**，否则方块拼不上。`--spacing mono --mono-cell 680` 已有引擎。

- [ ] Box Drawing `U+2500–257F`（128）—— 线要落在字格中线/边缘
- [ ] Block Elements `U+2580–259F`（32）—— `█ ▓ ▒ ░` 必须满格无缝
- [ ] Geometric Shapes `U+25A0–25FF`（挑常用约 40）
- [ ] Arrows `U+2190–21FF`（挑常用约 30）

### 5. 待验证 / 可能的技术债

- [ ] **长横类字形的边距**：`—` `–` `_` 的边距目前走通用光学模型，需要实际排版看一眼是否过松
- [ ] **kerning 规模**：2095 对（过滤+阈值后）。若继续加区块，考虑改成按类（GPOS PairPos format 2）压缩
- [ ] **Latin-1 里 `© ®` 的圆环粗细**（4.0）比正文笔画（4.6）略细，设计上是否接受
- [ ] **`§`、`¶` 与 `*` 的比例**：新表里这几个的视觉重量需要和 ASCII 段对齐复核

## 每个区块的 Definition of Done

- [ ] `make fonts` 通过，`fonts/metrics.json` 的 `coverage` 更新
- [ ] `make verify` 八项全过（含新码位的 C1/C1b/C2）
- [ ] `docs/reference/<表名>.png` 已生成（`build_all.ps1` 自动做）
- [ ] `make specimen` 重出样张，字符集网格包含新字符
- [ ] `README` / `README.zh-CN` 的覆盖范围描述更新
- [ ] 提交信息写明：新增码位数、新增轮廓数、kerning 对数变化、字体体积变化
- [ ] 本文件的复选框与总览表状态更新
