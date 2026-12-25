#!/usr/bin/env python3
"""Paper 4 analysis: put biological, cultural and LLM memory stores on one bit scale.

Inputs
- results/compression_measured.json  (from code/experiment.py: measured compression of real samples)
- cited published inputs (see SOURCES below); every input is either measured here or taken from a verified source.

Outputs
- results/summary.json
- results/tables/*.csv  (fed to cgh table)
- figures/fig1_external_memory_timeline.{pdf,png}
- figures/fig2_compression_capacity.{pdf,png}
- figures/fig3_knowledge_vs_text.{pdf,png}
"""
import csv, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import plotstyle as ps  # noqa: E402  (vendored from the series pipeline)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

RES = os.path.join(ROOT, "results")
TAB = os.path.join(RES, "tables")
FIG = os.path.join(ROOT, "figures")
os.makedirs(TAB, exist_ok=True)

M = json.load(open(os.path.join(RES, "compression_measured.json")))

# ---------------------------------------------------------------- cited inputs
GENOME_BP = 3.055e9            # Nurk et al. 2022, T2T-CHM13 haploid genome ~3.055 Gbp
BITS_PER_BASE = 2.0            # 4 bases -> 2 bits
CONSTRAINED_FRAC = 0.082       # Rands et al. 2014
SYNAPSES_NEOCORTEX = 1.5e14    # Pakkenberg et al. 2003 (Paper 1 input)
BITS_PER_SYNAPSE = 4.7         # Bartol et al. 2015 (Paper 1 input)
# Paper 1 total neocortex bits = wiring bits + strength bits; reuse Paper 1's computed total for continuity
P1 = {"brain_total_bits": 6153794127974361.0}  # Paper 1 computed total (wiring + strengths), vendored for standalone use

WIKI_ARTICLES = M["wikipedia_siteinfo"]["articles"]
WIKI_WORDS = M["wikipedia_siteinfo"]["cirrussearch-article-words"]
WIKI_DUMP_BZ2_BYTES = 26008885529   # HEAD content-length of dumps.wikimedia.org/enwiki/latest/enwiki-latest-pages-articles.xml.bz2 (dump 2026-12-01)
SWH_CONTENT_FILES = 32185022800     # archive.softwareheritage.org/api/1/stat/counters/ "content"
SWH_ORIGINS = 468334784

STACKV2_RAW_TB = 67.5               # Lozhkov et al. 2024 (StarCoder 2 and The Stack v2)
STACKV2_TRAIN_TB = 3.0              # "approximately 3TB (900B+ tokens)"
STACKV2_TRAIN_TOKENS = 900e9        # lower bound "900B+"
DOLMA_TOKENS = 3.0e12               # Soldaini et al. 2024
DOLMA_TB = 11.0                     # curated dataset size
FINEWEB_TOKENS = 15.0e12            # Penedo et al. 2024
FINEWEB_PARQUET_BYTES_DEFAULT = 53417984478442  # HF datasets-server size, config default (parquet, compressed)

HILBERT_2007_BYTES = 2.9e20         # Hilbert & Lopez 2011, optimally compressed bytes, 2007
HILBERT_DIGITAL_SHARE_2007 = 0.94

ALEX_ROLLS_LO, ALEX_ROLLS_HI = 200000, 700000   # ancient estimates, Britannica summary
BURINGH_MS_15C = 4999161            # Buringh & van Zanden 2009, Table 1, Western Europe, 15th century manuscripts
BURINGH_MS_6C_PER_CENTURY = 13552   # Table 1, 6th century
BURINGH_PRINT_1454_1500 = 12589 * 1000  # Table 2 in thousands of copies, 1454-1500
BURINGH_PRINT_18C = (355073 + 628801) * 1000  # Table 2, 1701-1800
WORDS_PER_BOOK_LO, WORDS_PER_BOOK_HI = 50000, 100000  # stated scenario assumption (sensitivity range)

BPP_KNOWLEDGE = 2.0   # Allen-Zhu & Li 2024
BPP_CAPACITY = 3.6    # Morris et al. 2025
MODEL_SIZES = [("1B", 1e9), ("7B", 7e9), ("70B", 70e9), ("405B", 405e9), ("1T", 1e12)]

