#!/usr/bin/env python3
import json, sys, time, urllib.request, urllib.parse
for q in sys.argv[1:]:
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({"query.bibliographic": q, "rows": 3})
    try:
        items = json.load(urllib.request.urlopen(url, timeout=40))["message"]["items"]
    except Exception as e:
        print("FAIL", q, e); continue
    print("##", q)
    for m in items:
        print("  ", m.get("DOI"), "|", (m.get("title") or [""])[0], "|", [a.get("given", "") + " " + a.get("family", "") for a in m.get("author", [])][:4], "|", m.get("container-title"), m.get("volume"), m.get("page"), (m.get("issued", {}).get("date-parts")), m.get("type"))
    time.sleep(2)
