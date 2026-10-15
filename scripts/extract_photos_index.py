#!/usr/bin/env python3
"""Step 1. Read Apple Photos' on-device search index and list every art photo.

Read-only: copies Photos.sqlite and search/psi.sqlite (with -wal/-shm) into
data/db/ and reads only the copies. Never writes to the Photos library.

Output: data/index.jsonl, one line per art photo:
  id, date, lat, lon, country, city, venue, place, scene, text, label_like, art, visit, image
Screenshots are skipped.
and data/visits.csv.

Usage: python3 scripts/extract_photos_index.py [--library PATH]
"""
import argparse, collections, csv, datetime, json, os, re, shutil, sqlite3, struct, uuid

ART = {"Art", "Painting", "Statue", "Drawing", "Modern Art", "Sculpture", "Portrait", "Carving",
       "Stone Carving", "Sketch", "Bronze Sculpture", "Mural", "Self-Portrait", "Picture Frame",
       "Frame", "Graffiti", "Performance Art", "Mosaic", "Stained Glass", "Fresco"}
SKIP = {"Selfie", "Document", "Screenshot", "Receipt", "Passport", "Ticket", "Credit Card"}
MUSEUM_CATS = {"Art Museum", "Museum", "Modern Art Museum", "History Museum", "Art Gallery",
               "Art Center", "Science Museum", "Natural History Museum", "Landmark",
               "Place of Worship", "Performing Arts Center", "National Monument"}
LABEL_WORDS = re.compile(r"\b(oil|canvas|leinwand|huile|óleo|olio|tempera|bronze|marble|marmor|"
                         r"watercolou?r|aquarell|gouache|charcoal|ink|etching|woodcut|lithograph|"
                         r"inv\.|sammlung|collection|colección|coleção|courtesy|on loan)\b", re.I)
YEAR = re.compile(r"\b1[3-9]\d\d\b|\b20[0-2]\d\b")
# psi.sqlite group categories observed on macOS 14–15
CAT = {"text": 1203, "scene": (1500, 1501), "biz": 1700, "bizcat": 1701,
       "poi": (1, 1520, 9, 4), "city": (5, 7), "region": 10, "country": 12}
EPOCH = datetime.datetime(2001, 1, 1)


ADMIN = re.compile(r"Métropole|Metropole|District|Arr\.|Arrondissement|^CA |^CC |Communaut|County|Municipal|Region|Province|Prefecture|Kreis", re.I)


def pick_city(names):
    """Apple stores several admin levels as 'city'; prefer the plain city name."""
    names = sorted(n for n in names if n)
    plain = [n for n in names if not ADMIN.search(n)]
    return (min(plain, key=len) if plain else (names[0] if names else None))


