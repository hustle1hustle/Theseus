#!/usr/bin/env python3
"""Step 3a. Contact sheets for the agent to look at.

Tiles of 20 photos (5 x 4), each captioned with a short id, venue and date, so a
vision model can identify many works per look. Sheets go to a temp folder outside
the repo and should be deleted after the visual pass.

Usage: python3 scripts/make_contact_sheets.py [--only unlabeled|all] [--tmp /tmp/taste_sheets]
Needs: pip install pillow
"""
import argparse, json, os
from PIL import Image, ImageDraw, ImageFont, ImageOps

ap = argparse.ArgumentParser()
ap.add_argument("--index", default="data/index.jsonl")
ap.add_argument("--done", default="data/artworks.jsonl", help="skip ids already identified")
ap.add_argument("--only", default="unlabeled", choices=["unlabeled", "all"])
ap.add_argument("--tmp", default="/tmp/taste_sheets")
ap.add_argument("--tile", type=int, default=300)
a = ap.parse_args()

rows = [json.loads(l) for l in open(a.index)]
done = set()
if os.path.exists(a.done):
    done = {json.loads(l)["id"] for l in open(a.done) if l.strip()}
rows = [r for r in rows if r.get("image") and r.get("art", True) and r["id"] not in done and (a.only == "all" or not r["label_like"])]
os.makedirs(a.tmp, exist_ok=True)
T, CAP = a.tile, 34
try:
    font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 13)
except Exception:
    font = ImageFont.load_default()
manifest = []
for s in range(0, len(rows), 20):
    batch = rows[s:s + 20]
    sheet = Image.new("RGB", (5 * T, 4 * (T + CAP)), (16, 16, 18))
    d = ImageDraw.Draw(sheet)
    for i, r in enumerate(batch):
        x, y = (i % 5) * T, (i // 5) * (T + CAP)
        try:
            im = ImageOps.exif_transpose(Image.open(r["image"])).convert("RGB")
            im.thumbnail((T - 6, T - 6))
            sheet.paste(im, (x + (T - im.width) // 2, y + (T - im.height) // 2))
        except Exception as e:
            d.text((x + 8, y + 8), f"unreadable: {e}"[:40], fill=(200, 80, 80), font=font)
        sid = r["id"][:8]
        cap = f"{sid} · {(r.get('venue') or r.get('city') or '')[:22]} · {(r.get('date') or '')[:10]}"
        d.text((x + 6, y + T + 8), cap, fill=(220, 220, 220), font=font)
        manifest.append({"sheet": s // 20 + 1, "tile": i + 1, "short": sid, "id": r["id"]})
    sheet.save(os.path.join(a.tmp, f"sheet_{s // 20 + 1:04d}.jpg"), quality=85)
with open(os.path.join(a.tmp, "manifest.jsonl"), "w") as f:
    for m in manifest:
        f.write(json.dumps(m) + "\n")
print(f"{len(rows)} photos → {(len(rows) + 19) // 20} sheets in {a.tmp}")
