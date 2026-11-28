# Changelog

All notable changes to dataCerebrum Display are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
`MAJOR.MINOR` version numbers: a major bump changes the design space or the family
contract, a minor bump only adds codepoints or fixes outlines.

## [1.000] — 2026-11-28

First release. One master (Regular) and two derived weights, plus a companion debug
font for invisible codepoints.

### Coverage

- **877 codepoints** in nine blocks: Basic Latin, Latin-1 Supplement, Latin
  Extended-A, General Punctuation, Currency Symbols, Letterlike Symbols, Arrows, Box
  Drawing, Geometric Shapes.
- **38 invisible codepoints** encoded without outlines: 13 fixed-width spaces,
  25 zero-width format controls, plus the no-break space as an alias of `space`.
- Seven codepoints are deliberately **not** encoded: `U+2028`/`U+2029` (line and
  paragraph separators) and `U+2065`, `U+20C1`–`U+20C4` (unassigned).

### Weights

- **Thin (300)** and **Bold (700)** derived from the Regular master by a uniform
  outline offset of −0.5 / +0.7 design units. Per-glyph deltas are clamped by geometry
  (counter radius, island gap, ink thickness) so delicate glyphs keep their counters.
- Terminal blocks (arrows, box drawing, geometric shapes) are excluded from the weight
  offset: they already encode weight as light/heavy pairs, and they must stay on the
  640-unit cell in every weight.

### Spacing

- Optical side bearings derived from per-edge ink coverage (flat 80, round ≈68,
  diagonal ≈47 units).
- Kerning computed from measured nearest-ink distance, then **compressed into GPOS
  classes**: 7,501 pairs → 1,669 class pairs, 22 KB → 16 KB of GPOS, max error 10
  units (1% of the em), no spill into pairs the model left alone.

### Tooling

- Reproducible builds (`SOURCE_DATE_EPOCH`), verified byte-identical in CI.
- Eight verification gates: rasterizer self-check, structure, metrics mapping, outline
  deviation, coverage IoU against a browser render, round-trip regression, kerning
  applied by HarfBuzz, invisible-codepoint widths, canonical-equivalence shapes, and
  terminal grid alignment.
- Documentation figures are generated from the binaries: character-set status, font
  file table and roadmap are written into the READMEs by `tools/readme_status.py`.

### Fixed during development

- `¶` redrawn: the original was one contour with a solid bowl and 1.8-unit stem gap,
  which read as a blob at every weight.
- Kerning re-scoped by Unicode *name* (`LATIN …`) instead of category, so symbol blocks
  stay inert (the 80 letterlike codepoints alone had produced 2,676 nonsense pairs).
- Canonical equivalence derived from NFD, so `Å`/ANGSTROM and `K`/KELVIN cannot drift
  apart across weights.
- Dashed strokes are treated as geometry (the dotted circle `◌` is dashes), and open
  paths stay open when converted to outlines.
