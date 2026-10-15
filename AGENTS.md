# AGENTS.md: build a theseus from a photo library

You are a coding agent (Claude Code, Codex, Cursor, Gemini CLI…) running on the user's Mac. Your job: turn the art in their Apple Photos library into **`theseus.md`** (a palette of names that any AI can read) and a **map** (an interactive graph, atlas and anatomy). When the user says "build my theseus", this is the whole job.

Read this whole file before you start. Work step by step, report after each step in two or three lines, and keep going unless a step below says to stop and ask.

## The one idea to keep

The art someone stops to photograph is a record of their taste. Your job is to **read** that record, not to judge it.

- Everything they photographed counts. Never rank works against each other and never ask the user to pick between two works.
- **Do not write conclusions or style rules** ("you like dark backgrounds with gold"). Write a palette: names, works, places, movements, materials, colours, one-offs. Future models will interpret it from their own angle.
- Links between nodes are **art-history facts** (author, teacher and pupil, group, place, reference). Shared motifs or techniques are allowed only as `rhy` links, which the viewer draws dotted.

## Hard rules

1. **Local only.** No uploads, no external APIs, no web search with the user's photos or data. The model looking at contact sheets is you, in this session.
2. **Never modify the Photos library.** `scripts/extract_photos_index.py` copies the databases into `data/db/` and reads the copies. Image files are opened read-only. Never trigger iCloud downloads.
3. **Skip people and private documents.** Never open, describe, store or caption photos that are mainly of people (friends, partners, kids, the user), or IDs, passports, tickets, receipts, bank cards, chats, screens, QR codes. If a tile is one of these, skip it silently. Artworks, objects, architecture and museum wall labels only.
4. **Temporary images stay outside the repo.** Contact sheets go to `/tmp/taste_sheets/` and are deleted at the end. Never commit `data/`.
5. **Ask before sharing.** The atlas reveals where and when the user has been. The map shows countries, cities and venues but no dates by default. Visit months are opt-in (`--with-dates`) and only for private use; never turn them on for anything that will be shared.

## Setup

```bash
python3 -m pip install -r requirements.txt   # pillow, ocrmac
```

The terminal needs **Full Disk Access** to read the Photos library: System Settings → Privacy & Security → Full Disk Access → add the terminal app, then restart it. If step 1 fails with "Permission denied", **stop and ask the user** to do this.

If the library is not at `~/Pictures/Photos Library.photoslibrary`, ask the user for its path.

## Step 1: index the art

```bash
python3 scripts/extract_photos_index.py
```

This reads Apple's on-device search index (`database/search/psi.sqlite`): scene labels, Live Text, places and business names. It keeps photos tagged as art, chains them into visits (gaps under 90 minutes, at least 4 photos), and writes `data/index.jsonl` and `data/visits.csv`.

Report: number of art photos, how many have a local image, label-like photos, visits, top countries.

Notes:
- Only photos whose derivatives are on disk have an `image`. Older photos may live only in iCloud; skip them, do not download.
- psi categories (macOS 14–15): 1203 Live Text, 1500/1501 scene labels, 1700 business name, 1701 business category, 1/1520/9/4 points of interest, 5/7 city, 10 region, 12 country. If a future macOS changes them, inspect `select category, count(*) from groups group by 1` and adapt.

## Step 2: read the wall labels

```bash
python3 scripts/ocr_labels.py
```

Wall labels are ground truth. For each line group in `data/labels.jsonl`, parse **artist, life dates, title, year, medium, collection or museum**. Labels come in many languages. Use your knowledge of the venue's conventions. Pair the label with `prev_id` or `next_id` (the photo taken just before or after it), choosing the one that matches what the label describes.

Write one line per artwork photo to `data/artworks.jsonl` with `"source": "label"` (schema in `docs/schema.md`). The label photo itself is not an artwork.

## Step 3: look at everything else

```bash
python3 scripts/make_contact_sheets.py
```

Open each sheet in `/tmp/taste_sheets/` and look at it. Each tile has a short id, venue and date. Use the venue and date to narrow it down: a tile from a museum on a given day is probably from that season's collection display or a temporary show there.

