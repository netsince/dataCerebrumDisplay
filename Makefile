# Portable build entry points. The browser-dependent steps live in build_all.ps1.
#
#   make fonts      build Thin/Regular/Bold (ttf + woff2 + metrics-<weight>.json)
#   make import     extract a data sheet from sources/design-sheets/basic-latin.svg
#   make verify     run the verification suite for all three weights
#   make specimen   render docs/specimen.svg, specimen.html, weights.svg, posters,
#                   and refresh the generated status sections in both READMEs
#   make coverage   report coverage per Unicode block
#   make dist       package the release zip into dist/
#   make all        fonts + verify + specimen
#   make clean      drop Python caches

PY ?= python3

.PHONY: all fonts import verify specimen coverage dist clean

all: fonts verify specimen

weights := regular bold thin
targets := text/regular text/bold text/thin debug/regular

fonts:
	@for w in $(weights); do $(PY) tools/build_font.py --weight $$w || exit 1; done
	@$(PY) tools/build_font.py --profile debug

import:
	$(PY) tools/import_sheet.py

verify:
	@for t in $(targets); do \
	  $(PY) tools/verify_font.py --profile $${t%/*} --weight $${t#*/} || exit 1; \
	done

specimen:
	$(PY) tools/specimen.py
	$(PY) tools/poster_build.py
	$(PY) tools/poster_terminal.py
	$(PY) tools/poster_swiss.py
	$(PY) tools/readme_status.py
	$(PY) tools/license_page.py
	$(PY) tools/hero.py
	$(PY) tools/sync_site_fonts.py
	$(PY) tools/poster_plate.py

coverage:
	$(PY) tools/coverage.py

dist:
	$(PY) tools/make_dist.py --version 1.000

clean:
	$(PY) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('tools/__pycache__', '__pycache__', '_probe')]"
