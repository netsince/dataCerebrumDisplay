# Contributing

Thanks for taking a look. This repository is small on purpose: one design source,
a handful of scripts, and a verification suite that refuses to let a breakage
through.

## Get set up

```bash
git clone <this repo>
cd dc-display-font
pip install -r requirements.txt
make all          # build, verify, render the specimen
```

Windows equivalent: `./build_all.ps1` (adds the headless-Edge reference render and
the browser kerning probe).

## Where things live

What is planned (and which codepoints are still missing) is in [TODO.md](TODO.md);
`python tools/coverage.py` says what the current binaries actually cover.

| you want to change | edit | then |
| --- | --- | --- |
| glyph outlines | `sources/glyphs/*.svg` (data sheets) | `make fonts` |
| extracting glyphs from a presentation sheet | `tools/import_sheet.py` | `make import` |
| the SVG → font mapping | `tools/build_font.py`, `tools/svgfont.py` | `make all` |
| side bearings / kerning | `KERN_*`, `--bearings`, `--kern` in `tools/build_font.py` | `make all` |
| what "verified" means | `tools/verify_font.py` | `make verify` |
| specimen layout | `tools/specimen.py` | `make specimen` |

## Rules of the house

- **Never hand-edit `fonts/` or `fonts/metrics.json`.** They are generated. Change the
  source or the generator, then rebuild. CI rebuilds and runs
  `git diff --exit-code fonts/`; a hand-edited binary fails the build.
- **Commit the regenerated artifacts** (`fonts/`, `docs/specimen.svg`, the posters etc.) in the
  same commit as the source change. Reviewers read the diff of the font, not just code.
- **A verification gate may only be loosened with evidence.** If a threshold moves,
  the commit message should say which measurement justified it. Adding a *stricter*
  check is always welcome.
- **No new dependency without a reason.** The build currently needs fontTools,
  Brotli, NumPy, SciPy and Pillow. Font binaries have no runtime dependencies and
  should stay that way.

## Pull requests

1. One logical change per PR; keep the build green (`make all`).
2. Mention the numbers that changed: outline deviation, kerning pair count, minimum
   clearance, file sizes.
3. If it affects spacing or a glyph, attach a before/after image rendered from the
   font (not from the SVG).

## License of contributions

The project is licensed under the font.netSince.com Project Public License (fnSPPL)
Version 1 — see `LICENSE`. By submitting a Contribution you agree it is licensed
under those terms (§1.8, §2.1).

Two consequences worth knowing before you open a PR:

- Any change to any file makes your work a *Modified Version* (§1.7), and a public
  release of its source form brings your whole work under fnSPPL (§3.6(b)).
- `dataCerebrum Display` is a Reserved Font Name (§3.7(d)). Do not use it, or a
  confusingly similar name, as the primary identifier of a modified build.
