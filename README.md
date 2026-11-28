# dataCerebrum Display

A geometric ASCII display typeface, built from a single SVG glyph sheet into a
real TrueType font (TTF + WOFF2). Covers `U+0020`–`U+007E`.

Not ASCII art. The sheets under `sources/glyphs/` hold the vector glyphs, and
`tools/build_font.py` compiles them into outline font binaries you can install
into the OS, load in a browser, or feed to a subtitle renderer.

```text
CHARACTERS  U+0020 .. U+25FF     877 code points
FAMILY      dataCerebrum Display (+ " Display Debug")
WEIGHTS     Thin / Regular / Bold
FORMATS     TrueType (.ttf), WOFF2 (.woff2)
UNITS/EM    1000   cap 680   x-height 480
SPACING     proportional, optical side bearings + computed kerning
```

![Specimen](docs/specimen.svg)

Coverage today: Basic Latin, Latin-1 Supplement, Latin Extended-A, General
Punctuation, Currency Symbols, Letterlike Symbols and the terminal set (Arrows,
Box Drawing, Geometric Shapes) — 877 code points, including all of the Latin
accents a European text needs, and box-drawing that tiles on a fixed cell,
typographic quotes and dashes, the full assigned currency set (`€ £ ¥ ₹ ₽ ₿ ₺ ₴`
…), the invisible spacing/format characters, and the technical letterlike set (`™ ℃ № ™ ℂ ℊ ℓ № ⅓`-style symbols, double-struck
capitals, degree/ohm/angstrom signs). What comes next (Latin Extended-A, the
monospaced terminal set) and the codepoint-by-codepoint checklist live in
[TODO.md](TODO.md); `python tools/coverage.py` reports what the binaries
actually contain.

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

## Install / use

**Desktop** — double-click `fonts/dataCerebrumDisplay-Regular.ttf`, install, then
pick `dataCerebrum Display` in any application.

**Web** —

```css
@font-face {
  font-family: "dataCerebrum Display";
  src: url("fonts/dataCerebrumDisplay-Regular.woff2") format("woff2");
  font-display: block;
}
.title { font-family: "dataCerebrum Display", monospace; }
```

A full specimen page lives at `docs/specimen.html`.

## Repository layout

```text
sources/glyphs/*.svg             build input: glyph data sheets, one block per file
sources/controls/*.svg           invisible codepoints drawn as visible boxes (debug build only)
sources/design-sheets/*.svg      the original presentation sheets (reference only)
tools/import_sheet.py            presentation sheet -> data sheet
tools/build_font.py              sheets -> TTF + WOFF2 + fonts/metrics.json
tools/verify_font.py             structural / geometric / kerning verification
tools/specimen.py                renders docs/specimen.svg (vector), docs/specimen.html, docs/weights.svg
tools/readme_status.py           writes the generated character-set / font-file / roadmap sections
tools/license_page.py            typesets LICENSE as docs/license.html + docs/license-cover.svg
tools/probe_browser.py           proves the browser actually applies the kerning
tools/svgfont.py                 shared geometry: SVG parsing, matrices, outlines
tools/coverage.py                per-block coverage report (what is in the font today)
fonts/                           build output (committed, see "Reproducible builds")
                                 <family>-Thin/-Regular/-Bold.ttf + metrics-<weight>.json
docs/                            specimen, weight sheet, poster, comparison figures, verification report
docs/reference/<sheet>.png       browser render of each data sheet (verification oracle)
build_all.ps1                    one-shot Windows pipeline (build -> reference -> verify -> probe -> specimen)
Makefile                         portable equivalent of the non-browser steps
TODO.md                          charset roadmap: which blocks, which codepoints, what is next
```

## Rebuild and verify

```bash
pip install -r requirements.txt

make fonts      # python tools/build_font.py
make verify     # python tools/verify_font.py
make specimen   # python tools/specimen.py
make all        # all three
```

On Windows, `./build_all.ps1` also regenerates `docs/reference/*.png` with
headless Edge and runs the browser probe; it fails the whole run if any check
fails. `./build_all.ps1 -Svg path/to/new.svg` swaps the design source first.

## Adding a glyph

Glyph geometry lives in *data sheets* under `sources/glyphs/` — one file per Unicode
block, so diffs stay small. Sheets are merged at build time, and a codepoint that
appears in two sheets is a hard error.

