# TODO — 字符集路线图

已交付：**Basic Latin**、**Latin-1 Supplement**、**Latin Extended-A**、**General
Punctuation**、**Currency Symbols**、**Letterlike Symbols** —— 541 个码位；
**Thin / Regular / Bold 三个字重**（Regular 为母版，另两个由轮廓均匀偏移派生）。
实时数字用 `python tools/coverage.py` 查看（读 `fonts/metrics.json`，不从本文档手抄）。

图例：✅ 已交付 · 🚧 进行中 · ⬜ 待开始 · ⛔ 明确不做

## 总览

| 区块 | 范围 | 区块码位 | 已覆盖 | 状态 | 数据表 |
| --- | --- | --- | --- | --- | --- |
| Basic Latin | `U+0020–007E` | 95 | 95 | ✅ | `basic-latin.svg` |
| Latin-1 Supplement | `U+00A0–00FF` | 96 | 96（95 轮廓 + NBSP 别名） | ✅ | `latin-1-supplement.svg` |
| General Punctuation | `U+2000–206F` | 112 | 71 | ✅ 可见字形全有（余 41 见 §3） | `general-punctuation.svg` |
| Currency Symbols | `U+20A0–20CF` | 48（已分配 33） | 33 | ✅ 已分配的全有 | `currency-symbols.svg` |
| Letterlike Symbols | `U+2100–214F` | 80 | 80 | ✅ | `letterlike-symbols.svg` |
| Latin Extended-A | `U+0100–017F` | 128 | 128 | ✅ | `latin-extended-a.svg` |
| Box Drawing | `U+2500–257F` | 128 | 128 | ✅ 并入主字体（格子锁定） | `box-drawing.svg` |
| Block Elements | `U+2580–259F` | 32 | 0 | ⬜ 需等宽变体 | — |
| Geometric Shapes | `U+25A0–25FF` | 96 | 96 | ✅ | `geometric-shapes.svg` |
| Arrows | `U+2190–21FF` | 112 | 112 | ✅ | `arrows.svg` |
| Greek / Cyrillic | `U+0370–04FF` | ~400 | 0 | ⛔ | — |
| CJK / Hangul / Emoji | — | 2 万+ | 0 | ⛔ | — |

## 1. 已交付（含为此做过的工程改动）

### 字符集

- [x] **Letterlike Symbols** 整块 80 个（`™ ℃ № ™ ℂ ℍ ℕ ℙ ℚ ℝ ℤ ℊ ℓ ℮ Ω Å K`、
      双线大写、花体、罗盘/温度/欧姆等），其中 `U+212B` Å 与 `U+212A` K 是规范等价
      形式，校验 G 固定住"两份必须逐项一致"

- [x] **Basic Latin** 95 个码位（94 字形 + 空格）
- [x] **Latin-1 Supplement** 整块 96 个：`¢ £ ¥ ¤ § ¨ © ª « ¬ ­® ¯ ° ± ² ³ ´ µ ¶ · ¸ ¹ º » ¼ ½ ¾ ¿ × ÷`
      + 62 个带变音符号的字母（`À Á Â … ÿ`）+ `U+00AD` 软连字符
- [x] **General Punctuation** 可见字形 71 个：`‐‑‒–—―‖‗‘’‚‛“”„‟†‡•‣․‥…‧‰‱′″‴⁗‹›⁄⁏⁐⁑⁒` 等
- [x] `U+00A0` 不换行空格 → 空格字形（别名，无轮廓）

### 字重（T4，已完成）

- [x] **Thin −0.5 / Regular 0 / Bold +0.7**（设计单位）：Regular 是唯一母版，
      另两个由 `svgfont.offset_shapes()` 沿法线均匀偏移派生
- [x] **几何约束自动限制每个字形的偏移量**：孔内切半径 ≥1.6、岛-壁间隙 ≥1.6、
      墨迹平均厚度 ≥1.6、轮廓数不变；Bold 下 10 个字形、Thin 下 0 个被收敛
