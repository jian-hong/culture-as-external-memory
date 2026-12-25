#!/usr/bin/env python3
"""Assemble paper/refs.bib from verified sources only:
- arXiv entries written by ../_pipeline/rp/verify_citations.py (refs_arxiv*.bib)
- Crossref metadata saved by code/crossref_check.py (data/crossref_meta.json)
- official web resources (Wikimedia, Software Heritage, Hugging Face) cited as @misc with URL and access date.
Writes paper/verified_citations.json audit trail."""
import json, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = os.path.join(ROOT, "paper")
meta = json.load(open(os.path.join(ROOT, "data", "crossref_meta.json")))

crossref_keys = ["boyd2011", "hilbert2011", "henrich2004", "mcelreath2003", "powell2009", "buringh2009",
                 "desolaPool1983", "nurk2022", "rands2014", "pakkenberg2003", "bartol2015", "nissen2016"]
# Paper 1 verified full author lists for multi-author biology papers
p1 = open(os.path.join(ROOT, "..", "genome_compressed_intelligence", "paper", "refs.bib")).read()

def esc(s):
    return s.replace("&", "\\&").replace("%", "\\%")

entries, audit = [], {}
for f in ["refs_arxiv.bib", "refs_arxiv_extra.bib"]:
    txt = open(os.path.join(P, f)).read()
    entries.append(txt.strip())
for k, v in json.load(open(os.path.join(P, "verified_citations.json"))).items():
    audit[k] = {"source": "arxiv", **v}
extra = os.path.join(P, "verified_citations_extra.json")

for k in crossref_keys:
    m = meta[k]
    reuse = re.search(r"@article\{" + k + r",.*?\n\}\n", p1, re.S)
    if reuse and k in ("nurk2022", "rands2014", "pakkenberg2003", "bartol2015", "boyd2011"):
        entries.append(reuse.group(0).strip())
    else:
        au = m["authors"]
        names = au if len(au) <= 12 else au[:12] + ["others"]
        pages = (m.get("page") or "").replace("-", "--")
        e = f"@article{{{k},\n  title = {{{{{esc(m['title'])}}}}},\n  author = {{{' and '.join(names)}}},\n  journal = {{{esc(m['journal'])}}},\n  year = {{{m['year']}}},\n  volume = {{{m.get('volume') or ''}}},\n"
        if pages:
            e += f"  pages = {{{pages}}},\n"
        e += f"  doi = {{{m['doi']}}}\n}}"
        entries.append(e)
    audit[k] = {"source": "crossref", **m}

web = r"""
@misc{oo2026genome,
  title = {{The Genome Is a Decoder Prompt, Not a Checkpoint}},
  author = {Jian Hong (Gerald) Oo},
  year = {2026},
  note = {Preprint, Paper 1 in the Biology vs. AI series, Huawei International}
}

@misc{oo2026development,
  title = {{Development as Decoding: Indirect Encodings in Brains and Networks}},
  author = {Jian Hong (Gerald) Oo},
  year = {2026},
  note = {Preprint, Paper 3 in the Biology vs. AI series, Huawei International}
}

@misc{wikistats,
  title = {{English Wikipedia site statistics (MediaWiki API, action=query, meta=siteinfo, siprop=statistics)}},
  author = {{Wikimedia Foundation}},
  year = {2026},
  howpublished = {\url{https://en.wikipedia.org/w/api.php?action=query&meta=siteinfo&siprop=statistics}},
  note = {Accessed 25 December 2026: 7,280,672 content articles; 5,347,065,962 words in content articles}
}

@misc{wikidumps,
  title = {{English Wikipedia database dump, pages-articles.xml.bz2 (dump 2026-12-01)}},
  author = {{Wikimedia Foundation}},
  year = {2026},
  howpublished = {\url{https://dumps.wikimedia.org/enwiki/latest/enwiki-latest-pages-articles.xml.bz2}},
  note = {Accessed 25 December 2026: file size 26,008,885,529 bytes}
}

@misc{swhcounters,
  title = {{Software Heritage archive counters (API /api/1/stat/counters/)}},
  author = {{Software Heritage}},
  year = {2026},
  howpublished = {\url{https://archive.softwareheritage.org/api/1/stat/counters/}},
  note = {Accessed 25 December 2026: 32,185,022,800 content objects; 468,334,784 origins}
}

@misc{finewebhf,
  title = {{HuggingFaceFW/fineweb dataset size (Hugging Face datasets-server /size)}},
  author = {{Hugging Face}},
  year = {2026},
  howpublished = {\url{https://huggingface.co/datasets/HuggingFaceFW/fineweb}},
  note = {Accessed 25 December 2026}
}

@misc{britannicaalex,
  title = {{How many papyrus rolls may the Library of Alexandria have held at its height?}},
  author = {{Encyclopaedia Britannica}},
  year = {2026},
  howpublished = {\url{https://www.britannica.com/place/How-many-papyrus-rolls-may-the-Library-of-Alexandria-have-held-at-its-height}},
  note = {Accessed 25 December 2026. Ancient estimates range from more than 200,000 to 700,000 rolls}
}

"""
entries.append(web.strip())
for k in ["oo2026genome", "oo2026development"]:
    audit[k] = {"source": "series preprint (own work)"}
web_sources = {
    "wikistats": "https://en.wikipedia.org/w/api.php?action=query&meta=siteinfo&siprop=statistics",
    "wikidumps": "https://dumps.wikimedia.org/enwiki/latest/enwiki-latest-pages-articles.xml.bz2",
    "swhcounters": "https://archive.softwareheritage.org/api/1/stat/counters/",
    "finewebhf": "https://huggingface.co/datasets/HuggingFaceFW/fineweb",
    "britannicaalex": "https://www.britannica.com/place/How-many-papyrus-rolls-may-the-Library-of-Alexandria-have-held-at-its-height",
}
for k, url in web_sources.items():
    audit[k] = {"source": "official web resource", "url": url, "accessed": "2026-12-25"}
open(os.path.join(P, "refs.bib"), "w").write("\n\n".join(entries) + "\n")
json.dump(audit, open(os.path.join(P, "verified_citations.json"), "w"), indent=1)
print("entries", len(re.findall(r"^@", "\n\n".join(entries), re.M)))
