#!/usr/bin/env python3
"""Look up DOIs on Crossref and save the returned metadata (audit trail for non-arXiv citations)."""
import json, sys, urllib.request, urllib.parse, os
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "crossref_meta.json")
db = json.load(open(OUT)) if os.path.exists(OUT) else {}
for arg in sys.argv[1:]:
    key, doi = arg.split("=", 1)
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    try:
        m = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "paper4-citation-check (mailto:none)"}), timeout=40))["message"]
    except Exception as e:
        print("FAIL", key, doi, e); continue
    rec = {"doi": m.get("DOI"), "title": (m.get("title") or [""])[0],
           "authors": [(a.get("given", "") + " " + a.get("family", "")).strip() for a in m.get("author", [])],
           "journal": (m.get("container-title") or [""])[0], "volume": m.get("volume"), "issue": m.get("issue"),
           "page": m.get("page"), "year": (m.get("issued", {}).get("date-parts") or [[None]])[0][0],
           "type": m.get("type"), "publisher": m.get("publisher")}
    db[key] = rec
    print("OK", key, "|", rec["doi"], "|", rec["title"], "|", rec["authors"][:8], "|", rec["journal"], rec["volume"], rec["page"], rec["year"], rec["type"])
json.dump(db, open(OUT, "w"), indent=1)
