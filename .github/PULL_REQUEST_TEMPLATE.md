## What this changes

<!-- One paragraph. If it is a glyph, name the codepoint. -->

## Checklist

- [ ] `python tools/build_font.py --weight {regular,bold,thin}` and `--profile debug`
      all ran, and `git status fonts/` shows only the artifacts I meant to change.
- [ ] `python tools/verify_font.py --weight {regular,bold,thin}` and
      `--profile debug` all pass (eight gates).
- [ ] If a sheet changed: the design sheet under `sources/design-sheets/` and the data
      sheet under `sources/glyphs/` were both updated, so re-importing reproduces it.
- [ ] If a block was added: `python tools/coverage.py` reflects it, and the roadmap in
      README.md was regenerated with `python tools/readme_status.py`.
- [ ] If docs or artifacts changed: `python tools/specimen.py` was re-run.

## Notes for the reviewer

<!-- Anything you are unsure about: weight clamping, spacing, kerning, the design
     intent behind a glyph. Say it here rather than leaving it for review comments. -->