- [x] 偏移量写进 `metrics-<weight>.json`，verify 按同一记录复算（构建与校验不会各算一套）
- [x] 字重相关的 name/OS-2：`usWeightClass`、`fsSelection`、`head.macStyle` 一致
- [x] **修正 ¶（U+00B6）的字形**：原设计是「实心碗 + 3.6 宽竖笔 + 两支间距 1.8」，
      三档字重下都糊成一块（加粗只是把 1.8 压到 0.4）。改成品字形：碗开孔（4.4×4.8）、
      竖笔回到 4.6、两支间距 4.6，宽度 19.5 → 13.6。设计稿与数据表已同步
- [x] 派生字重跳过 C2（比对基准是母版设计稿的渲染），并写明原因而不是假装通过
- [x] `docs/weights.png` 三档对照

### 管线（这些是加字符集时一并补的）

- [x] **数据表与版面解耦**：`sources/glyphs/*.svg` 只放 `<g id="uXXXX">`；设计原稿归档在
      `sources/design-sheets/*.svg`（仅供参考，不参与构建）
- [x] **`<use>` / `<defs>` 支持**：设计稿用组件拼字（`É` = `b-E` + `m-acute`、`²` = `d-2` 缩放平移），
      解析器按 SVG 语义处理 `href` + `x/y` + `transform`，带循环引用保护
- [x] **`import_sheet.py` 连 `<defs>` 一起搬**，否则合成字形全部悬空
- [x] **码位别名**：`cmap` 一对多，`metrics.json` 记录，verify 检查「别名不带轮廓」
- [x] **校验范围从 sources 推导**（不再写死 `U+0020..007E`），样张同理
- [x] **每张数据表一份参考渲染**：`build_all.ps1` 遍历 `sources/glyphs/*.svg` → `docs/reference/<表名>.png`
- [x] **`hhea` 撑到墨迹极值**（910 / −200）：加了重音后上伸超过 800，不撑开会被裁
- [x] **kerning 只对「排印相邻」字符生成**：字母 + 挨着字母的标点；`´ ⁄ ′ ‾` 这类符号不再对全表生成字对
- [x] **kerning 阈值 1.5% em**（15 单位），低于此值肉眼不可辨，不进表
- [x] **传统 kern 表容量守卫**：字对多到撑爆它的 16 位长度字段时自动只写 GPOS
- [x] **C2 亚像素细化方向修正**（掩膜位移 vs 窗口位移搞反了），`⁜` 从 0.834 → 0.881

## 2. 单个符号（✅ 已交付）

- [x] `U+20AC` `€` EURO —— 随 Currency Symbols 整块交付
- [x] `U+2122` `™` TRADE MARK —— 随 Letterlike Symbols 整块交付
- [ ] 顺手核对：`¤`（已在 Latin-1）与 `¢ £ ¥ €` 的横笔位置/粗细是否一致

> 两个区块最终都是整块交付：Currency Symbols 的 33 个已分配码位（`₽ ₩ ₺ ₴ ₦ ₿ ₹…`）
> 与 Letterlike Symbols 的 80 个全在。剩余 15 个货币码位是 Unicode 未分配槽位，不编码。

## 3. General Punctuation 剩下的 41 个（✅ 已交付 38 个，3 个明确不做）

这 41 个**不是漏画**，而是空白与不可见控制符。按类别处理：

### 3.1 固定宽度空格（13 个）✅ 已交付

现在别名只能共用目标字形的宽度，这批各自宽度不同，得给别名表加一个宽度覆盖字段。

| 码位 | 名称 | 目标宽度 |
| --- | --- | --- |
| `U+2000` | EN QUAD | 0.5 em |
| `U+2001` | EM QUAD | 1 em |
| `U+2002` | EN SPACE | 0.5 em |
| `U+2003` | EM SPACE | 1 em |
| `U+2004` | THREE-PER-EM SPACE | 1/3 em |
| `U+2005` | FOUR-PER-EM SPACE | 1/4 em |
| `U+2006` | SIX-PER-EM SPACE | 1/6 em |
| `U+2007` | FIGURE SPACE | = 数字 advance（由 `metrics.json` 里的 `0` 取值） |
| `U+2008` | PUNCTUATION SPACE | = `.` 的 advance |
| `U+2009` | THIN SPACE | 1/5 em |
| `U+200A` | HAIR SPACE | 1/12 em |
| `U+202F` | NARROW NO-BREAK SPACE | 1/5 em |
| `U+205F` | MEDIUM MATHEMATICAL SPACE | 2/9 em |

