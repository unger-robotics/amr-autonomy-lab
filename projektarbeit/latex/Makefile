# =============================================================================
#  Makefile – amr LaTeX-Projekt
# =============================================================================
#  Verwendung:
#    make            → PDF erzeugen (3× xelatex für Verweise und Inhaltsverzeichnis)
#    make once       → 1× xelatex (Schnelldurchlauf)
#    make clean      → Hilfsdateien löschen
#    make distclean  → alles außer Quellen löschen
#    make watch      → kontinuierlich bauen (benötigt latexmk)
#    make check      → Warnungen/Fehler anzeigen
#    make druckfassung → Geprüfte PDF für die Projektseite übernehmen
#    make wc         → Wörter zählen (benötigt texcount)
# =============================================================================

# -------------------------  Konfiguration  -----------------------------------
MAIN     := main
TEX      := xelatex
TEXFLAGS := -interaction=nonstopmode -halt-on-error -file-line-error
BIBTOOL  := bibtex
LATEXMK  := latexmk

# Quelldateien (für Abhängigkeitserkennung)
CLS      := amr.cls
# Pfade angepasst: Sucht nun im Hauptverzeichnis nach kap*.tex
SOURCES  := $(MAIN).tex $(CLS) $(wildcard kap*.tex) $(wildcard bilder/*.pdf)

# Das Layout bleibt mit TeX Live auch ohne lokalen Vorlagenordner baubar.
AMR_NOTES_DIR ?= $(firstword $(wildcard ../../../../../latex/schreiben_md_pdf_github/latex ../../../schreiben_md_pdf/latex))
ifneq ($(strip $(AMR_NOTES_DIR)),)
export TEXINPUTS := .:$(abspath $(AMR_NOTES_DIR)):$(abspath $(AMR_NOTES_DIR))/fonts:$(TEXINPUTS):
export TTFONTS := $(abspath $(AMR_NOTES_DIR))/fonts:$(TTFONTS):
export OPENTYPEFONTS := $(abspath $(AMR_NOTES_DIR))/fonts:$(OPENTYPEFONTS):
STYLE_FILES := $(wildcard $(AMR_NOTES_DIR)/fonts/*.*tf $(AMR_NOTES_DIR)/*-klein.pdf)
endif
TITLE := out/amr.pdf
PHOTO := ../../hardware/media/amr-seitenansicht_web.png
SOURCES += $(TITLE) $(PHOTO) $(STYLE_FILES) Makefile

# -------------------------  Standardziel  ------------------------------------
.PHONY: all once clean distclean watch check druckfassung wc help

all: $(MAIN).pdf

# Aus derselben SVG-Zeichnung wie in der README. Die Vektoren bleiben erhalten.
$(TITLE): ../../docs/assets/amr-schema.svg titelbild.css
	@mkdir -p $(@D)
	rsvg-convert --stylesheet=titelbild.css --background-color='#0b131e' --format=pdf --output=$@ $<

# -------------------------  PDF erzeugen  ------------------------------------
$(MAIN).pdf: $(SOURCES)
	@echo "=== 1. Durchlauf ==="
	$(TEX) $(TEXFLAGS) $(MAIN).tex
	@echo "=== 2. Durchlauf (Verweise) ==="
	$(TEX) $(TEXFLAGS) $(MAIN).tex
	@echo "=== 3. Durchlauf (Seitenzahlen nach Aufbau des Inhaltsverzeichnisses) ==="
	$(TEX) $(TEXFLAGS) $(MAIN).tex
	@echo "=== Fertig: $@ ==="

# Schnelldurchlauf (1×, ohne Verweise)
once: $(TITLE) $(PHOTO)
	$(TEX) $(TEXFLAGS) $(MAIN).tex

# -------------------------  Mit BibTeX  --------------------------------------
# Falls BibTeX statt \begin{thebibliography} verwendet wird:
# bib: $(SOURCES)
# 	$(TEX) $(TEXFLAGS) $(MAIN).tex
# 	$(BIBTOOL) $(MAIN)
# 	$(TEX) $(TEXFLAGS) $(MAIN).tex
# 	$(TEX) $(TEXFLAGS) $(MAIN).tex

# -------------------------  Kontinuierlich bauen  ----------------------------
watch: $(TITLE) $(PHOTO)
	$(LATEXMK) -xelatex -pvc -interaction=nonstopmode $(MAIN).tex

# -------------------------  Prüfungen  ---------------------------------------
check: $(MAIN).pdf
	@test -f $(MAIN).log || $(MAKE) -B all
	@echo "=== Warnungen ==="
	@grep -i "warning:" $(MAIN).log || echo "(keine)"
	@echo ""
	@echo "=== Underfull/Overfull Boxes ==="
	@grep -c "Overfull" $(MAIN).log || true
	@grep -c "Underfull" $(MAIN).log || true
	@echo ""
	@echo "=== Undefined References ==="
	@grep -i "undefined" $(MAIN).log || echo "(keine)"
	@! grep -E 'Missing character:|Overfull|undefined references|undefined citations' $(MAIN).log

# Normale Builds lassen die veröffentlichte Fassung unverändert.
druckfassung: check
	install -m 644 $(MAIN).pdf ../AMR-Projektarbeit.pdf

wc:
	@command -v texcount >/dev/null 2>&1 && \
		texcount -inc -utf8 $(MAIN).tex || \
		echo "texcount nicht installiert: brew install texcount / apt install texcount"

# -------------------------  Aufräumen  ---------------------------------------
AUXFILES := aux log out toc lof lot bbl blg bcf run.xml \
            nav snm vrb fdb_latexmk fls synctex.gz idx ind ilg

clean:
	@echo "Lösche Hilfsdateien ..."
	@for ext in $(AUXFILES); do \
		rm -f *.$$ext; \
	done
	@rm -f texput.log

distclean: clean
	@echo "Lösche PDF ..."
	@rm -f $(MAIN).pdf $(TITLE)

# -------------------------  Hilfe  -------------------------------------------
help:
	@echo ""
	@echo "  amr – Build-Targets"
	@echo "  ================================"
	@echo "  make            PDF erzeugen (3× xelatex)"
	@echo "  make once       Schnelldurchlauf (1×)"
	@echo "  make watch      Kontinuierlich bauen (latexmk)"
	@echo "  make check      Warnungen/Fehler anzeigen"
	@echo "  make druckfassung  Geprüfte PDF für die Projektseite übernehmen"
	@echo "  make wc         Wörter zählen"
	@echo "  make clean      Hilfsdateien löschen"
	@echo "  make distclean  Alles außer Quellen löschen"
	@echo ""