1. Append a group to a sheet (or drop in a new `sources/glyphs/*.svg`):

   ```svg
   <g id="u2014" transform="translate(24, 24)">
     <path d="M 2,16.5 L 26,16.5 L 26,22.5 L 2,22.5 Z" />
   </g>
   ```

   Design coordinates: y grows downwards, baseline is `y=40`, cap height `6..40`.
   The group's `transform` is only where the glyph sits on the sheet and is ignored
   when building; anything outside a `uXXXX` group (grid lines, labels, a title) is
   ignored too.

   A glyph may be drawn as a **stroke** instead of a fill — `fill="none"` plus
   `stroke` / `stroke-width` / `stroke-linecap` / `stroke-linejoin` (the per sign `⅌`
   is). Strokes are converted to outlines at build time: the SVG defines the line
   unambiguously, so no guessing is involved, and open paths stay open. A stroked
   element with `stroke-dasharray` is treated as decoration and skipped, because a
   dashed outline carries no meaning for a glyph.

2. `make fonts` — coverage, `cmap`, advances, side bearings and kerning all follow the
   sheets. No codepoint is listed anywhere in the code.
3. `make verify` — the expected coverage is derived from the sheets, so a new glyph is
   verified the moment it exists. The browser cross-check (C1b/C2) needs a reference
   render: `./build_all.ps1` writes one per sheet into `docs/reference/`. Without one,
   those two checks skip the glyph and say so in the report instead of silently passing.
4. `make specimen` to refresh the figures.

Starting from a presentation sheet? `python tools/import_sheet.py in.svg
sources/glyphs/extra.svg` copies the geometry verbatim into a data sheet.

## How the conversion works

1. **Parse** — path data goes through `fontTools.svgLib.path` (arcs become cubics).
   The per-glyph `translate(...) scale(0.9)` in the sheet is layout, not design, so
   the matrix stack starts *inside* the glyph group: what we get is the author's
   design coordinates (baseline y=40, cap height 6..40).
2. **Map** — one place only: `x_font = (x_design − x_min)·S + lsb`,
   `y_font = (baseline − y_design)·S`, with `S = UPM/50 = 20`.
3. **Winding** — several paths per glyph are a union, but TrueType only has the
   nonzero rule. Contours are re-oriented by nesting depth (even = clockwise outer,
   odd = counter-clockwise hole) so `#` unions and `B` keeps its counters.
4. **Curves** — cubic → quadratic (`Cu2QuPen`, error ≤ 0.6 units), coordinates
   rounded the TrueType way.
5. **Spacing** — per-side optical bearings measured from how much ink each edge
   carries (flat stem 80, round ≈ 68, diagonal ≈ 47), then kerning computed from
   the actual nearest-ink distance. See below.
6. **Assemble** — `FontBuilder` writes `head/hhea/hmtx/maxp/cmap/name/OS-2/post/glyf`
   plus a `GPOS` `kern` feature (class-based, see below).

## Spacing and kerning

Uniform side bearings give every glyph pair the same ink gap (160 units), which
reads as "each letter in its own box" — worst on diagonals (`AV`, `WA`, `LT`) and
inside words like `minimum`.

- **Optical bearings**: a thin band at each side of the glyph reports how much of it
  is ink. Flat stem → full 80; round side → ~68; diagonal → ~47. Sides are
  independent (`L` is 80/49).
- **Kerning**: after bearings, the *nearest ink distance* is still larger than
  "left bearing + right bearing" — the extra white comes from edges receding.
  `kern = −0.30 × (extra)`, rounded to 5 units, capped at −60 per pair. Only
  typographic neighbours are considered — characters whose Unicode name starts with
  `LATIN`, plus the punctuation that sits next to them (`ª º µ` are included by
  hand because they behave like letters in running text). Judging by Unicode
  *category* instead would pair every technical symbol with the whole alphabet:
  the 80 Letterlike codepoints alone generated 2676 nonsense pairs like `"ℊ`.
  Anything under 15 units — 1.5% of the em, imperceptible —
  is dropped. `HH`/`nn`/`oo` need nothing and get nothing. That keeps the table at
  a few thousand pairs instead of tens of thousands.

