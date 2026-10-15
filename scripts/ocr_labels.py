#!/usr/bin/env python3
"""Step 2. Re-read wall-label photos with Apple Vision OCR (on device).

Apple's index stores recognised words unordered. Labels need ordered lines to
parse artist, dates, title, year and medium, so label-like photos are re-OCR'd.

Output: data/labels.jsonl  {id, date, venue, lines:[...], prev_id, next_id}
prev_id/next_id are the art photos taken right before and after the label in
the same visit, usually the work the label belongs to. The agent parses the
lines (rules vary by museum and language) and writes artworks.jsonl.

Usage: python3 scripts/ocr_labels.py
Needs: pip install ocrmac   (macOS only)
"""
import json
from ocrmac import ocrmac

rows = [json.loads(l) for l in open("data/index.jsonl")]
by_visit = {}
for r in rows:
    by_visit.setdefault(r.get("visit"), []).append(r)
out = open("data/labels.jsonl", "w")
n = 0
for r in rows:
    if not r["label_like"] or not r.get("image"):
        continue
    try:
        res = ocrmac.OCR(r["image"], language_preference=["en-US", "de-DE", "fr-FR", "es-ES", "it-IT", "pt-PT"]).recognize()
    except Exception as e:
        print("skip", r["id"][:8], e)
        continue
    # sort top-to-bottom, left-to-right (Vision boxes are bottom-left origin)
    lines = [t for t, conf, box in sorted(res, key=lambda x: (-round(x[2][1] + x[2][3], 2), x[2][0])) if conf > 0.3]
    v = by_visit.get(r.get("visit"), []) if r.get("visit") else []
    i = next((k for k, x in enumerate(v) if x["id"] == r["id"]), None)
    nb = lambda k: v[k]["id"] if i is not None and 0 <= k < len(v) and not v[k]["label_like"] else None
    out.write(json.dumps({"id": r["id"], "date": r["date"], "venue": r.get("venue"), "city": r.get("city"),
                          "lines": lines, "prev_id": nb(i - 1) if i is not None else None,
                          "next_id": nb(i + 1) if i is not None else None}, ensure_ascii=False) + "\n")
    n += 1
print(f"labels read: {n} → data/labels.jsonl")
