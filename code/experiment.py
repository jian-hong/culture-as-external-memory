#!/usr/bin/env python3
"""Paper 4 experiment: measure compression of real public text and code samples.

Fetches a seeded random sample of English Wikipedia articles as plain text through the
Wikimedia API, and collects real open-source code from the local CPython standard library
(and, if reachable, a few permissively licensed public repositories' source files).
Each corpus sample is compressed as one concatenated stream with gzip -9, bzip2 -9,
xz -9e and zstd -19. Only aggregate measurements are kept; raw downloads are deleted.

Output: results/compression_measured.json
"""
import bz2, gzip, io, json, lzma, os, random, shutil, subprocess, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TMP = os.path.join(ROOT, "data", "tmp_downloads")
OUT = os.path.join(ROOT, "results", "compression_measured.json")
UA = "Paper4Research/1.0 (academic compression measurement)"
SEED = 42
N_WIKI = 400

def get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=timeout).read()

def wiki_api(params):
    params = dict(params, format="json", formatversion="2")
    return json.loads(get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)))

def fetch_wikipedia(n=N_WIKI):
    rng = random.Random(SEED)
    titles = []
    while len(titles) < n:
        r = wiki_api({"action": "query", "list": "random", "rnnamespace": 0, "rnlimit": 20, "rnfilterredir": "nonredirects"})
        titles += [p["title"] for p in r["query"]["random"]]
        time.sleep(0.5)
    titles = titles[:n]
    arts = []
    # Full-article extracts are limited to one page per request (exlimit=1), so fetch one title at a time.
    skipped = 0
    for ti in titles:
        r = wiki_api({"action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1, "titles": ti})
        pages = r["query"]["pages"]
        txt = pages[0].get("extract", "") if pages else ""
        if len(txt) > 200 and not pages[0].get("missing"):
            arts.append({"title": pages[0]["title"], "text": txt})
        else:
            skipped += 1
        time.sleep(0.15)
    print("wikipedia articles kept", len(arts), "skipped", skipped)
    return arts

def fetch_fineweb(n_docs=1500, pages=15, per_page=100):
    """Seeded sample of FineWeb documents (HuggingFaceFW/fineweb, sample-10BT config) via the
    public Hugging Face datasets-server rows API. Returns texts and GPT-2 token counts reported by the dataset."""
    rng = random.Random(SEED)
    total = 14868862
    offsets = sorted(rng.randrange(0, total - per_page) for _ in range(pages))
    docs = []
    for off in offsets:
        url = ("https://datasets-server.huggingface.co/rows?dataset=HuggingFaceFW/fineweb&config=sample-10BT"
               "&split=train&offset=%d&length=%d" % (off, per_page))
        for attempt in range(4):
            try:
                r = json.loads(get(url, timeout=90)); break
            except Exception as e:
                print("retry", off, e); time.sleep(5 * (attempt + 1))
        for row in r["rows"]:
            docs.append({"text": row["row"]["text"], "token_count": row["row"].get("token_count")})
        time.sleep(0.5)
    return docs[:n_docs], offsets

def collect_stdlib_code():
    lib = os.path.dirname(os.__file__)
    files = []
    for dp, dn, fn in os.walk(lib):
        if "site-packages" in dp or "test" in dp.split(os.sep) or "__pycache__" in dp:
            continue
        for f in fn:
            if f.endswith(".py"):
                files.append(os.path.join(dp, f))
    files.sort()
    out = []
    for f in files:
        try:
            out.append({"name": os.path.relpath(f, lib), "text": open(f, encoding="utf-8").read()})
        except Exception:
            pass
    return out, sys.version.split()[0]

def zstd_compress(data: bytes) -> int:
    p = subprocess.run(["zstd", "-19", "-q", "-c"], input=data, stdout=subprocess.PIPE, check=True)
    return len(p.stdout)

def measure(name, texts, sep="\n\n"):
    joined = sep.join(texts)
    raw = joined.encode("utf-8")
    chars = len(joined)
    res = {
        "n_docs": len(texts),
        "chars": chars,
        "utf8_bytes": len(raw),
        "words": len(joined.split()),
        "gzip9_bytes": len(gzip.compress(raw, compresslevel=9, mtime=0)),
        "bzip2_9_bytes": len(bz2.compress(raw, compresslevel=9)),
        "xz9e_bytes": len(lzma.compress(raw, preset=9 | lzma.PRESET_EXTREME)),
        "zstd19_bytes": zstd_compress(raw),
    }
    for k in ["gzip9", "bzip2_9", "xz9e", "zstd19"]:
        res[k + "_ratio"] = res["utf8_bytes"] / res[k + "_bytes"]
        res[k + "_bits_per_char"] = 8 * res[k + "_bytes"] / chars
        res[k + "_bits_per_byte"] = 8 * res[k + "_bytes"] / len(raw)
    best = min(["gzip9", "bzip2_9", "xz9e", "zstd19"], key=lambda k: res[k + "_bytes"])
    res["best_codec"] = best
    res["best_bits_per_char"] = res[best + "_bits_per_char"]
    res["best_bits_per_byte"] = res[best + "_bits_per_byte"]
    res["best_ratio"] = res[best + "_ratio"]
    print(name, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()}))
    return res

