# Culture as External Memory: Where "Unlimited" Scaling Really Comes From

**Jian Hong (Gerald) Oo**, AI Engineer, Ascend AI FAE from Huawei International (oojianhongg@gmail.com)

Preprint PDF: [paper/paper.pdf](paper/paper.pdf) (GitHub release v1.0: https://github.com/jian-hong/culture-as-external-memory/releases/tag/v1.0)

![First page of the preprint](figures/social/paper_page1.png)

## Abstract

Paper 1 of this series argued that the haploid human genome (6.11 x 10^9 bits, 764 MB) is a decoder prompt rather than a checkpoint, because an explicit description of the adult neocortex is about 10^6 times larger (about 6.15 x 10^15 bits, 769 TB). Papers 2 and 3 traced the missing bits to the egg's runtime and to developmental decoding. This paper asks where the rest of the scaling of human capability comes from. Boyd, Richerson and Henrich (2011) argue that no individual is smart enough to invent the tools, knowledge and institutions that even simple foraging societies depend on; those are accumulated across generations by social learning. We put that claim on one bit scale. We measured the compressibility of real public text and code: 371 random English Wikipedia articles, 1,500 FineWeb web documents and 536 CPython standard-library source files, compressed as concatenated streams with gzip-9, bzip2-9, xz-9e and zstd-19. The best compressors reach 2.49 bits/character for Wikipedia, 2.49 bits/character for web text and 1.32 bits/character for Python code. Combined with official Wikimedia statistics (7,280,672 articles, 5.35 billion words), English Wikipedia holds about 8.26 x 10^10 compressed bits, 13.5x the raw genome. The Stack v2 training set (about 3 TB of code) holds about 3.95 x 10^12 compressed bits (646x the genome), and FineWeb (15 trillion tokens) about 1.66 x 10^14 bits (2.7 x 10^4 x). World technological storage capacity in 2007 was 2.9 x 10^20 optimally compressed bytes, 3.8 x 10^11 genomes. Against these stores we place LLM parametric capacity at 2.0 bits/parameter (Allen-Zhu and Li, 2024) and 3.6 bits/parameter (Morris et al., 2025): a 7B model holds 1.4-2.5 x 10^10 bits, and a 1T model 2.0-3.6 x 10^12 bits, far below web-scale training corpora and the explicit neocortex estimate. We separate two notions that are easy to conflate: compressed text bits and the "tuple knowledge" bits used by Allen-Zhu and Li, who estimated that English Wikipedia plus textbooks contain fewer than 1.4 x 10^10 bits of such knowledge. Our conclusion is that the growth of human capability over history is carried mostly outside the genome, in external cultural memory, and that LLMs follow the same pattern: their competence is distilled from cultural text and code, while their weights remain a lossy, capacity-limited summary of that external store.

## Conceptual figure

![Culture as external memory: biological seed, external stores, transmission, and distilled capacity](figures/social/architecture_diagram.png)

## Key findings

| Store / measurement | Value | vs haploid genome | Basis |
|---|---|---|---|
| English Wikipedia sample, best compression (bzip2-9) | 2.49 bits/character | — | measured, 371 random articles |
| FineWeb web text, best compression (xz-9e) | 2.49 bits/character | — | measured, 1,500 documents |
| CPython 3.13 standard library, best compression (xz-9e) | 1.32 bits/character | — | measured, 536 files |
| English Wikipedia (plain text, compressed) | 8.26 x 10^10 bits (10.3 GB) | 13.5x | Wikimedia statistics x measured bits/word |
| The Stack v2 training set (about 3 TB code, compressed) | 3.95 x 10^12 bits (493 GB) | 646x | Lozhkov et al. 2024 x measured code bits/byte |
| FineWeb (15T tokens, compressed) | 1.66 x 10^14 bits (20.8 TB) | 2.7 x 10^4 | Penedo et al. 2024 x measured bits/token |
| World technological storage capacity, 2007 | 2.32 x 10^21 bits (290 EB) | 3.8 x 10^11 | Hilbert & Lopez 2011 (device capacity, not unique knowledge) |
| LLM parametric capacity, 7B params (2.0-3.6 bits/param) | 1.4-2.5 x 10^10 bits | 2.3x-4.1x | Allen-Zhu & Li 2024; Morris et al. 2025 |
| LLM parametric capacity, 1T params (2.0-3.6 bits/param) | 2.0-3.6 x 10^12 bits | 327x-589x | Allen-Zhu & Li 2024; Morris et al. 2025 |
| Tuple knowledge in Wikipedia + textbooks | fewer than 1.4 x 10^10 bits | — | Allen-Zhu & Li 2024 |

A 1T-parameter model is still about 46x to 83x smaller than compressed FineWeb. Historical rows in the paper (Library of Alexandria, early European book production) are scenarios with stated assumptions, not measurements.

## Contents

- `paper/` the paper (NeurIPS 2026 style, preprint mode, 11 pages): `paper.pdf`, `paper.tex`, `refs.bib`, `paper.bbl`, `neurips_2026.sty`, `table_*.tex`, `citations*.txt`, `verified_citations.json`
- `figures/` external-memory timeline (fig1), measured compression capacity (fig2) and knowledge vs text bits (fig3), vector PDF and PNG; `figures/architecture.yaml` is the diagram spec
- `figures/social/` conceptual diagram, first-page image and table images
- `code/experiment.py` downloads seeded samples of English Wikipedia (Wikimedia API), FineWeb (Hugging Face datasets server) and local CPython standard-library sources, compresses each corpus as one stream with gzip-9, bzip2-9, xz-9e and zstd-19, keeps only aggregate measurements and deletes the raw downloads
- `code/analyze.py` puts the measured and cited stores on one bit scale, writes `results/summary.json` and `results/tables/*.csv`, and plots the figures (`code/plotstyle.py` is the series' shared matplotlib style)
- `code/crossref_check.py`, `code/crossref_search.py`, `code/make_bib.py` citation checking and bibliography assembly
- `results/` `compression_measured.json`, `summary.json` and `tables/*.csv`
- `data/crossref_meta.json` Crossref metadata used to check the references

## Reproduce

    python3 -m venv .venv && .venv/bin/pip install numpy matplotlib
    .venv/bin/python code/experiment.py   # needs internet and the zstd command-line tool; re-sampling gives slightly different samples
    .venv/bin/python code/analyze.py      # recomputes every table and figure from results/compression_measured.json

`code/analyze.py` runs standalone from the committed `results/compression_measured.json`; it does not need to re-download anything.

To rebuild the PDF: `cd paper && pdflatex paper && bibtex paper && pdflatex paper && pdflatex paper`.
No API keys are needed and none are included in this repository. Raw downloads are not committed.

## Citation

    @misc{oo2026culture,
      title  = {Culture as External Memory: Where "Unlimited" Scaling Really Comes From},
      author = {Oo, Jian Hong (Gerald)},
      year   = {2026},
      url    = {https://github.com/jian-hong/culture-as-external-memory},
      note   = {Preprint, Paper 4 in the Biology vs. AI series}
    }

## Licence

Code: MIT (see LICENSE). Paper and figures: CC BY 4.0.