# ---------------------------------------------------------------- measured rates
def best_bytes(x):
    return x[x["best_codec"] + "_bytes"]

W, C, F = M["wikipedia_plaintext"], M["python_stdlib_code"], M["fineweb_web_text"]
wiki_bpc = W["best_bits_per_char"]
code_bpc = C["best_bits_per_char"]
web_bpc = F["best_bits_per_char"]
wiki_bpw = 8 * best_bytes(W) / W["words"]
web_bpw = 8 * best_bytes(F) / F["words"]
code_bpw = 8 * best_bytes(C) / C["words"]
web_bytes_per_token = F["utf8_bytes_per_gpt2_token"]
web_bits_per_token_compressed = 8 * best_bytes(F) / F["gpt2_tokens_reported"]
code_bytes_per_token_proxy = None

genome_bits = GENOME_BP * BITS_PER_BASE
genome_constrained_bits = genome_bits * CONSTRAINED_FRAC
brain_bits = P1["brain_total_bits"]

S = {"measured": {}, "derived": {}, "inputs": {}}

S["measured"] = {
    k: {kk: M[k][kk] for kk in ["n_docs", "chars", "utf8_bytes", "words", "gzip9_bytes", "bzip2_9_bytes", "xz9e_bytes",
                               "zstd19_bytes", "gzip9_ratio", "bzip2_9_ratio", "xz9e_ratio", "zstd19_ratio",
                               "gzip9_bits_per_char", "bzip2_9_bits_per_char", "xz9e_bits_per_char", "zstd19_bits_per_char",
                               "best_codec", "best_bits_per_char", "best_ratio", "per_doc_xz_ratio", "fold_spread"]}
    for k in ["wikipedia_plaintext", "python_stdlib_code", "fineweb_web_text"]
}
S["measured"]["fineweb_web_text"].update({k: F[k] for k in ["gpt2_tokens_reported", "chars_per_gpt2_token", "utf8_bytes_per_gpt2_token"]})
S["measured"]["bits_per_word"] = {"wikipedia": wiki_bpw, "fineweb": web_bpw, "python_code": code_bpw}
S["measured"]["fineweb_compressed_bits_per_gpt2_token"] = web_bits_per_token_compressed
S["measured"]["experiment_date"] = M["date"]

# ---------------------------------------------------------------- stores in bits
wiki_chars_est = WIKI_WORDS * (W["chars"] / W["words"])
wiki_bits = WIKI_WORDS * wiki_bpw
wiki_bits_utf8 = wiki_chars_est * (W["utf8_bytes"] / W["chars"]) * 8

# code corpora: Stack v2 training set ~3 TB. Treat TB as 1e12 bytes of source text (upper bound if the 3 TB is decimal).
stack_train_bytes = STACKV2_TRAIN_TB * 1e12
stack_train_bits_raw = stack_train_bytes * 8
stack_train_bits_compressed = stack_train_bytes * C["best_bits_per_byte"]
stack_raw_bytes = STACKV2_RAW_TB * 1e12
stack_raw_bits_compressed = stack_raw_bytes * C["best_bits_per_byte"]

dolma_bytes = DOLMA_TB * 1e12
dolma_bits_compressed = dolma_bytes * F["best_bits_per_byte"]
dolma_bits_raw = dolma_bytes * 8

fineweb_bytes_est = FINEWEB_TOKENS * web_bytes_per_token
fineweb_bits_compressed = FINEWEB_TOKENS * web_bits_per_token_compressed
fineweb_bits_raw = fineweb_bytes_est * 8

hilbert_bits = HILBERT_2007_BYTES * 8

