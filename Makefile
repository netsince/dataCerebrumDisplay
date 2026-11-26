# Portable build entry points. The browser-dependent steps live in build_all.ps1.
#
#   make fonts      build fonts/*.ttf, *.woff2, metrics.json from sources/font.svg
#   make verify     run the verification suite (needs docs/reference-sheet.png)
#   make specimen   render docs/specimen.png and docs/specimen.html
#   make all        fonts + verify + specimen
#   make clean      drop Python caches

PY ?= python3

.PHONY: all fonts verify specimen clean

all: fonts verify specimen

fonts:
	$(PY) tools/build_font.py

verify:
	$(PY) tools/verify_font.py

specimen:
	$(PY) tools/specimen.py

clean:
	$(PY) -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ('tools/__pycache__', '__pycache__', '_probe')]"
