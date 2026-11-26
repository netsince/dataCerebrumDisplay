# Portable build entry points. The browser-dependent steps live in build_all.ps1.
#
#   make fonts      build fonts/*.ttf, *.woff2, metrics.json from sources/glyphs
#   make import     extract a data sheet from sources/design-sheet.svg
#   make verify     run the verification suite (needs docs/reference/*.png)
#   make specimen   render docs/specimen.png and docs/specimen.html
#   make coverage   report coverage per Unicode block
#   make all        fonts + verify + specimen
#   make clean      drop Python caches

PY ?= python3

.PHONY: all fonts import verify specimen coverage clean

all: fonts verify specimen

fonts:
	$(PY) tools/build_font.py

import:
	$(PY) tools/import_sheet.py

verify:
	$(PY) tools/verify_font.py

specimen:
	$(PY) tools/specimen.py

coverage:
	$(PY) tools/coverage.py

clean:
	$(PY) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('tools/__pycache__', '__pycache__', '_probe')]"