For every artwork tile, append a line to `data/artworks.jsonl` with `"source": "visual"`:

- `artist` and `title` only if you recognise the work, with `confidence` high, medium or low. If unsure, leave them empty. A wrong name is worse than none.
- Always: `movement`, `period`, `medium`, `type`, `subject` (a few words), `palette` (3 colour words from the list in the schema), `does` (what the work does, a few words: "contour over colour", "body under strain", "cosmic diagram").
- Skip non-art tiles and anything rule 3 excludes.

Venue names come from Apple's place index and can be wrong (a shop or café next to the museum, or several spellings of one museum). Normalise `venue` in `artworks.jsonl` to the real institution's usual name, using the photos themselves and the date. Map `short` ids back to full ids with `/tmp/taste_sheets/manifest.jsonl`. Work in batches of about 10 sheets and save after each batch, so a crash loses little. Report progress every 10 sheets.

For a large library, do the venues with the most photos first. If the user is short on time, a first pass over the top 30 visits already gives a strong map.

## Step 4: theseus.md

Write `data/theseus.md`, the file the user will give to other AIs. Use `examples/theseus.example.md` as the shape:

- a short header that says what it is and that it is a palette, not a profile;
- counts (artworks, venues, countries, top media);
- artists grouped by movement or school, with photo counts and a few works each; mark label-confirmed names ●, recognised names ◐, inferred ○;
- places: countries, cities, venues with counts;
- palette, materials and subjects as plain lists of words;
- edges: the one-offs that do not fit any group. They matter;
- no conclusions, no rules, no rankings.

## Step 5: the links

Write `data/links.jsonl`, one object per line: `{"a": "...", "b": "...", "kind": "lin|mov|cite|rhy|loc", "note": "...", "a_type": "...", "b_type": "...", "a_src": "...", "b_src": "..."}`.

- `lin`: teacher and pupil, workshop, partners, patron, author of a work. `mov`: member of a group or movement. `cite`: one work refers to another (an illustration of a poem, a symphony behind a frieze). `loc`: a place. `rhy`: shared motif or technique (dotted).
- Only facts you are confident about. Every `note` should be checkable ("Bourdelle was Rodin's assistant").
- You may add **bridge nodes** outside the archive (`"src": "o"`), such as a teacher whose work the user never photographed, when the bridge connects two things inside the archive. They show as hollow circles.
- Motif nodes (`type: "t"`) are allowed as neutral subject tags: "Heads and masks", "The horse", "Cosmos and minerals". Count members, don't interpret.
- If the user shares music, film or other references, add them with types `s` (sound), `f` (screen), `x` (objects and fashion) and `src: "l"`. Link them only through facts or `rhy`.

Aim for 150 to 400 links. Surprising true links are the point of the map.

## Step 6: the map

```bash
python3 scripts/build_map_data.py            # dates are off by default; --with-dates for a private copy
open map/index.html
```

The viewer has three views:
- **Constellation**: the graph. Click a node for its links, click again to dive two steps in. Lenses: Geography, Lineage, Motifs.
- **Atlas**: country → city → venue, with palettes and artists per venue.
- **Anatomy**: palette, animals, eras, media, most-photographed artists.

Check it: no isolated clusters you didn't intend, labels readable, the tour button runs. Report the node and edge counts and three surprising paths you found.

## Step 7: clean up and hand over

- Delete `/tmp/taste_sheets/`.
- Tell the user where `data/theseus.md` is and how to use it: paste it, or attach it, when asking any AI for covers, moodboards, design, video, music or writing, with a line like *"pull 5–10 references from my theseus that fit this brief, then start"*.
- Remind them that `data/` holds personal location history and is git-ignored.

## If something breaks

- `no such table: groups` or empty results: the macOS version may differ. List the tables and categories, adapt the queries, and tell the user what changed.
- Very few images on disk: the library is optimised for iCloud storage. Work with what is local and say so.
- The user wants to stop early: build the map from whatever is in `artworks.jsonl`. Every step is incremental.
