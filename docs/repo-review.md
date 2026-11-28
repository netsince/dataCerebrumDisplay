# 仓库形态对照：六个知名开源字体 vs 本项目

样本通过 `git clone --depth 1 --filter=blob:none --no-checkout` 只取目录树，再用
`git ls-tree` / `git show` 取 README 与示范图。数据日期 2026-11。

| 样本 | 定位 | 文件数 |
| --- | --- | --- |
| [rsms/inter](https://github.com/rsms/inter) | 无衬线界面字体，独立作者 + 大型社区 | 6,234 |
| [IBM/plex](https://github.com/IBM/plex) | 企业级多语言家族，monorepo | 23,722 |
| [JetBrains/JetBrainsMono](https://github.com/JetBrains/JetBrainsMono) | 编程字体 | 160 |
| [tonsky/FiraCode](https://github.com/tonsky/FiraCode) | 连字编程字体 | 220 |
| [be5invis/Iosevka](https://github.com/be5invis/Iosevka) | 参数化编程字体 | 4,744 |
| [microsoft/cascadia-code](https://github.com/microsoft/cascadia-code) | 微软终端字体 | 41,193 |

## 1. 目录结构

| | Inter | Plex | JB Mono | Fira Code | Iosevka | Cascadia | **本项目** |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 顶层目录 | `src` `misc` `docs` | `packages` `scripts` `test` | `fonts` `sources` `images` `scripts` | `extras` `features` `script` `distr` `googlefonts-qa` | `images` `packages` `changes` `tools` `params` `sample-text` | `sources` `images` `doc` `pipelines` | `fonts` `docs` `sources` `tools` |
| 字形源 | 每字形一个文件（5,985） | 按家族分包 | `sources/` 少量 | `.glyphs` 单文件 | 源码 + 参数 | 每字形 UFO（41k） | **整块 SVG 数据表（9 张）** |
| 提交编译产物 | 否（走 Releases） | 否（CI 发布） | **是**（`fonts/` 120 个） | `distr/` | `packages/` | 否 | **是**（`fonts/` 12 个） |
| 图片目录 | `misc/readme/` | 无 | `images/` | `extras/` | `images/`（3,950） | `images/` | `docs/`（与产物混放） |
| CHANGELOG | `version.txt` | ✅ | ✅ | ✅ | ✅ + `changes/` 分片 | `FONTLOG.txt` | ❌ |
| CONTRIBUTING | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| CODE_OF_CONDUCT | ✅ | ❌ | ✅ | ❌ | ❌ | ✅ | ❌ |
| AUTHORS | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌（写在 NOTICE） |
| CI | 构建 + Pages | 发布 CDN | 构建 | 构建 + Docker | 4 个 workflow | Azure Pipelines | 构建 + 校验 |
| 打包/分发 | Releases + npm | Releases + npm（lerna） | Releases + pip？ | Releases | Releases + npm | Releases + winget | 仅仓库内 `fonts/` |

观察：

- **两种源形态**：大团队走"每字形一个文件"（Inter、Cascadia，几万文件，diff 精确但仓库巨大）；
  小团队走"单一设计文件"（Fira Code 的 `.glyphs`、Iosevka 的参数化）。
  我们用**整块 SVG 数据表**，介于两者之间：diff 是文本、按区块分文件、9 张表覆盖 877 码位。
  这是优势，不该学 Inter/Cascadia 拆成每字形一文件。
- **是否提交编译产物**：JetBrains Mono 提交 120 个二进制，其余都靠 Releases。
  我们提交 12 个且**逐字节可复现**（CI 用 `git diff --exit-code fonts/` 证明），
  这比 JetBrains 的做法更严——保留。
- **CHANGELOG 是唯一全样本都有的东西**，只有我们没有。
- 图片集中放在专用目录（`misc/readme/`、`images/`），我们散在 `docs/` 里与产物混放。

## 2. README 结构

| | 骨架 | 篇幅 |
| --- | --- | --- |
| Inter | 标题 + 一句话 + **首图** → Quick questions → 安装/使用 → 其他发行 → 知名用户 → 赞助者 → 贡献 → 派生字体 | 952 词 |
| Plex | 标题 + 一段介绍 + 指向官网/包 | **419 词（最短）** |
| JB Mono | 标题 + 徽章 → 安装（IDEs / Brew / VSCode / 手动） → **字重图** → **特性图（行长、连字）** → 字符集 → 许可 | 737 词 |
| Fira Code | 标题 → **Problem / Solution** → 下载安装 → 盒子里有什么 → **看起来怎样（图）** → 编辑器兼容表 → 终端兼容表 → 浏览器支持 | 1,393 词 |
| Iosevka | 安装（Releases / 包管理器） → 特性 → 风格集 → 字变体 → 连字 → 从源码构建 → CJK | 1,101 词 |
| Cascadia | 关于 → 字变体 → 特性 → 字符集 → 安装 → 参与 → 行为准则 | 629 词 |

共性：**前面全是"给用户看的"（是什么、长得怎样、怎么装），工程细节要么放文末要么另开文档。**
我们的 README 有 4,045 词 / 19 节，其中约 2/3 是工程细节（校验闸门、可重复构建、转换流程）。
对"来下字体的人"来说，这些太靠前了。

另外：**Fira Code 用 Problem/Solution 讲故事**，Inter 用 Quick questions 自问自答——都是降低理解成本的手法。

## 3. 示范图：都有哪几类

| 类型 | 谁在用 | 长什么样 |
| --- | --- | --- |
| **字符集表** | Inter、JB Mono | 大字号 A–Z/a–z/数字/标点整块铺开；JB 分小节（Basic Latin / 连字 / 数字标点 / 希腊 / 西里尔） |
| **字重矩阵** | JB Mono | 黑底表格：100–800 × 正体/斜体 逐行排出字体全名，末尾一行"+ Variable font" |
| **字标图** | Cascadia | 纯黑大字三行："Cascadia Code / and Italic / & Cursive"，一行一个风格 |
| **技术对比图** | Inter | 两个巨大的 "XXX"，叠加 x-height 参考线，说明 Text 与 Display 的差别 |
| **语言样张** | Inter | 同一段话排 4 种语言（英/丹/德/捷），下面再放一行超大号句子看字距 |
| **特性/变体表** | Fira Code | 四栏表格 `Code | Default | Variant`，列出 cv01–cv30 / ss01–ss05 的替代字形 |
| **暗/亮双版本** | Iosevka | `images/weights.light.svg#gh-light-mode-only` + `weights.dark.svg#gh-dark-mode-only`，GitHub 按主题切换 |

尺寸与格式：Inter 首图 483 KB PNG、JB 用 `@2x` 命名、Iosevka 用**矢量 SVG**（3,950 张，
按需渲染）。我们在这一点上已经领先——样张、字重对照、三张海报、许可证封面全是 SVG 轮廓。

## 4. 我们的现状

```
88 个文件（不含 .git）    README: 458 行 / 4,045 词 / 19 节 / 1 张图
docs 24 文件 2.6 MB · fonts 12 文件 1.3 MB · sources 20 文件 507 KB · tools 21 文件 398 KB
```

已经比样本强的地方：

- **文档数字全部现场生成**（`tools/readme_status.py` 写字符集/文件用途/规划三节）——六个样本没有一个这么做
- **八道校验闸门** + 破坏性验证记录；样本里只有 CI 构建，没有等价物
- **逐字节可复现**构建，克隆即可复现
- **许可用字体本身呈现**，且逐词自检与 `LICENSE` 一致
- 三张风格不同的矢量海报 + 矢量样张

缺的（按样本共性看）：

1. 没有 CHANGELOG / FONTLOG
2. README 首屏是一张 1600×2788 的完整样张，**在 GitHub 首屏看不到重点**
3. 没有针对编辑器/终端的安装说明
4. README 用图与构建产物混在 `docs/`
5. 没有 Releases / 打包 / 包管理器分发
6. 没有 CODE_OF_CONDUCT、AUTHORS

## 5. 建议（按性价比排序）

### P0 — 做完就有明显提升

1. **加一张首屏图 `docs/hero.svg`（1200×630）**
   内容：字标 + 一行字重 + 一行字符集 + 3 个关键数字。这个尺寸同时就是 GitHub 社交预览图
   （Social preview 也是 1200×630），一张图两个用途。
   现状那张完整样张保留在下面"更多"处即可。

2. **README 结构前移用户视角**
   把"这是什么 / 长得怎样 / 怎么装"放在最前，"怎么构建 / 怎么校验"压到文末或用 `<details>` 折叠。
   工程细节值得保留，但不该挡在下载者面前。

3. **加 `CHANGELOG.md`**
   六样本唯一共有项。首条写 1.000：877 码位、三字重、类压缩 kerning、终端区块、debug 字体。

4. **清理仓库根目录**：删掉临时调试图（`_crop.png`、`_dbg_sp.png` 之类），
   `.gitignore` 加 `_*`，避免再混进来。

### P1 — 让仓库更像"产品"

5. **安装说明一节**：VS Code（`editor.fontFamily`）、JetBrains IDE、Windows Terminal、
   iTerm2、CSS `@font-face` + `font-display: swap`。表格形式，一屏看完。
6. **多语言样张**：我们覆盖 Latin Extended-A，就放波兰语/捷克语/土耳其语/冰岛语/立陶宛语/
   罗曼什语的短句各一行——比字符集表更能证明"这套字能排真实文本"。
7. **图片归位**：README 用图挪到 `docs/readme/`；`docs/` 只放产物。
8. **暗/亮双版本**：给首屏图和海报各出一版深色（Iosevka 的 `#gh-dark-mode-only` 技巧），
   GitHub 深色主题下不再是白底刺眼。

### P2 — 分发（较重，但决定"能不能被用起来"）

9. **GitHub Releases + `make dist`**：产出 `dataCerebrumDisplay-1.000.zip`
   （ttf / woff2 / LICENSE / NOTICE / README），样本全部靠 Releases 分发。
10. **npm 包**：最小实现 `package.json` + `index.css`（四个 `@font-face`），
    让 `npm i dataCerebrum-display` 可用。
11. **GitHub Pages**：我们的 `docs/` 已经是成品（specimen / license / 三张海报），
    只差 `pages.yml` 和一个 index。
12. **CODE_OF_CONDUCT.md**（Inter / JB / Cascadia 都有）与 `AUTHORS`。

### 明确不学

- **不拆成每字形一个源文件**（Inter 5,985 / Cascadia 41,161）：我们的整块数据表 diff 更可读，
  9 张表覆盖 877 码位。
- **不做 monorepo/lerna**（Plex 23,722 文件）：单一家族 + 一个 debug 伴随字体，不需要。
- **不加连字特性**（Fira Code / JB Mono 的核心）：显示字体没有连字需求，改了还会破坏代码语义。
- **不为了凑数把 Plex 那种"零图片、纯指向官网"的极简 README 当榜样**——
  我们的强项恰恰是证据齐全，只是需要把证据放到合适的位置。