- [x] 给 `ALIASES` 加宽度覆盖（`{码位: (目标码位, 宽度或 None)}`）
- [x] verify 增加 F 检查：不可见码位无轮廓、advance 等于表值、禁止码位缺席
      （破坏性验证：改表不重建 → 红；手改产物 advance → 红）
- [x] `U+2007` / `U+2008` 由 metrics 现场取值，不写死数字

### 3.2 零宽与格式字符（25 个）✅ 已交付（共用一个空字形）

`U+200B` ZWSP · `U+200C` ZWNJ · `U+200D` ZWJ · `U+200E/F` LRM/RLM ·
`U+202A–202E` 双向嵌入/覆盖 · `U+2060` WORD JOINER · `U+2061–2064` 不可见算子 ·
`U+2066–2069` 双向隔离 · `U+206A–206F` 已弃用的格式开关

- [ ] 映射到零宽空字形（advance = 0）。**注意**：`U+200C/D` 在连写语言里影响成形，
      本字体是拉丁显示字体，做零宽即可，不做 ZWJ 序列

### 3.3 分隔符与未分配（3 个）—— 不做字形

`U+2028` LINE SEPARATOR · `U+2029` PARAGRAPH SEPARATOR · `U+2065`（未分配）

- [x] 在 README / coverage 输出里标注为「按设计不做」，并由 `UNENCODED` + F 检查强制

## 4. Latin Extended-A（128 个）✅ 已交付

全部 128 个码位：整套上标记（macron / breve / caron / ogonek / dot above / double
acute / cedilla / stroke）、`Ĳ ĳ Œ œ Ŀ ŀ ŉ Ŋ ŋ ſ ı` 等无法合成的字母。设计稿用 231 处
`<use>` 组件拼装，管线按 SVG 语义解析。

### 4.1 可复用组件（Latin-1 稿里已有）

`b-A b-C b-E b-I b-N b-O b-U b-Y b-a b-c b-e b-id b-n b-o b-u b-y` ·
`m-acute m-ced m-circ m-dia m-grave m-ring m-tilde` · `d-1 d-2 d-3 d-4`

### 4.2 需要新画的组件（约 7 个）

- [ ] caron `ˇ`（`Č č Š š Ž ž Ř ř Ň ň`）
- [ ] macron `¯`（`Ā ā Ē ē Ī ī Ō ō Ū ū`）
- [ ] breve `˘`（`Ă ă Ĕ ĕ Ğ ğ Ĭ ĭ Ŏ ŏ Ŭ ŭ`）
- [ ] ogonek `˛`（`Ą ą Ę ę Į į Ų ų`）
- [ ] dot above `˙`（`Ċ ċ Ė ė Ġ ġ Ż ż`）
- [ ] double acute `˝`（`Ő ő Ű ű`）
- [ ] stroke（`Đ đ Ħ ħ Ł ł Ŧ ŧ`）—— 不是上标记，是穿过字母的横/斜笔，要单独处理

### 4.3 必须单独设计、合成不出来的字母（约 12 个）

`Ĳ ĳ Œ œ ĸ Ŀ ŀ ŉ Ŋ ŋ ſ ı`

- [ ] 先做组件，再扫一遍 128 个码位看有多少能拼出来（预计 ~110 个）

## 5. T3 终端区块（✅ 已交付，并入主字体）

原计划是另发一款 Mono 字体，实际没这个必要：设计稿把这三块画在同一套 **32 × 40 设计
单位的格子**上（细线 2.4 单位、重线 4.8、横线居中 y=24、竖线居中 x=16），所以只需要
把**这些码位**的 advance 锁死在一格，而不是把整个字体改成等宽。

- [x] **格子锁定**：advance = 32 × scale = 640 单位（所有字重一致），墨迹保持绝对坐标，
      不走光学边距——边距会把墨迹往中间推，相邻格子就接不上了
- [x] **对格校验（闸门 H）**：advance 必须等于格子宽；制表符伸到边上的墨迹（端口）必须
      落在该边中线上、每段笔画粗细在范围内；三条对角线 `╱╲╳` 必须角到角横跨整格