# historical scenarios
wiki_words_per_article = WIKI_WORDS / WIKI_ARTICLES
alex_bits_lo = ALEX_ROLLS_LO * wiki_words_per_article * wiki_bpw
alex_bits_hi = ALEX_ROLLS_HI * wiki_words_per_article * wiki_bpw
ms15_bits_lo = BURINGH_MS_15C * WORDS_PER_BOOK_LO * wiki_bpw
ms15_bits_hi = BURINGH_MS_15C * WORDS_PER_BOOK_HI * wiki_bpw
pr15_bits_lo = BURINGH_PRINT_1454_1500 * WORDS_PER_BOOK_LO * wiki_bpw
pr15_bits_hi = BURINGH_PRINT_1454_1500 * WORDS_PER_BOOK_HI * wiki_bpw
pr18_bits_lo = BURINGH_PRINT_18C * WORDS_PER_BOOK_LO * wiki_bpw
pr18_bits_hi = BURINGH_PRINT_18C * WORDS_PER_BOOK_HI * wiki_bpw

D = S["derived"]
D.update({
    "genome_bits": genome_bits, "genome_MB": genome_bits / 8 / 1e6,
    "genome_constrained_bits": genome_constrained_bits,
    "brain_bits": brain_bits, "brain_TB": brain_bits / 8 / 1e12,
    "brain_over_genome": brain_bits / genome_bits,
    "wiki_articles": WIKI_ARTICLES, "wiki_words": WIKI_WORDS, "wiki_words_per_article": wiki_words_per_article,
    "wiki_chars_est": wiki_chars_est,
    "wiki_compressed_bits": wiki_bits, "wiki_compressed_GB": wiki_bits / 8 / 1e9,
    "wiki_utf8_bits": wiki_bits_utf8,
    "wiki_dump_bz2_bytes": WIKI_DUMP_BZ2_BYTES, "wiki_dump_bz2_bits": WIKI_DUMP_BZ2_BYTES * 8,
    "wiki_over_genome": wiki_bits / genome_bits,
    "wiki_over_genome_constrained": wiki_bits / genome_constrained_bits,
    "wiki_bits_per_article": wiki_bits / WIKI_ARTICLES,
    "stackv2_train_bits_raw": stack_train_bits_raw, "stackv2_train_bits_compressed": stack_train_bits_compressed,
    "stackv2_raw_bits_compressed": stack_raw_bits_compressed,
    "stackv2_train_compressed_over_genome": stack_train_bits_compressed / genome_bits,
    "stackv2_train_compressed_over_wiki": stack_train_bits_compressed / wiki_bits,
    "dolma_bits_raw": dolma_bits_raw, "dolma_bits_compressed": dolma_bits_compressed,
    "fineweb_bytes_est": fineweb_bytes_est, "fineweb_bits_raw": fineweb_bits_raw,
    "fineweb_bits_compressed": fineweb_bits_compressed,
    "fineweb_compressed_over_genome": fineweb_bits_compressed / genome_bits,
    "fineweb_compressed_over_wiki": fineweb_bits_compressed / wiki_bits,
    "fineweb_parquet_default_bytes": FINEWEB_PARQUET_BYTES_DEFAULT,
    "hilbert_2007_bits": hilbert_bits,
    "hilbert_over_genome": hilbert_bits / genome_bits,
    "hilbert_over_brain": hilbert_bits / brain_bits,
    "swh_content_files": SWH_CONTENT_FILES, "swh_origins": SWH_ORIGINS,
    "alexandria_bits_lo": alex_bits_lo, "alexandria_bits_hi": alex_bits_hi,
    "manuscripts_15c": BURINGH_MS_15C, "printed_1454_1500": BURINGH_PRINT_1454_1500, "printed_18c": BURINGH_PRINT_18C,
    "manuscripts_15c_bits_lo": ms15_bits_lo, "manuscripts_15c_bits_hi": ms15_bits_hi,
    "print_1454_1500_bits_lo": pr15_bits_lo, "print_1454_1500_bits_hi": pr15_bits_hi,
    "print_18c_bits_lo": pr18_bits_lo, "print_18c_bits_hi": pr18_bits_hi,
    "print_growth_1454_1500_to_18c": BURINGH_PRINT_18C / BURINGH_PRINT_1454_1500,
})