def fold_spread(texts, k=10, sep="\n\n", seed=SEED):
    """Split documents into k random disjoint folds, compress each fold's stream separately, and
    report the spread of bits/char across folds. (A with-replacement bootstrap is not valid for
    compression, because duplicated documents cost almost nothing to encode.)"""
    rng = random.Random(seed)
    idx = list(range(len(texts))); rng.shuffle(idx)
    out = {}
    for codec in ["xz9e", "bzip2_9", "zstd19"]:
        vals = []
        for f in range(k):
            part = [texts[i] for i in idx[f::k]]
            joined = sep.join(part)
            raw = joined.encode("utf-8")
            if codec == "xz9e":
                c = len(lzma.compress(raw, preset=9 | lzma.PRESET_EXTREME))
            elif codec == "bzip2_9":
                c = len(bz2.compress(raw, compresslevel=9))
            else:
                c = zstd_compress(raw)
            vals.append(8 * c / len(joined))
        m = sum(vals) / k
        sd = (sum((v - m) ** 2 for v in vals) / (k - 1)) ** 0.5
        out[codec] = {"k": k, "mean": m, "sd": sd, "min": min(vals), "max": max(vals)}
    return out

def main():
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    t0 = time.time()
    out = {"seed": SEED, "date": time.strftime("%Y-%m-%d %H:%M %Z")}
    stats = wiki_api({"action": "query", "meta": "siteinfo", "siprop": "statistics"})["query"]["statistics"]
    out["wikipedia_siteinfo"] = stats
    arts = fetch_wikipedia()
    # save raw temporarily (deleted at the end)
    with open(os.path.join(TMP, "wiki_sample.json"), "w") as f:
        json.dump(arts, f)
    wtexts = [a["text"] for a in arts]
    out["wikipedia_plaintext"] = measure("wikipedia_plaintext", wtexts)
    out["wikipedia_plaintext"]["sample_titles_first10"] = [a["title"] for a in arts[:10]]
    out["wikipedia_plaintext"]["fold_spread"] = fold_spread(wtexts)

    code, pyver = collect_stdlib_code()
    ctexts = [c["text"] for c in code]
    out["python_stdlib_code"] = measure("python_stdlib_code", ctexts, sep="\n")
    out["python_stdlib_code"]["python_version"] = pyver
    out["python_stdlib_code"]["fold_spread"] = fold_spread(ctexts, sep="\n")

    fw, fw_offsets = fetch_fineweb()
    with open(os.path.join(TMP, "fineweb_sample.json"), "w") as f:
        json.dump(fw, f)
    ftexts = [d["text"] for d in fw]
    out["fineweb_web_text"] = measure("fineweb_web_text", ftexts)
    tok = sum(d["token_count"] or 0 for d in fw)
    out["fineweb_web_text"]["gpt2_tokens_reported"] = tok
    out["fineweb_web_text"]["chars_per_gpt2_token"] = sum(len(x) for x in ftexts) / tok
    out["fineweb_web_text"]["utf8_bytes_per_gpt2_token"] = sum(len(x.encode()) for x in ftexts) / tok
    out["fineweb_web_text"]["sample_offsets"] = fw_offsets
    out["fineweb_web_text"]["fold_spread"] = fold_spread(ftexts)

    # per-document (small-file) compression: compress each doc alone, sum sizes (header overhead included)
    for key, texts in [("wikipedia_plaintext", wtexts), ("python_stdlib_code", ctexts), ("fineweb_web_text", ftexts)]:
        tot_raw = sum(len(t.encode()) for t in texts)
        tot_xz = sum(len(lzma.compress(t.encode(), preset=9 | lzma.PRESET_EXTREME)) for t in texts)
        out[key]["per_doc_xz_ratio"] = tot_raw / tot_xz

    shutil.rmtree(TMP, ignore_errors=True)
    out["tmp_deleted"] = not os.path.exists(TMP)
    out["seconds"] = round(time.time() - t0, 1)
    json.dump(out, open(OUT, "w"), indent=1)
    print("wrote", OUT, "tmp_deleted", out["tmp_deleted"], "seconds", out["seconds"])

if __name__ == "__main__":
    main()
