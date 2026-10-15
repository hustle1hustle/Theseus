# theseus

**A thread through your camera roll.** Feed your AI your taste: turn the art you photographed into `theseus.md`, a file any model can read, and a map you can fall into.

![the constellation](docs/img/universe.jpg)

Your AI is generic because it only knows the average of the internet. You already collected the fix: every painting, statue and wall label you stopped to photograph. Apple Photos has quietly indexed all of it on your Mac. This repo reads that index, has your coding agent identify the works, and gives you:

- **`theseus.md`**: a palette of names (artists, works, places, movements, materials, colours, one-offs). Paste it into any AI before covers, moodboards, design, video, music or writing.
- **a taste map**: a constellation of artists, works and movements linked by art-history facts, an atlas from country down to the room, and an anatomy of your palette, animals, eras and media.

Built from one real library: 1,541 artworks, 63 venues, 19 countries. [Live example](https://claude.ai/artifact/8XWThMKFN7ApxutBXsuFrW)

## Quick start (let your agent do it)

1. Mac with Apple Photos. Give your terminal **Full Disk Access** (System Settings → Privacy & Security → Full Disk Access).
2. Clone and open the folder in a coding agent that can see images (Claude Code, Codex, Cursor…):
   ```bash
   git clone https://github.com/hustle1hustle/theseus && cd theseus
   claude
   ```
3. Say: **"build my theseus"**.

The agent follows [`AGENTS.md`](AGENTS.md): index → wall labels → visual identification → theseus.md → links → map. It reports after every step and stops to ask when it needs you. Expect one to a few hours for a few thousand art photos; it can stop at any point and still build a map from what it has.

| dive | atlas | anatomy |
|---|---|---|
| ![](docs/img/dive.jpg) | ![](docs/img/atlas.jpg) | ![](docs/img/anatomy.jpg) |

## What runs where

Everything stays on your machine. No uploads, no external APIs.

| step | what | how |
|---|---|---|
| 1 | find the art | `scripts/extract_photos_index.py` reads copies of `Photos.sqlite` and Apple's search index `psi.sqlite`: scene labels, Live Text, places |
| 2 | read wall labels | `scripts/ocr_labels.py`, Apple Vision OCR on device |
| 3 | identify the rest | `scripts/make_contact_sheets.py`, then your agent looks at the sheets |
| 4 | the file | your agent writes `data/theseus.md` |
| 5 | the links | your agent writes `data/links.jsonl`: facts only |
| 6 | the map | `scripts/build_map_data.py`, then open `map/index.html` |

The Photos library is never modified. People, IDs, tickets, receipts and screens are skipped. `data/` is git-ignored.

## Why “theseus”

Theseus walked into the labyrinth with a thread and came out knowing what was at its centre. Your camera roll is the labyrinth; this is the thread. And the ship of Theseus asks whether something stays itself when every plank is replaced. Taste works the same way: always changing, still yours. Re-run it every year.

## Use it

Attach `theseus.md` (or paste it) when you ask any AI for a cover, moodboard, brand, deck, video, track or essay, with one line:

> pull 5–10 references from my theseus that fit this brief, then start.

## Principles

- **A palette, not a verdict.** No "you like dark backgrounds". Names only; every future model reads them from its own angle.
- **No "or".** Everything you photographed counts. Nothing gets ranked.
- **Facts make the surprises.** Solid lines are art history (teacher → pupil, movement, place, reference). Dotted lines are shared motifs. Then the map tells you things you never put in it.

## Sharing your map

The atlas shows countries, cities and venues, never dates: when you were where means nothing to anyone else and only identifies you. Dates exist only with `--with-dates`, for a private copy. Look at the map once with a stranger's eyes before you share it.

## Data formats

See [`docs/schema.md`](docs/schema.md).

## Requirements

macOS 14 or later with Apple Photos, Python 3.10+, `pip install -r requirements.txt`. The index format is undocumented by Apple; if a macOS update changes it, `AGENTS.md` tells the agent how to adapt.

MIT licence.
