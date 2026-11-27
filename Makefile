# Portable build entry points. The browser-dependent steps live in build_all.ps1.
#
#   make fonts      build Thin/Regular/Bold (ttf + woff2 + metrics-<weight>.json)
#   make import     extract a data sheet from sources/design-sheets/basic-latin.svg
#   make verify     run the verification suite for all three weights
#   make specimen   render docs/specimen.png and docs/specimen.html
#   make coverage   report coverage per Unicode block
#   make all        fonts + verify + specimen
#   make clean      drop Python caches

PY ?= python3

.PHONY: all fonts import verify specimen coverage clean

all: fonts verify specimen

weights := regular bold thin

fonts:
	@for w in $(weights); do $(PY) tools/build_font.py --weight $$w || exit 1; done

import:
	$(PY) tools/import_sheet.py

verify:
	@for w in $(weights); do $(PY) tools/verify_font.py --weight $$w || exit 1; done

specimen:
	$(PY) tools/specimen.py

coverage:
	$(PY) tools/coverage.py

clean:
	$(PY) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('tools/__pycache__', '__pycache__', '_probe')]"
