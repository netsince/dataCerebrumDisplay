<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg">
  <img alt="dataCerebrum Display — a geometric display typeface shown in Thin, Regular and Bold" src="docs/readme/hero.svg" width="100%">
</picture>

# dataCerebrum Display

A geometric display typeface for **code signage, terminal banners, titles and
interface copy**. Three weights from a single master, 877 codepoints across nine
Unicode blocks, TrueType and WOFF2.

[![build](https://img.shields.io/github/actions/workflow/status/netsince/dataCerebrumDisplay/ci.yml?branch=main&label=build)](.github/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/netsince/dataCerebrumDisplay?label=release)](https://github.com/netsince/dataCerebrumDisplay/releases)
[![license](https://img.shields.io/badge/license-fnSPPL%201.0-E8382A)](LICENSE)

| | |
| --- | --- |
| **Family** | `dataCerebrum Display` — plus `dataCerebrum Display Debug` |
| **Weights** | Thin 300 · Regular 400 · Bold 700 |
| **Coverage** | 877 codepoints, `U+0020–U+25FF`, nine blocks |
| **Formats** | TrueType (`.ttf`), WOFF2 (`.woff2`) |
| **Spacing** | optical side bearings · kerning compressed into GPOS classes |
| **License** | fnSPPL 1.0 — use, modify and redistribute; keep the notices, and the name is reserved |

Every image in this repository is set in outline paths from the shipped binaries, so
the documentation cannot show a glyph the font does not have.

## Install

**Desktop** — download the zip from [Releases](https://github.com/netsince/dataCerebrumDisplay/releases),
install `dataCerebrumDisplay-Regular.ttf` (and `-Thin` / `-Bold` if you want them), then
pick the family `dataCerebrum Display` in any application.

**Web** — copy `fonts/*.woff2` and paste [`css/font-face.css`](fonts) from the release zip:

```css
@font-face {
  font-family: "dataCerebrum Display";
  src: url("dataCerebrumDisplay-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: block;      /* a display face should not swap mid-flash */
}
h1 { font-family: "dataCerebrum Display", ui-monospace, monospace; }
```

**Editors and terminals** — pick the family by name; nothing else to configure.

| Where | Setting |
| --- | --- |
| VS Code | `"editor.fontFamily": "dataCerebrum Display"` |
| JetBrains IDEs | Settings → Editor → Font → `dataCerebrum Display` |
| Windows Terminal | `"font": { "face": "dataCerebrum Display" }` |
| iTerm2 | Profiles → Text → Font → `dataCerebrum Display` |
| CSS only | `font-family: "dataCerebrum Display", monospace` |

The face is proportional — it is a display face, not a monospace. Box drawing, arrows
and geometric shapes sit on a fixed 640-unit cell, so terminal art and tables still
line up; Latin text is spaced optically.

<!-- status:begin -->

## Character sets

Coverage is measured against **assigned** codepoints — unassigned slots are not a gap in the work, they are empty in Unicode. Figures below are generated from `fonts/metrics.json`; run `python tools/coverage.py` to reproduce them.

| Block | Range | Assigned | Covered | Status |
| --- | --- | --- | --- | --- |
| Basic Latin | `U+0020–U+007E` | 95 | 95 | delivered |
| Latin-1 Supplement | `U+00A0–U+00FF` | 96 | 96 | delivered |
| Latin Extended-A | `U+0100–U+017F` | 128 | 128 | delivered |
| General Punctuation | `U+2000–U+206F` · 1 unassigned | 111 | 109 | delivered · 2 assigned but not encoded |
| Currency Symbols | `U+20A0–U+20CF` · 15 unassigned | 33 | 33 | delivered |
| Letterlike Symbols | `U+2100–U+214F` | 80 | 80 | delivered |
| Arrows | `U+2190–U+21FF` | 112 | 112 | delivered |
| Box Drawing | `U+2500–U+257F` | 128 | 128 | delivered |
| Block Elements | `U+2580–U+259F` | 32 | 0 | planned |
| Geometric Shapes | `U+25A0–U+25FF` | 96 | 96 | delivered |
| Greek and Coptic | `U+0370–U+03FF` · 9 unassigned | 135 | 0 | out of scope |
| Cyrillic | `U+0400–U+04FF` | 256 | 0 | out of scope |
| **Total (delivered blocks)** | — | 879 | 877 | |

Beyond the block table: **38** invisible codepoints (spaces and format controls) are encoded without outlines, **1** codepoint is an alias (no-break space → space), and **7** codepoints are deliberately not encoded — U+2028/U+2029 are line/paragraph separators and U+2065, U+20C1–U+20C4 are unassigned.

## Font files

Every file below is built from the same sheets; sizes and counts are read from the binaries themselves.

| File | Family / style | Codepoints | Glyphs | Size | What it is for |
| --- | --- | --- | --- | --- | --- |
| `dataCerebrumDisplay-Bold.ttf` | dataCerebrum Display Bold (700) | 877 | 852 | 87.4 KB | Bold (700), derived by a +0.7 design-unit outline offset |
| `dataCerebrumDisplay-Bold.woff2` | — | — | — | 25.0 KB | the same font for the web (WOFF2); ships next to every weight |
| `dataCerebrumDisplay-Regular.ttf` | dataCerebrum Display Regular (400) | 877 | 852 | 90.0 KB | the master. All other weights are derived from this file, and every spacing figure in this README comes from its metrics |
| `dataCerebrumDisplay-Regular.woff2` | — | — | — | 24.5 KB | the same font for the web (WOFF2); ships next to every weight |
| `dataCerebrumDisplay-Thin.ttf` | dataCerebrum Display Thin (300) | 877 | 852 | 85.4 KB | Thin (300), derived from the master by a −0.5 design-unit outline offset |
| `dataCerebrumDisplay-Thin.woff2` | — | — | — | 25.0 KB | the same font for the web (WOFF2); ships next to every weight |
| `dataCerebrumDisplayDebug-Regular.ttf` | dataCerebrum Display Debug Regular (400) | 38 | 38 | 6.0 KB | Debug companion. Contains only the 38 invisible codepoints, drawn as calipers and boxes so you can see them; switch a run of text to this family to inspect a document's invisible characters. Not for setting text |
| `dataCerebrumDisplayDebug-Regular.woff2` | — | — | — | 2.2 KB | the same font for the web (WOFF2); ships next to every weight |

`fonts/metrics*.json` are not fonts: they are the build manifests (per-glyph metrics, kerning classes, source hashes) that verification and the posters read from.

## Roadmap

What is done, what is next and what is deliberately out of scope. The codepoint-by-codepoint checklist lives in [TODO.md](TODO.md).

| Item | Status | Notes |
| --- | --- | --- |
| Latin, punctuation, currency, letterlike, terminal blocks | done | 877 codepoints in 9 blocks, three weights plus the debug family |
| Block Elements `U+2580–259F` | next | 32 codepoints — `█ ▓ ▒ ░` and the eighth-block bars; the last terminal block. Needs the same cell lock as Box Drawing |
| Class-based kerning | done | 7501 pairs compressed into the GPOS class table |
| Variable font (`wght`) | next | needs two point-compatible masters; derived outlines are not, so the three weights ship as static files |
| Greek / Cyrillic | out of scope | changes the design brief, not the coverage |
| CJK / Hangul / Emoji | out of scope | tens of thousands of glyphs |

<!-- status:end -->

## Gallery

| | |
| --- | --- |
| [Type specimen](docs/specimen.svg) | 877 glyphs by block, plus weights, sizes and metrics |
| [Weight sheet](docs/weights.svg) | Thin / Regular / Bold side by side |
| [Swiss poster](docs/poster-swiss.svg) | white paper, 12-column grid, one red accent |
| [Terminal poster](docs/poster-terminal.svg) | framed with the font's own box-drawing characters |
| [Specimen poster](docs/poster.svg) | dark A-series sheet with a metric diagram |
| [Engraved plate](docs/poster-plate.jpg) | the wordmark milled into brushed aluminium — rendered offline, no 3D software |
| [License as a document](docs/license.html) | fnSPPL 1.0, typeset in the font it covers |

<details>
<summary><b>How the conversion works</b></summary>

SVG glyph sheets go in, TrueType goes out. Nothing is hand-tuned in the binary: every
number in `fonts/metrics.json` is measured from the outlines that the sheets produce.

1. **Parse** — `<g id="uXXXX">` groups are collected with their transform stack.
   `<use>`/`<defs>` are resolved (composite letters are assembled from components),
   `<path fill-rule="evenodd">` keeps its rule, and stroked paths are converted to
   outlines with the width, joins, caps and dash arrays the sheet specifies.
2. **Resolve** — each glyph's paths are unioned into one region, so overlapping paths
   cannot leave internal edges behind.
3. **Scale** — one affine maps design space to font units:
   `x = (x − x_min)·S + lsb`, `y = (baseline − y)·S`, with `S = UPM / 50 = 20`.
4. **Direction** — TrueType only has the non-zero fill rule, so contour direction is
   normalized by nesting depth: even depth clockwise, odd depth counter-clockwise.
5. **Curves** — cubics become quadratics with `Cu2QuPen` (max error 0.6 units).
6. **Spacing** — a thin band at each side reports how much of it is ink: flat stem 80,
   round side ≈ 68, diagonal ≈ 47 units. Then kerning measures the actual nearest ink
   distance and takes back 30% of the surplus, rounded to 5 units and capped at −60.
7. **Assemble** — `FontBuilder` writes the tables, plus a GPOS `kern` feature.

</details>

<details>
<summary><b>Weights: one master, two derived</b></summary>

`Regular` is the only master. `Thin` (−0.5 design units) and `Bold` (+0.7) are produced
by offsetting every outline along its normal — the design is monoline, so a uniform
offset keeps its language.

Per-glyph offsets are not hand-tuned; they are clamped by geometry so delicate glyphs
survive: counters keep a radius of at least 1.6 units, an island keeps a 1.6-unit gap to
its wall, and the ink's mean thickness stays above 1.6 units when thinning. The build
refuses to ship anything whose worst error exceeds the stated bound.

Terminal blocks are excluded from the offset entirely: they already encode weight as
light/heavy pairs, and they must stay on the same cell in all three weights.

Because the offsets come out of boolean operations, the weights are separate static
files rather than a variable font — interpolation needs point-compatible outlines, which
offsetting does not preserve.

</details>

<details>
<summary><b>Invisible codepoints and the debug companion</b></summary>

Spaces and format controls have no outline, but they do have a width, so they are
encoded as empty glyphs carrying a declared advance: 13 fixed-width spaces, 25
zero-width controls (sharing one empty glyph) and the no-break space as an alias of
`space`. The single source for those widths is a table in `tools/build_font.py`;
verification recomputes them from it and compares against the binary.

`dataCerebrum Display Debug` contains those 38 codepoints **drawn** — calipers spanning
exactly their advance, labelled boxes for the controls. Switch a run of text to it and
you can see which invisible characters are actually there. A codepoint cannot be both
blank and visible, which is exactly why it is a second font.

Seven codepoints are deliberately **not** encoded: `U+2028`/`U+2029` are line and
paragraph separators, and `U+2065`, `U+20C1`–`U+20C4` are unassigned. Encoding those
would squat on future standard space.

</details>

<details>
<summary><b>Terminal blocks</b></summary>

Arrows, Box Drawing and Geometric Shapes are drawn on one **32 × 40 design-unit cell**
(light line 2.4 units, heavy 4.8; horizontals on the midline at y=24, verticals at x=16).
Those codepoints are cell-locked: the advance is exactly `32 × design_scale` = 640 units
in every weight, and the outlines keep their absolute position in the cell — the optical
bearing model would push ink toward the middle and adjacent cells would stop meeting.

Gate H checks the grid rather than pixels: advance equals the cell everywhere, the ink
that reaches an edge sits on that edge's midline with per-stroke thickness in range
(which is what makes corners and T-junctions join), and the three diagonals cover at
least 85% of the cell.

</details>

<details>
<summary><b>Verification and reproducible builds</b></summary>

Ten gates, run per weight: rasterizer self-check, structure, metric mapping, outline
deviation against the source, coverage IoU against a **browser render of the design
sheet**, round-trip regression, kerning actually applied (measured with HarfBuzz),
invisible-codepoint widths, canonical-equivalence shapes, and terminal grid alignment.
The expected coverage is derived from the source sheets, so a new glyph is verified the
moment it exists.

Builds are byte-reproducible: `SOURCE_DATE_EPOCH` is pinned, and CI runs
`git diff --exit-code fonts/` after rebuilding, so a hand-edited binary or a generator
that drifted fails the build.

```bash
make fonts verify        # build all weights + debug, then verify
./build_all.ps1          # full pipeline: reference renders, browser probe, docs
```

</details>

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) — adding a glyph, re-importing a design sheet,
and what the license requires of derived fonts. Issues and pull requests have templates;
a glyph report is easiest to act on with the codepoint and a screenshot at the size you
saw it.

## License

Released under the **font.netSince.com Project Public License 1.0** — an official
derivative license of nSPPL written for Font Software. In short: use it, study it,
modify it, redistribute it, keep the license and copyright notices with every copy, and
the name **dataCerebrum Display** stays reserved to the copyright holders.

The license is also presented in the typeface it covers: [`docs/license.html`](docs/license.html)
sets the full text in dataCerebrum Display, with a generated table of contents and print
styles. It is generated from `LICENSE` and checked word for word against it, so the
presented text cannot drift from the binding file.

## Credits

- Glyph designs: `dataCerebrum`
- Copyright © 2026 AIXIAOJI, ROKO, Yang borui, netSince.com
- Built with [fontTools](https://github.com/fonttools/fonttools),
  [skia-pathops](https://github.com/fonttools/skia-pathops) and
  [HarfBuzz](https://github.com/harfbuzz/harfbuzz); every figure in `docs/` is generated
  from the binaries.