def copy_db(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for suf in ("", "-wal", "-shm"):
        if os.path.exists(src + suf):
            shutil.copy2(src + suf, dst + suf)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--library", default=os.path.expanduser("~/Pictures/Photos Library.photoslibrary"))
    ap.add_argument("--out", default="data")
    ap.add_argument("--gap-min", type=int, default=90)
    a = ap.parse_args()
    lib = a.library
    if not os.path.isdir(lib):
        raise SystemExit(f"Photos library not found: {lib}")
    dbdir = os.path.join(a.out, "db")
    try:
        copy_db(os.path.join(lib, "database", "Photos.sqlite"), os.path.join(dbdir, "Photos.sqlite"))
        copy_db(os.path.join(lib, "database", "search", "psi.sqlite"), os.path.join(dbdir, "psi.sqlite"))
    except PermissionError:
        raise SystemExit("Permission denied. Give your terminal Full Disk Access: System Settings → "
                         "Privacy & Security → Full Disk Access, then restart the terminal.")
    P = sqlite3.connect(os.path.join(dbdir, "Photos.sqlite"))
    S = sqlite3.connect(os.path.join(dbdir, "psi.sqlite"))

    assets = {}
    # screenshots (chats, tickets, screens) are skipped outright, whatever Apple tagged them as
    for u, d, la, lo in P.execute("select ZUUID, ZDATECREATED, ZLATITUDE, ZLONGITUDE from ZASSET "
                                  "where ZTRASHEDSTATE=0 and coalesce(ZISDETECTEDSCREENSHOT, 0)=0"):
        ok = la is not None and -90 <= la <= 90 and lo is not None and -180 <= lo <= 180 and not (la == 0 and lo == 0)
        assets[u] = (EPOCH + datetime.timedelta(seconds=d) if d else None, la if ok else None, lo if ok else None)

    rid2uuid = {}
    for rid, u0, u1 in S.execute("select rowid, uuid_0, uuid_1 from assets"):
        raw = struct.pack("<qq", u0, u1)
        for conv in (lambda r: uuid.UUID(bytes=r), lambda r: uuid.UUID(bytes_le=r)):
            u = str(conv(raw)).upper()
            if u in assets:
                rid2uuid[rid] = u
                break

    flat = lambda c: c if isinstance(c, tuple) else (c,)
    wanted = sorted({x for v in CAT.values() for x in flat(v)})
    G = collections.defaultdict(lambda: collections.defaultdict(set))
    q = f"select g.category, g.content_string, ga.assetid from groups g join ga on ga.groupid=g.rowid where g.category in ({','.join('?'*len(wanted))})"
    for cat, s, aid in S.execute(q, wanted):
        G[aid][cat].add((s or "").strip("\x00").strip())

    def get(g, key):
        out = set()
        for c in flat(CAT[key]):
            out |= g.get(c, set())
        return out

    # local derivatives: prefer the largest jpeg per asset (originals of older photos may live only in iCloud)
    images = {}
    for root, _, files in os.walk(os.path.join(lib, "resources", "derivatives")):
        for fn in files:
            if fn.lower().endswith((".jpeg", ".jpg")) and len(fn) > 36:
                u = fn[:36].upper(); full = os.path.join(root, fn)
                try: sz = os.path.getsize(full)
                except OSError: continue
                if u not in images or sz > images[u][1]: images[u] = (full, sz)
    images = {k: v[0] for k, v in images.items()}

    rows = []
    for aid, g in G.items():
        u = rid2uuid.get(aid)
        if not u:
            continue
        scene = get(g, "scene")
        text = sorted(get(g, "text"))
        joined = " ".join(text)
        # wall labels are often tagged "Document" or "Text", not "Art": keep strict label candidates too
        strict_label = bool(YEAR.search(joined) and LABEL_WORDS.search(joined))
        if scene & (SKIP - {"Document"}):
            continue
        if not scene & ART and not strict_label:
            continue
        if "Document" in scene and not strict_label:
            continue
        d, la, lo = assets[u]
        biz = sorted(get(g, "biz"))
        venue = biz[0] if biz and get(g, "bizcat") & MUSEUM_CATS else None
        poi = sorted(get(g, "poi"))
        img = images.get(u)
        rows.append({
            "id": u, "date": d.isoformat(timespec="seconds") if d else None, "lat": la, "lon": lo,
            "country": next(iter(sorted(get(g, "country"))), None),
            "city": pick_city(g.get(5, set()) or g.get(7, set())),
            "venue": venue or (poi[0] if poi else None), "place": poi,
            "scene": sorted(scene), "text": text[:80],
            "label_like": strict_label or bool(YEAR.search(joined) and len(text) >= 6),
            "art": bool(scene & ART),
            "image": img,
        })
    rows.sort(key=lambda r: r["date"] or "")

    # visits: art photos chained with gaps under N minutes, at least 4 photos
    visits, cur = [], []
    for r in rows:
        if not r["date"] or not r["art"]:
            continue
        t = datetime.datetime.fromisoformat(r["date"])
        if cur and (t - cur[-1][0]).total_seconds() > a.gap_min * 60:
            visits.append(cur); cur = []
        cur.append((t, r))
    if cur:
        visits.append(cur)
    vid = 0
    with open(os.path.join(a.out, "visits.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["visit", "start", "photos", "venue", "city", "country"])
        for v in visits:
            if len(v) < 4:
                continue
            vid += 1
            mc = lambda k: collections.Counter(r[k] for _, r in v if r[k]).most_common(1)
            for _, r in v:
                r["visit"] = vid
            w.writerow([vid, v[0][0].isoformat(timespec="minutes"), len(v),
                        (mc("venue") or [[None]])[0][0], (mc("city") or [[None]])[0][0], (mc("country") or [[None]])[0][0]])
    # attach non-art label candidates to the visit they were taken in (±10 min), drop the rest
    spans = [(v[0][0] - datetime.timedelta(minutes=10), v[-1][0] + datetime.timedelta(minutes=10), v[0][1].get("visit")) for v in visits if len(v) >= 4]
    kept = []
    for r in rows:
        if r["art"]:
            kept.append(r); continue
        t = datetime.datetime.fromisoformat(r["date"]) if r["date"] else None
        hit = next((vid_ for s0, s1, vid_ in spans if t and s0 <= t <= s1), None)
        if hit:
            r["visit"] = hit; kept.append(r)
    rows = kept
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "index.jsonl"), "w") as f:
        for r in rows:
            r.setdefault("visit", None)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    n_img = sum(1 for r in rows if r["image"])
    print(f"art photos: {sum(r['art'] for r in rows)}  wall-label candidates: {sum(r['label_like'] for r in rows)}  with local image: {n_img}  visits: {vid}")
    print("countries:", collections.Counter(r["country"] for r in rows if r["country"]).most_common(12))


if __name__ == "__main__":
    main()