# LLM capacities
llm = []
for name, n in MODEL_SIZES:
    k2, k36 = BPP_KNOWLEDGE * n, BPP_CAPACITY * n
    llm.append({
        "model": name, "params": n,
        "bits_2bpp": k2, "bits_3p6bpp": k36,
        "k2_over_genome": k2 / genome_bits, "k36_over_genome": k36 / genome_bits,
        "k2_over_wiki": k2 / wiki_bits, "k36_over_wiki": k36 / wiki_bits,
        "k36_over_brain": k36 / brain_bits,
        "bf16_bits": 16 * n,
    })
D["llm"] = llm
# parameter counts needed to match stores
for label, bits in [("genome", genome_bits), ("wiki_compressed", wiki_bits), ("brain", brain_bits),
                    ("stackv2_train_compressed", stack_train_bits_compressed), ("fineweb_compressed", fineweb_bits_compressed),
                    ("hilbert_2007", hilbert_bits)]:
    D[f"params_to_match_{label}_at_2bpp"] = bits / BPP_KNOWLEDGE
    D[f"params_to_match_{label}_at_3p6bpp"] = bits / BPP_CAPACITY
# training corpus bits per parameter for a 1T model trained on FineWeb-scale 15T tokens (one epoch)
D["fineweb_compressed_bits_per_param_1T"] = fineweb_bits_compressed / 1e12
D["fineweb_raw_bits_per_param_1T"] = fineweb_bits_raw / 1e12
# Allen-Zhu & Li footnote: Wikipedia + textbooks < 14e9 bits of (tuple) knowledge; implied bits per word
D["allenzhu_knowledge_bits_upper"] = 14e9
D["allenzhu_words"] = 20.5e9
D["allenzhu_bits_per_word_upper"] = 14e9 / 20.5e9
D["wiki_compressed_over_allenzhu_upper"] = wiki_bits / 14e9

S["inputs"] = {
    "genome_bp": GENOME_BP, "constrained_frac": CONSTRAINED_FRAC, "synapses_neocortex": SYNAPSES_NEOCORTEX,
    "bits_per_synapse": BITS_PER_SYNAPSE, "wiki_dump_bz2_bytes": WIKI_DUMP_BZ2_BYTES,
    "stackv2_raw_TB": STACKV2_RAW_TB, "stackv2_train_TB": STACKV2_TRAIN_TB, "dolma_TB": DOLMA_TB,
    "fineweb_tokens": FINEWEB_TOKENS, "hilbert_2007_bytes": HILBERT_2007_BYTES,
    "alexandria_rolls": [ALEX_ROLLS_LO, ALEX_ROLLS_HI], "words_per_book_scenario": [WORDS_PER_BOOK_LO, WORDS_PER_BOOK_HI],
    "bpp": [BPP_KNOWLEDGE, BPP_CAPACITY],
}

# ---------------------------------------------------------------- tables
def sci(x, d=2):
    if x is None:
        return ""
    e = int(math.floor(math.log10(abs(x))))
    m = x / 10 ** e
    return f"{m:.{d}f}e{e}"

def human_bytes(bits):
    b = bits / 8
    for unit, div in [("ZB", 1e21), ("EB", 1e18), ("PB", 1e15), ("TB", 1e12), ("GB", 1e9), ("MB", 1e6), ("KB", 1e3)]:
        if b >= div:
            return f"{b / div:.3g} {unit}"
    return f"{b:.3g} B"

def xgenome(bits):
    r = bits / genome_bits
    if r >= 1000 or r < 0.01:
        return sci(r, 1)
    if r >= 10:
        return f"{r:.1f}x"
    return f"{r:.2f}x"

# Table 1: measured compression
rows = []
labels = [("wikipedia_plaintext", "English Wikipedia (plain-text extracts, random articles)"),
          ("fineweb_web_text", "FineWeb web text (Common Crawl derivative)"),
          ("python_stdlib_code", "Open-source code (CPython 3.13 standard library)")]
for key, lab in labels:
    x = M[key]
    rows.append({
        "Sample": lab,
        "Docs": f"{x['n_docs']:,}",
        "Size (MB, UTF-8)": f"{x['utf8_bytes'] / 1e6:.2f}",
        "gzip-9": f"{x['gzip9_bits_per_char']:.2f}",
        "bzip2-9": f"{x['bzip2_9_bits_per_char']:.2f}",
        "xz-9e": f"{x['xz9e_bits_per_char']:.2f}",
        "zstd-19": f"{x['zstd19_bits_per_char']:.2f}",
        "Best ratio": f"{x['best_ratio']:.2f}x",
        "Best bits/word": f"{8 * best_bytes(x) / x['words']:.1f}",
    })