- **Class compression**: with all of Latin Extended-A in, the model produces ~7500
  pairs, which is a lot of bytes for GPOS. Glyphs whose kern behaviour is identical
  across every partner within a tolerance are merged into classes, and the class
  value is the rounded mean of its members. Measured on the current binaries:

  | tolerance | classes (L×R) | GPOS | font | max error | spill |
  | --- | --- | --- | --- | --- | --- |
  | 4 | 130 × 113 | 31 KB | 82 KB | 0 | 0 |
  | 12 (default) | 91 × 79 | 16 KB | 67 KB | 10 units (1% em) | 0 |
  | 16 | 49 × 45 | 6 KB | 57 KB | 15 units | 6208 pairs |
  | pair by pair | — | 22 KB | 73 KB | 0 | 0 |

  Tolerance 12 is the last setting with **zero spill** (no pair the model left alone
  receives kerning); 16 halves the table again but hands ~9% of unmeasured pairs up
  to 20 units, which is a design change rather than a compression. The build refuses
  to ship anything whose worst error exceeds `KERN_CLASS_MAX_ERR`, and verification
  re-derives the model from the same geometry and then *shapes the binary with
  HarfBuzz* to confirm what the font actually applies.
- **One table**: `GPOS` only. A legacy `kern` table is written for small pair sets
  (old desktop software) and skipped once the pairs overflow its 16-bit length
  field — always the case since Latin Extended-A. `probe_browser.py` measures DOM
  width with and without kerning in Edge to prove the GPOS feature lands.

Other spacing models are one flag away:

```bash
python tools/build_font.py --bearings uniform --kern off   # plain uniform spacing
python tools/build_font.py --bearings optical --kern off   # bearings only
python tools/build_font.py --spacing mono --mono-cell 680  # monospaced
```

`docs/spacing-variants.png` shows the three proportional states side by side.

## Weights

`Regular` is the only master. `Thin` and `Bold` are **derived** by offsetting every
outline along its normal (uniform, since this is a monoline geometric face):

| weight | delta | stroke | usWeightClass |
| --- | --- | --- | --- |
| Thin | −0.5 design units | 4.6 → 3.6 | 300 |
| Regular | 0 (master) | 4.6 | 400 |
| Bold | +0.7 design units | 4.6 → 6.0 | 700 |

Per-glyph deltas are not hand-tuned; they are **clamped by geometry** so delicate
glyphs survive:

* a counter must keep a radius of ≥1.6 units, an island (ink inside a counter) must
  keep a ≥1.6-unit gap to its wall — otherwise the offset is reduced (10 glyphs shrink
  at Bold, e.g. `‰ © Å ¼`, with a floor of half the target so they still read as bold);
* when thinning, the ink's mean thickness must stay ≥1.6 units, so `¼ ¾` are not
  eroded into hairlines;
* the contour count must not change (a counter that vanishes or a stroke that splits
  means the offset went too far).

Every applied delta is written to `metrics-<weight>.json`, and verification recomputes
geometry from that same record — so build and verifier cannot drift apart. One honest
gap: the browser cross-check (C2) compares against a render of the *master* sheet, so
it is **skipped** for derived weights; C1/C1b still prove the compiled outline matches
the geometry that weight should have (0.66 units max deviation at Bold).

One glyph had to be redrawn for the weights to work: `¶` was a single contour with a
solid bowl and only 1.8 units between its stems — at Bold that closes to 0.4 and the
glyph reads as a blob. It is now a proper counter with 4.6-wide stems and a 4.6 slot
(19.5 → 13.6 units wide), in both the design sheet and the data sheet.

Because the offsets come out of boolean operations, the three weights are **separate
static families** rather than a variable font: interpolation needs point-compatible
outlines, which offsetting does not preserve.

## Invisible codepoints

Spaces and format controls have no outline, but they do have a width. 38 are encoded:

| group | codepoints | outline | advance |
| --- | --- | --- | --- |
| fixed-width spaces | U+2000–2006, 2009, 200A, 202F, 205F | none | `INVISIBLE_SPACES` (em fractions) |
| figure / punctuation space | U+2007, U+2008 | none | the advance of `0` / `.` — the meaning is "same width as" |
| zero-width controls | U+200B–200F, 202A–202E, 2060–2064, 2066–206F | none | 0, sharing one empty glyph |
| no-break space | U+00A0 | none | same as space |

