#!/usr/bin/env python3
"""Step 6. Build map/data.json for the viewer from artworks.jsonl (+ links.jsonl).

Nodes: countries (c), cities (p), venues (v), artists (a), works (w), movements (m),
plus anything links.jsonl introduces: motifs (t), sound (s), screen (f), objects (x).
Edges: loc (place), lin (author / teacher / circle), mov (movement), cite (reference),
rhy (shared motif or technique, drawn dotted).

Usage: python3 scripts/build_map_data.py [--with-dates]
"""
import argparse, collections, json, os, re, unicodedata

ap = argparse.ArgumentParser()
ap.add_argument("--artworks", default="data/artworks.jsonl")
ap.add_argument("--index", default="data/index.jsonl")
ap.add_argument("--links", default="data/links.jsonl")
ap.add_argument("--out", default="map/data.json")
ap.add_argument("--with-dates", action="store_true", help="show visit months (private use only; they reveal when you were where)")
ap.add_argument("--min-venue", type=int, default=2)
a = ap.parse_args()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()).strip("_")[:60]

def load(p):
    return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []

arts = load(a.artworks)
idx = {r["id"]: r for r in load(a.index)}
links = load(a.links)
if not arts:
    raise SystemExit("no artworks.jsonl yet")

nodes, edges, have = {}, [], set()
def node(id, label, type, src="g", w=1, note="", **kw):
    if id not in nodes:
        nodes[id] = dict(id=id, label=label, type=type, src=src, w=w, note=note, **kw)
    return nodes[id]
def edge(x, y, kind, note=""):
    if x == y or (x, y, kind) in have or (y, x, kind) in have:
        return
    have.add((x, y, kind)); edges.append([x, y, kind, note])

UNK = re.compile(r"unknown|anonymous|unidentified|^none$", re.I)
month = lambda d: (d or "")[:7] or None

# places
city_geo = collections.defaultdict(list)
for w in arts:
    r = idx.get(w.get("id"), {})
    for k in ("country", "city"):
        if not w.get(k) and r.get(k):
            w[k] = r[k]
    if not w.get("venue") and r.get("venue"):
        w["venue"] = r["venue"]
    if w.get("city") and r.get("lat") is not None:
        city_geo[w["city"]].append((r["lat"], r["lon"]))

country_n = collections.Counter(w.get("country") for w in arts if w.get("country"))
country_m = collections.defaultdict(set)
city_country = {}
for w in arts:
    if w.get("country"):
        country_m[w["country"]].add(month(w.get("date")))
    if w.get("city") and w.get("country"):
        city_country.setdefault(w["city"], w["country"])
