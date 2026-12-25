# Paper Makefile (copied from _pipeline/paper_skeleton). Targets run in order: run -> analyze -> cite -> pdf
PY ?= .venv/bin/python
.PHONY: all run analyze cite figures pdf clean
all: analyze cite figures pdf
run:      ; $(PY) code/run.py
analyze:  ; $(PY) code/analyze.py
cite:     ; $(PY) ../_pipeline/rp/verify_citations.py --check paper/refs.bib
pdf:
	cd paper && pdflatex -interaction=nonstopmode -halt-on-error paper.tex >/dev/null && bibtex paper >/dev/null && pdflatex -interaction=nonstopmode paper.tex >/dev/null && pdflatex -interaction=nonstopmode -halt-on-error paper.tex | grep -E 'Output written|Warning.*undefined' || true
arxiv: pdf
	rm -rf arxiv_upload && mkdir -p arxiv_upload/figures && cp paper/paper.tex paper/paper.bbl paper/*.tex paper/neurips_2026.sty arxiv_upload/ && cp figures/*.pdf arxiv_upload/figures/ && sed -i 's#\\graphicspath{{../figures/}}#\\graphicspath{{figures/}}#' arxiv_upload/paper.tex && cd arxiv_upload && tar czf ../arxiv_upload.tar.gz . && echo "arxiv_upload.tar.gz ready"
clean:    ; cd paper && rm -f *.aux *.log *.out *.blg *.toc

# Graphics from /workspace/content/_harness (architecture + social). No-op if no YAML.
CGH ?= /workspace/content/_harness/bin/cgh
figures:
	@if [ -f figures/architecture.yaml ]; then $(CGH) arch figures/architecture.yaml --out figures/social/architecture_diagram --critic none; fi
	@if [ -f announce/findings.yaml ]; then $(CGH) build announce/findings.yaml --out announce/build --critic none; fi