Seven codepoints are deliberately **not** encoded: `U+2028` and `U+2029` are line and
paragraph separators (line-breaking semantics, not shapes), and `U+2065`, `U+20C1`–`U+20C4`
are unassigned — encoding those would squat on future standard space. Two independent
gates enforce it: `import_sheet --assigned-only` drops unassigned codepoints while
extracting (design sheets often draw placeholder marks for the empty slots), and
`UNENCODED` makes the build refuse them; verification fails if they ever show up in
the cmap.

The width table is the single source: it drives the text font's advances and the debug
build alike, and verification recomputes the expected values from it before comparing
against the binary — so "table changed, font not rebuilt" is caught
(`F: U+2003 advance=1000, expected 900`).

### The debug companion font

`dataCerebrum Display Debug` contains those 38 codepoints **drawn**: fixed spaces as
calipers spanning exactly their advance, controls as labelled boxes. It exists because
a codepoint cannot be both blank and visible — switch a run of text to this font and
you can see which invisible characters are actually there.

Its widths come from the same table, with one deliberate exception: the 25 zero-width
controls are given their inked width in the debug font, otherwise their boxes would
paint over the neighbouring characters. That exception is for display only — in the
text font they are 0.

## Terminal blocks

Arrows (U+2190–21FF), Box Drawing (U+2500–257F) and Geometric Shapes (U+25A0–25FF)
are drawn on one **32 × 40 design-unit cell** (a light line is 2.4 units, heavy 4.8,
horizontal strokes sit on the cell's midline at y=24 and vertical ones at x=16). They
are not spaced by the optical-bearing model — that model pushes ink toward the middle
of the glyph, and adjacent cells would stop meeting. Instead the whole range is
**cell-locked**: the advance is exactly `32 × design_scale` (640 units) in every
weight, and the outlines keep their absolute position in the cell.

Gate H enforces it: advance equals the cell everywhere, box-drawing ports (the ink
that reaches an edge) must sit on that edge's midline with per-stroke thickness in
range — which is what makes `┌┬┐├┼┤└┴┘` join seamlessly — and the three diagonals
`╱╲╳` must span the cell corner to corner. Five symbols are deliberately drawn wider
than the cell (`▬ ▭ ▰ ▱ ◯`, 34–39 units); they are standalone marks rather than
tiles, so verification reports them as a note instead of failing.

## Poster

`docs/poster.svg` is a promotional sheet set entirely in the typeface it advertises.
Its text is **outlines, not `<text>`**: `tools/poster_build.py` shapes each line with
HarfBuzz (so kerning applies), then writes every glyph as a path, which means the
file renders identically on a machine that has never seen the font. Numbers on it
(codepoints, kern pairs, block composition, cap/x-height) are read from
`fonts/metrics.json` at build time, so the poster cannot drift from the binaries.

`docs/poster-terminal.svg` is the second piece: a landscape "terminal edition" whose
frame, leaders and dividers are drawn with the font's own box-drawing characters —
it only lines up because of gate H.

`docs/poster-swiss.svg` is the third: white paper, black type, a 12-column grid and a
single red accent, in the International Typographic Style. All three are typeset from
`fonts/metrics.json` and regenerate with `make specimen`.

## Verification

`tools/verify_font.py` exits non-zero on any failure, so `build_all.ps1` cannot
produce an unverified artifact.

| check | what it proves | gate |
| --- | --- | --- |
| **S** rasterizer self-test | the verifier's own rasterizer is correct: known-area shapes, both fill rules | area within 1% |
| **A** structure | tables present, `cmap` equals the codepoints found in `sources/glyphs` plus the synthesized space, every glyph has outlines, `hmtx.lsb == glyf.xMin` | exact |
| **B** mapping | bounding box read back from the compiled binary equals design bbox × scale + that glyph's `lsb` | ±2 units |
| **C1** outlines | glyph outlines vs the source SVG, converted back to font units — discrete Hausdorff distance | ≤2 units (0.2% of em) |
| **C1b** coverage | same pixel grid coverage + ink area against the source geometry (catches filled counters, reversed contours) | IoU ≥0.95, area ≤2% |
| **C2** independent renderer | overlap with Edge's rendering of the original SVG, tolerant of sub-pixel phase | ≥0.85 |
| **D** round trip | FreeType renders the whole ASCII range, space is blank, WOFF2 matches TTF | exact |
| **E** kerning | `kern` and `GPOS` agree pair-for-pair; tightened pairs keep ≥40 units clearance; HarfBuzz width equals `advance + kern` prediction | as stated |

Latest output: `docs/verify-report.txt`. Per-glyph comparison:
`docs/compare.png` (browser render | our outlines | diff).

The **S** check exists because a broken rasterizer makes B/C pass silently. During
development it failed first (off-by-one winding index inverted inside/outside), and
C1 later caught a real bug: TrueType's implicit on-curve midpoints in multi-point
`qCurveTo` were dropped, giving 5-unit outline error.

## Reproducible builds

`tools/build_font.py` pins `SOURCE_DATE_EPOCH` (2026-01-01T00:00:00Z), so the same
source produces byte-identical binaries. CI rebuilds and runs
`git diff --exit-code fonts/` to prove the committed fonts really come from the
committed sources. Override with your own `SOURCE_DATE_EPOCH` if you prefer a
different timestamp.

## Compatibility

The same artifact was loaded through four independent stacks:

- **FreeType** (Pillow): renders the full ASCII range, no blank glyphs.
- **HarfBuzz** (Pillow's Raqm backend; also Chrome/Firefox/Android): shaped width
  matches the `advance + kern` prediction exactly.
- **DirectWrite / Skia** (Edge loading `docs/specimen.html` over WOFF2): charset,
  paragraph and size ladder all come from this font, no system fallback.
- **GDI+** (`System.Drawing.PrivateFontCollection`): family registers as
  `dataCerebrum Display`, `MeasureString` and `DrawString` work.

## Known limitations

- **ASCII only.** No `·`, `—`, `“”`. Anything outside `U+0020`–`U+007E` falls back
  to a system font.
- **Kerning is written pair by pair** (~7000 pairs now that Latin Extended-A is in,
  `GPOS` PairPos format 1), not
  class-based; the binaries are larger than a kern-less build. No RTL, vertical or
  contextual positioning.
- **Optical bearings are measured, not eyed.** They are consistent and geometric,
  but no substitute for a type designer's per-glyph judgment. That is what
  `docs/spacing-variants.png` is for.
- **No hinting.** Anti-aliasing only; below ~11 px it goes soft.
- **Weights are derived, not drawn.** Logical for a monoline geometric face, but no
  optical compensation for junctions or stroke contrast. A variable font would need
  two compatible masters, so the three styles ship as static files.

## License

The license is also presented in the typeface it covers: `docs/license.html` sets the
full text in dataCerebrum Display (real text — selectable, searchable, readable by
screen readers, with a generated table of contents and print styles), and
`docs/license-cover.svg` is an outlined cover sheet. Both are generated from
`LICENSE` by `tools/license_page.py`, so the presented text cannot drift from the
binding file.

Licensed under the **font.netSince.com Project Public License (fnSPPL) Version 1**.
Copyright (c) 2026 AIXIAOJI, ROKO, Yang borui, netSince.com.

- Full text: [`LICENSE`](LICENSE) and <https://licenses.netsince.com/fnSPPL-1.0>
- Attribution: [`NOTICE`](NOTICE)
- `dataCerebrum Display` is a **Reserved Font Name** (fnSPPL §3.7(d)): modified
  versions must pick a clearly different name.
- Practical obligations worth knowing before you ship:
  - Source form distributes under fnSPPL and must stay buildable (§3.2).
  - Font binaries must make the license text and copyright notice reachable to end
    users without network access (§3.3.2). The font therefore carries the copyright
    notice and the license location in `name` ID 13, the URL in ID 14, and every
    release ships `LICENSE` — a full 23 KB license text does not fit in the name
    table's 16-bit string offsets (it overflows at ~70 KB of encoded records), so
    §3.3.2(c)'s "plainly named file in the same archive" is what satisfies the rest.
  - Serving the font as a web font counts as Distribution (§3.9), so the same
    notice duty applies to the site doing it.
  - Any change to any file makes your work a Modified Version, and a public release
    of its source form licenses your whole work under fnSPPL (§3.6).

This is a project-specific license, not an OSI- or FSF-recognized one; GitHub will
not label the repository with a standard license badge. That is a policy choice,
not an oversight.

## Credits

- Glyph designs: `dataCerebrum` (`sources/design-sheets/`)
- Build pipeline and verification: netSince.com