for c, n in country_n.items():
    ms = sorted(m for m in country_m[c] if m)
    node("c_" + slug(c), c, "c", w=max(4, n // 6), photos=n, note=f"{n} artworks",
         frm=None if (not a.with_dates) or not ms else ms[0], to=None if (not a.with_dates) or not ms else ms[-1])
for city, c in city_country.items():
    pts = city_geo.get(city)
    if not pts:
        continue  # no GPS for this city; it stays out of the atlas but works still count
    # rounded to ~10 km: enough for the atlas, never a street address
    la = round(sum(p[0] for p in pts) / len(pts), 1); lo = round(sum(p[1] for p in pts) / len(pts), 1)
    node("p_" + slug(city), city, "p", w=3, lat=la, lon=lo, country=c)
    edge("p_" + slug(city), "c_" + slug(c), "loc")

V = collections.defaultdict(list)
for w in arts:
    if w.get("venue") and w.get("city") and w["venue"] != w["city"]:
        V[(w["venue"], w["city"])].append(w)
VEN = {}
for (vn, city), ws in V.items():
    if len(ws) < a.min_venue or "p_" + slug(city) not in nodes:
        continue
    vid = "v_" + slug(vn); VEN[vn] = vid
    pal = collections.Counter(c.lower() for w in ws for c in (w.get("palette") or []))
    typ = collections.Counter(w.get("type") for w in ws if w.get("type"))
    ms = sorted(m for m in (month(w.get("date")) for w in ws) if m)
    when = "" if (not a.with_dates) or not ms else (f" · {ms[0]}" if ms[0] == ms[-1] else f" · {ms[0]} to {ms[-1]}")
    node(vid, vn, "v", w=len(ws), photos=len(ws), city=city, note=f"{city} · {len(ws)} photos{when}",
         palette=[c for c, _ in pal.most_common(4)], types=[t for t, _ in typ.most_common(3)],
         frm=None if (not a.with_dates) or not ms else ms[0], to=None if (not a.with_dates) or not ms else ms[-1])
    edge(vid, "p_" + slug(city), "loc")

# artists, works, movements
A = collections.defaultdict(list)
for w in arts:
    if w.get("artist") and not UNK.search(w["artist"]):
        A[w["artist"]].append(w)
mov_n = collections.Counter(w.get("movement") for w in arts if w.get("movement"))
for name, ws in A.items():
    aid = "a_" + slug(name)
    life = next((w.get("life") for w in ws if w.get("life")), None)
    mv = collections.Counter(w.get("movement") for w in ws if w.get("movement")).most_common(1)
    titles = collections.Counter(w.get("title") for w in ws if w.get("title"))
    node(aid, name, "a", w=len(ws), note=" · ".join(x for x in [life, mv[0][0] if mv else None] if x),
         works=[t for t, _ in titles.most_common(6)])
    for vn in {w.get("venue") for w in ws}:
        if vn in VEN:
            edge(aid, VEN[vn], "loc", "seen here")
    if mv and mov_n[mv[0][0]] >= 3:
        mid = "m_" + slug(mv[0][0]); node(mid, mv[0][0], "m", w=mov_n[mv[0][0]])
        edge(aid, mid, "mov")
    for t, n in titles.items():
        if n >= 2:  # works you photographed more than once
            wid = "w_" + slug(name + " " + t)
            node(wid, t, "w", w=n, note=f"{name}. {n} photos")
            edge(wid, aid, "lin", "author")
            vn = collections.Counter(w.get("venue") for w in ws if w.get("title") == t).most_common(1)[0][0]
            if vn in VEN:
                edge(wid, VEN[vn], "loc")

# links.jsonl: {"a": "...", "b": "...", "kind": "lin|mov|cite|rhy|loc", "note": "...",
#               "a_type": "a|w|m|t|s|f|x|v|p", "b_type": ..., "a_src": "g|l|o", "b_src": ...}
by_label = {}
for n in nodes.values():
    by_label.setdefault(n["label"].lower(), n["id"])
def ref(name, type_, src):
    k = name.lower()
    if k in by_label:
        return by_label[k]
    nid = (type_ or "x") + "_" + slug(name)
    node(nid, name, type_ or "x", src=src or "o"); by_label[k] = nid
    return nid
for L in links:
    x = ref(L["a"], L.get("a_type"), L.get("a_src")); y = ref(L["b"], L.get("b_type"), L.get("b_src"))
    edge(x, y, L.get("kind", "rhy"), L.get("note", ""))

deg = collections.Counter()
for x, y, *_ in edges:
    deg[x] += 1; deg[y] += 1
for k in [k for k in nodes if deg[k] == 0]:
    del nodes[k]
edges = [e for e in edges if e[0] in nodes and e[1] in nodes]
# keep the main connected component; small islands float off-screen in the graph
adj = collections.defaultdict(set)
for x, y, *_ in edges:
    adj[x].add(y); adj[y].add(x)
seen, comps = set(), []
for k in nodes:
    if k in seen: continue
    comp, stack = [], [k]; seen.add(k)
    while stack:
        u = stack.pop(); comp.append(u)
        for v in adj[u]:
            if v not in seen: seen.add(v); stack.append(v)
    comps.append(comp)
comps.sort(key=len, reverse=True)
dropped = [nodes[k]["label"] for c in comps[1:] for k in c]
if dropped:
    print(f"left out {len(dropped)} nodes not connected to the rest (link them in links.jsonl to bring them in):", ", ".join(dropped[:20]))
keep = set(comps[0]) if comps else set()
nodes = {k: v for k, v in nodes.items() if k in keep}
edges = [e for e in edges if e[0] in keep and e[1] in keep]

# stats for the anatomy view
pal = collections.Counter(c.lower() for w in arts for c in (w.get("palette") or []))
typ = collections.Counter((w.get("type") or "other") for w in arts)
txt = lambda w: " ".join(str(w.get(k) or "") for k in ("title", "subject", "notes")).lower()
AN = {"horse": r"horses?", "lion": r"lions?", "bull": r"bulls?", "bird": r"birds?|eagles?|owls?|doves?|swans?|parrots?",
      "serpent": r"serpents?|snakes?", "dog": r"dogs?|hounds?", "cat": r"cats?", "deer": r"deer|stags?",
      "fish": r"fish(es)?", "dragon": r"dragons?", "elephant": r"elephants?", "bear": r"bears?", "butterfly": r"butterfl(y|ies)",
      "tiger": r"tigers?", "monkey": r"monkeys?|apes?", "hare": r"hares?|rabbits?"}
animals = sorted(((k, sum(1 for w in arts if re.search(rf"\b({v})\b", txt(w)))) for k, v in AN.items()), key=lambda x: -x[1])
def era(w):
    s = (str(w.get("period") or "") + " " + str(w.get("year") or "")).lower()
    if re.search(r"geolog|fossil|mesozoic|pleistocene|jurassic|cretaceous|million", s): return "deep time"
    if re.search(r"\bbc\b|bce|egypt|dynast|ptolem", s): return "antiquity"
    y = re.search(r"\b(1\d{3}|20\d{2})\b", s); m = re.search(r"(\d{1,2})(st|nd|rd|th)\b", s)
    c = int(y.group(1)) // 100 + 1 if y else (int(m.group(1)) if m else None)
    if c is None: return "antiquity" if re.search(r"\bad\b|roman|antiq", s) else None
    return "antiquity" if c <= 5 else "medieval" if c <= 14 else f"{c}{'st' if c == 21 else 'th'} c."
ER = collections.Counter(e for e in map(era, arts) if e)
ORDER = ["deep time", "antiquity", "medieval"] + [f"{c}{'st' if c == 21 else 'th'} c." for c in range(15, 22)]
stats = {"palette": pal.most_common(28), "types": typ.most_common(), "animals": [x for x in animals if x[1]],
         "eras": [[k, ER.get(k, 0)] for k in ORDER], "rows": len(arts),
         "artists": [[n, len(ws)] for n, ws in sorted(A.items(), key=lambda x: -len(x[1]))][:24]}
os.makedirs(os.path.dirname(a.out), exist_ok=True)
data = {"nodes": list(nodes.values()), "edges": edges, "stats": stats}
json.dump(data, open(a.out, "w"), ensure_ascii=False)
with open(os.path.join(os.path.dirname(a.out), "data.js"), "w") as f:  # lets map/index.html open straight from disk
    f.write("window.TASTE_DATA=" + json.dumps(data, ensure_ascii=False) + ";\n")
print(f"{len(nodes)} nodes, {len(edges)} edges → {a.out}")
print(collections.Counter(n["type"] for n in nodes.values()))