- [x] `▬ ▭ ▰ ▱ ◯` 五个符号按设计画得比格子宽（34–39 单位），它们不参与拼接，
      校验把它们作为 note 报出而不是判失败
- [x] **虚线描边**：`◌`（U+25CC DOTTED CIRCLE）本体就是虚线圆，所以去掉了原先"带
      dasharray 的描边按装饰跳过"的权宜规则——虚线是几何，不是标记

## 6. 字重的后续（T4 二期）

- [ ] **可变字体（`wght` 轴）**：需要两个控制点兼容的母版。当前偏移结果来自布尔运算，
      点数与顺序都不一致，无法直接插值；要么手绘一个真 Bold 母版，要么做「偏移后重采样
      到同一拓扑」的预处理
- [ ] **交界处的光学补偿**：现在字重只做均匀偏移，`&` `§` `@` 这类笔画交汇处加粗后会比
      竖笔更黑，专业做法是逐处收刀
- [ ] **6 个无法机械加粗的字形**：`℃ ℉ ₨ ₥ ⅽ`（Bold）与 `₷`（Thin）在几何约束下只能取
      偏移 0——再偏移就会把小孔/相邻笔画并死。它们要么手绘各字重母版，要么在文档里
      注明「该字重下保持 Regular 形态」；其余 373 个字形都能正常派生
- [ ] **派生字重的浏览器参考渲染**：把偏移后的几何导出成临时 SVG 让 Edge 截图，
      C2 就能覆盖 Thin/Bold（现在明确跳过）
- [ ] **Thin 的下限**：−0.5 是通过校验的最大值；−0.6 就让 `ì` 一类小字形掉到 0.94。
      想要更细的 Light，得先提高取整精度（例如 2048 upm）

## 7. 待决策 / 设计复核

- [ ] **`© ®` 的圆环壁厚 4.0**，比正文笔画 4.6 略细（`°` 是 3.4，否则孔会堵死）。
      是设计选择，还是导入时统一加粗？—— 需要设计侧确认（加粗后这些字形会自动收敛，
      但母版的壁厚本身仍待定）
- [ ] **`§` `¶` `*` 的视觉重量**：新表这几个和 ASCII 段的比例要对齐复核
- [ ] **长横类字形的边距**：`—` `–` `_` 走通用光学模型，实际排版看一眼是否过松
      （若要特例，就是在 `optical_bearing()` 里给宽墨迹字形单独规则）
- [ ] **`U+00A4` `¤`** 与 `€ £ ¥ ¢` 的统一性（见 §2）
- [x] **kerning 类压缩（已做）**：7501 字对 → 1669 类对（左 91 / 右 79 类），
      GPOS 22 KB → 16 KB，字体 73 → 67 KB，最大误差 10 单位、膨胀 0。
      实测：容差 4 反而更大（31 KB，密集矩阵）、分段 lookup 也更差（classDef 按
      lookup 重复）；容差 16 能到 6 KB，但会让 6208 个未测字对获得字距，已放弃。
      传统 `kern` 表仍不写（超 16 位上限），一律只发 GPOS

## 8. 工程债 / 观察项

- [ ] **verify 耗时**：541 码位下全量校验约 4 分钟（C1/C2 逐字形光栅化 + E 的 7501 次
      HarfBuzz 整形）。目前可接受，再加区块要考虑并行或抽样
- [ ] **`docs/compare.png` 体积**：262 字形已 760 KB，字符集到 500 时会很大；
      可按区块分文件输出
- [ ] **`sources/design-sheets/` 与数据表的一致性**：原稿改了要重跑 `import_sheet.py`，
      目前没有自动检查（可以在 verify 里比对原稿和派生物的几何）

## 9. 每个区块的 Definition of Done

- [ ] `make fonts` 通过，`fonts/metrics.json` 的 `coverage` 更新
- [ ] `make verify` 八项全过（含新码位的 C1/C1b/C2）
- [ ] `docs/reference/<表名>.png` 已生成（`build_all.ps1` 自动做）
- [ ] `make specimen` 重出样张，字符集网格包含新字符
- [ ] `README` / `README.zh-CN` 的覆盖范围描述更新
- [ ] 提交信息写明：新增码位数、新增轮廓数、kerning 对数变化、字体体积变化
- [ ] 本文件的复选框与总览表状态更新