with open(os.path.join(TAB, "t1_compression.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# Table 2: unified bit scale
U = []
def add(store, era, bits_lo, bits_hi, basis, kind):
    U.append({"store": store, "era": era, "bits_lo": bits_lo, "bits_hi": bits_hi, "basis": basis, "kind": kind})

add("Haploid human genome (raw, 2 bits/base)", "biology", genome_bits, genome_bits, "Nurk 2022; Paper 1", "bio")
add("Human genome, constrained fraction (8.2%)", "biology", genome_constrained_bits, genome_constrained_bits, "Rands 2014; Paper 1", "bio")
add("Adult neocortex, explicit wiring + strengths", "biology", brain_bits, brain_bits, "Pakkenberg 2003; Bartol 2015; Paper 1", "bio")
add("Library of Alexandria (200k-700k rolls, scenario)", "c. 3rd c. BCE", alex_bits_lo, alex_bits_hi,
    "roll counts (Britannica) x measured words/article x bits/word", "scenario")
add("W. European manuscripts produced, 15th c. (scenario)", "1401-1500", ms15_bits_lo, ms15_bits_hi,
    "Buringh & van Zanden 2009 x 50k-100k words/book", "scenario")
add("W. European printed books, 1454-1500 (scenario)", "1454-1500", pr15_bits_lo, pr15_bits_hi,
    "Buringh & van Zanden 2009 x 50k-100k words/book", "scenario")
add("W. European printed books, 18th c. (scenario)", "1701-1800", pr18_bits_lo, pr18_bits_hi,
    "Buringh & van Zanden 2009 x 50k-100k words/book", "scenario")
add("World technological storage capacity, 2007", "2007", hilbert_bits, hilbert_bits, "Hilbert & Lopez 2011 (optimally compressed)", "cultural")
add("English Wikipedia (plain text, compressed)", "2026", wiki_bits, wiki_bits, "Wikimedia statistics x measured bits/word", "cultural")
add("English Wikipedia dump (pages-articles, bz2)", "2026", WIKI_DUMP_BZ2_BYTES * 8, WIKI_DUMP_BZ2_BYTES * 8, "dumps.wikimedia.org file size (wikitext + markup)", "cultural")
add("The Stack v2 training set (~3 TB code, compressed)", "2024", stack_train_bits_compressed, stack_train_bits_compressed, "Lozhkov 2024 x measured code bits/byte", "cultural")
add("Dolma (11 TB curated text, compressed)", "2024", dolma_bits_compressed, dolma_bits_compressed, "Soldaini 2024 x measured web bits/byte", "cultural")
add("FineWeb (15T tokens, compressed)", "2024", fineweb_bits_compressed, fineweb_bits_compressed, "Penedo 2024 x measured bits/token", "cultural")
for r in llm:
    add(f"LLM parametric capacity, {r['model']} params (2.0-3.6 bits/param)", "LLM", r["bits_2bpp"], r["bits_3p6bpp"],
        "Allen-Zhu & Li 2024; Morris 2025", "llm")

with open(os.path.join(TAB, "t2_unified_bits_raw.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(U[0].keys())); w.writeheader(); w.writerows(U)

rows = []
for u in U:
    if u["bits_lo"] == u["bits_hi"]:
        bits = sci(u["bits_lo"]); size = human_bytes(u["bits_lo"]); xg = xgenome(u["bits_lo"])
    else:
        bits = f"{sci(u['bits_lo'], 1)}-{sci(u['bits_hi'], 1)}"; size = f"{human_bytes(u['bits_lo'])}-{human_bytes(u['bits_hi'])}"
        xg = f"{xgenome(u['bits_lo'])}-{xgenome(u['bits_hi'])}"
    rows.append({"Store": u["store"], "Date": u["era"], "Bits": bits, "Bytes": size, "x genome": xg, "Basis": u["basis"]})
with open(os.path.join(TAB, "t2_unified_bits.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# Table 3: LLM capacity vs stores
rows = []
for r in llm:
    rows.append({
        "Parameters": r["model"],
        "Knowledge bits (2.0/param)": sci(r["bits_2bpp"], 1),
        "Capacity bits (3.6/param)": sci(r["bits_3p6bpp"], 1),
        "2.0 bpp / genome": xgenome(r["bits_2bpp"]),
        "3.6 bpp / genome": xgenome(r["bits_3p6bpp"]),
        "3.6 bpp / Wikipedia": f"{r['k36_over_wiki']:.2f}x" if r["k36_over_wiki"] < 10 else f"{r['k36_over_wiki']:.0f}x",
        "3.6 bpp / neocortex": sci(r["k36_over_brain"], 1),
    })
with open(os.path.join(TAB, "t3_llm_capacity.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

json.dump(S, open(os.path.join(RES, "summary.json"), "w"), indent=1)

# ---------------------------------------------------------------- figures
ps.use()
PAL = ps.PALETTE
COL = {"bio": PAL[2], "scenario": PAL[1], "cultural": PAL[0], "llm": PAL[3]}

# Fig 1: timeline. (a) full history, (b) zoom on 1300-2030; numbered markers + key below, so labels never overlap points.
fig = plt.figure(figsize=(ps.COL_W, 4.7))
gs = fig.add_gridspec(2, 2, height_ratios=[3.3, 1.15], width_ratios=[1.0, 1.25], hspace=0.42, wspace=0.08)
axA = fig.add_subplot(gs[0, 0])
axB = fig.add_subplot(gs[0, 1], sharey=axA)
L = '\n'
pts = [
    (-300, alex_bits_lo, alex_bits_hi, "Library of Alexandria, c. 300 BCE (scenario)", "scenario"),
    (1450, ms15_bits_lo, ms15_bits_hi, "Manuscripts, W. Europe, 15th c. (scenario)", "scenario"),
    (1477, pr15_bits_lo, pr15_bits_hi, "Printed books, W. Europe, 1454-1500 (scenario)", "scenario"),
    (1750, pr18_bits_lo, pr18_bits_hi, "Printed books, W. Europe, 18th c. (scenario)", "scenario"),
    (2007, hilbert_bits, hilbert_bits, "World technological storage capacity, 2007 (Hilbert & Lopez 2011)", "cultural"),
    (2024.0, stack_train_bits_compressed, stack_train_bits_compressed, "The Stack v2 training set, ~3 TB code (compressed, measured rate)", "cultural"),
    (2024.6, fineweb_bits_compressed, fineweb_bits_compressed, "FineWeb, 15T tokens of web text (compressed, measured rate)", "cultural"),
    (2026, wiki_bits, wiki_bits, "English Wikipedia plain text (compressed, measured rate)", "cultural"),
]
# x positions in the zoom panel: modern points 6, 7, 8 are within 2 years, so dodge them horizontally
xB = {1: -300, 2: 1450, 3: 1477, 4: 1750, 5: 2007, 6: 1996.0, 7: 2004.0, 8: 2012.0}

def draw(ax, which, labels=True):
    for n, (x, lo, hi, lab, kind) in enumerate(pts, 1):
        if n not in which:
            continue
        xx = xB[n] if ax is axB else x
        if lo != hi:
            ax.plot([xx, xx], [lo, hi], color=COL[kind], lw=2.4, solid_capstyle="round", zorder=3)
            yc = math.sqrt(lo * hi)
        else:
            yc = lo
        ax.plot([xx], [yc], "o", color=COL[kind], ms=9, zorder=4, markeredgecolor="white", markeredgewidth=0.6)
        if labels:
            ax.text(xx, yc, str(n), color="white", fontsize=5.6, ha="center", va="center", zorder=5, fontweight="bold")
    for y, ls in [(genome_bits, "--"), (brain_bits, ":")]:
        ax.axhline(y, color=COL["bio"], ls=ls, lw=0.9)
    ax.set_yscale("log")
    ax.set_ylim(1e8, 1e23)

draw(axA, {1})
draw(axB, {2, 3, 4, 5, 6, 7, 8})
axA.text(-3250, genome_bits * 0.62, "Haploid genome, 6.1e9 bits", color=COL["bio"], fontsize=6.0, va="top")
axA.text(-3250, brain_bits * 1.5, "Adult neocortex (explicit), 6.2e15 bits", color=COL["bio"], fontsize=6.0, va="bottom")
axA.axvline(-3300, color="#999999", lw=0.6, ls="-.")
axA.text(-3150, 1.6e8, "earliest writing, late 4th millennium BCE", fontsize=5.8, color="#555555", ha="left", va="bottom")
axA.set_xlim(-3450, 2100)
axA.set_xticks([-3000, -2000, -1000, 0, 1000, 2000])
axA.set_xticklabels(["3000\nBCE", "2000\nBCE", "1000\nBCE", "1 CE", "1000", "2000"], fontsize=6)
axA.set_ylabel("Information content (bits, log scale)")
axA.set_xlabel("Year")
ps.panel_label(axA, "a", x=-0.24)

# LLM capacity bars in the zoom panel, to the right of the modern stores
for r in llm:
    axB.plot([2026.0, 2026.0], [r["bits_2bpp"], r["bits_3p6bpp"]], color=COL["llm"], lw=3.2, solid_capstyle="butt", zorder=4)
axB.annotate("LLMs: 1B (bottom) to 1T (top),\ncapacity 2.0-3.6 bits/param", xy=(2025.0, 6e13), xytext=(1855, 3e13), color=COL["llm"], fontsize=5.6, va="center", ha="center", linespacing=1.1)
axB.set_xlim(1300, 2034)
axB.set_xticks([1400, 1600, 1800, 2000])
axB.tick_params(labelleft=False)
axB.set_xlabel("Year (zoom: 1300 to today)")
ps.panel_label(axB, "b", x=-0.03)

key = fig.add_subplot(gs[1, :]); key.axis("off")
for n, (x, lo, hi, lab, kind) in enumerate(pts, 1):
    col_i = 0 if n <= 4 else 1
    row_i = (n - 1) % 4
    xx = 0.0 + col_i * 0.50
    yy = 0.90 - row_i * 0.27
    key.plot([xx + 0.012], [yy], "o", color=COL[kind], ms=8, transform=key.transAxes, clip_on=False)
    key.text(xx + 0.012, yy, str(n), color="white", fontsize=5.4, ha="center", va="center", transform=key.transAxes, fontweight="bold")
    key.text(xx + 0.032, yy, lab, fontsize=5.7, va="center", ha="left", transform=key.transAxes)
ps.savefig(fig, os.path.join(FIG, "fig1_external_memory_timeline"))

# Fig 2: (a) compression bits/char; (b) capacity ladder
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ps.COL_W, 3.6), gridspec_kw={"width_ratios": [1, 1.25]})
codecs = [("gzip9", "gzip-9"), ("bzip2_9", "bzip2-9"), ("xz9e", "xz-9e"), ("zstd19", "zstd-19")]
samples = [("wikipedia_plaintext", "Wikipedia", PAL[0]), ("fineweb_web_text", "FineWeb", PAL[5]), ("python_stdlib_code", "Python code", PAL[4])]
import numpy as np
xpos = np.arange(len(codecs))
bw = 0.26
for i, (k, lab, col) in enumerate(samples):
    vals = [M[k][c + "_bits_per_char"] for c, _ in codecs]
    a1.bar(xpos + (i - 1) * bw, vals, bw, label=lab, color=col)
a1.axhline(8, color=ps.GREY, lw=0.7, ls="--")
a1.text(3.45, 8.1, "8 bits/char (raw ASCII)", fontsize=5.8, color=ps.GREY, ha="right")
a1.set_xticks(xpos); a1.set_xticklabels([n for _, n in codecs])
a1.set_ylabel("Compressed bits per character")
a1.set_ylim(0, 9)
a1.legend(fontsize=6, loc="upper right", bbox_to_anchor=(1.0, 0.92))
ps.panel_label(a1, "a", x=-0.2)

ladder = [
    ("Genome, constrained", genome_constrained_bits, genome_constrained_bits, "bio"),
    ("Genome, raw", genome_bits, genome_bits, "bio"),
    ("LLM 1B", llm[0]["bits_2bpp"], llm[0]["bits_3p6bpp"], "llm"),
    ("Alexandria (scenario)", alex_bits_lo, alex_bits_hi, "scenario"),
    ("LLM 7B", llm[1]["bits_2bpp"], llm[1]["bits_3p6bpp"], "llm"),
    ("English Wikipedia", wiki_bits, wiki_bits, "cultural"),
    ("LLM 70B", llm[2]["bits_2bpp"], llm[2]["bits_3p6bpp"], "llm"),
    ("LLM 405B", llm[3]["bits_2bpp"], llm[3]["bits_3p6bpp"], "llm"),
    ("LLM 1T", llm[4]["bits_2bpp"], llm[4]["bits_3p6bpp"], "llm"),
    ("Stack v2 training set", stack_train_bits_compressed, stack_train_bits_compressed, "cultural"),
    ("Adult neocortex", brain_bits, brain_bits, "bio"),
    ("FineWeb 15T tokens", fineweb_bits_compressed, fineweb_bits_compressed, "cultural"),
    ("World storage 2007", hilbert_bits, hilbert_bits, "cultural"),
]
ladder.sort(key=lambda t: math.sqrt(t[1] * t[2]))
for i, (lab, lo, hi, kind) in enumerate(ladder):
    if lo == hi:
        a2.plot([lo], [i], "o", color=COL[kind], ms=4.5)
    else:
        a2.plot([lo, hi], [i, i], "-", color=COL[kind], lw=3, solid_capstyle="butt")
a2.set_yticks(range(len(ladder))); a2.set_yticklabels([t[0] for t in ladder], fontsize=6)
a2.set_xscale("log")
a2.set_xlabel("Bits (log scale)")
a2.set_xlim(1e8, 1e23)
a2.grid(axis="y", visible=False)
ps.panel_label(a2, "b", x=-0.42)
fig.tight_layout()
ps.savefig(fig, os.path.join(FIG, "fig2_compression_capacity"))

# Fig 3: text bits vs knowledge capacity
fig, ax = plt.subplots(figsize=(ps.COL_W, 3.2))
names = [r["model"] for r in llm]
xs = np.arange(len(llm))
ax.bar(xs - 0.18, [r["bits_2bpp"] for r in llm], 0.36, color=PAL[3], label="Knowledge capacity, 2.0 bits/param (Allen-Zhu & Li 2024)")
ax.bar(xs + 0.18, [r["bits_3p6bpp"] for r in llm], 0.36, color=PAL[1], label="Memorization capacity, 3.6 bits/param (Morris et al. 2025)")
ax.axhline(wiki_bits, color=PAL[0], lw=1.0)
ax.axhline(14e9, color=PAL[0], lw=1.0, ls="--")
ax.axhline(genome_bits, color=PAL[2], lw=1.0, ls=":")
ax.set_yscale("log")
ax.set_xticks(xs); ax.set_xticklabels(names)
ax.set_xlabel("Model parameters")
ax.set_ylabel("Bits (log scale)")
ax.set_ylim(1e9, 1e13)
from matplotlib.lines import Line2D as _L2
_h, _l = ax.get_legend_handles_labels()
_h += [_L2([], [], color=PAL[0], lw=1.0), _L2([], [], color=PAL[0], lw=1.0, ls="--"), _L2([], [], color=PAL[2], lw=1.0, ls=":")]
_l += [f"English Wikipedia, compressed text ({sci(wiki_bits, 1)} bits)",
       "Wikipedia + textbooks, < 1.4e10 bits of tuple knowledge (Allen-Zhu & Li 2024)",
       "Haploid genome (6.1e9 bits)"]
ax.legend(_h, _l, fontsize=6, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=1)
fig.tight_layout()
ps.savefig(fig, os.path.join(FIG, "fig3_knowledge_vs_text"))

print(json.dumps({k: v for k, v in D.items() if k != "llm"}, indent=1))
for r in llm:
    print(r)
