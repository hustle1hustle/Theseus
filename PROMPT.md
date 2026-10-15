# One-paste prompt

If you don't want to clone the repo, open any coding agent that can see images in an empty folder on your Mac and paste this.

```
build my theseus: a taste file (theseus.md) and a map from my apple photos library.
work fully locally: no uploads, no external apis, no web search with my data.
never modify the photos library; copy the databases before reading them.
never open, describe or store photos of people, ids, tickets, receipts, chats or screens.

data:
- ~/Pictures/Photos Library.photoslibrary/database/Photos.sqlite (+ -wal, -shm):
  ZASSET(ZUUID, ZDATECREATED = seconds since 2001-01-01, ZLATITUDE, ZLONGITUDE)
- database/search/psi.sqlite: groups(category, content_string), ga(groupid, assetid),
  assets(rowid, uuid_0, uuid_1). categories: 1203 live text, 1500/1501 scene labels,
  1700 business name, 1701 business category, 1/1520 points of interest, 5 city, 12 country.
  uuid = struct.pack('<qq', uuid_0, uuid_1) as uuid bytes or bytes_le, whichever matches ZUUID.
- images: resources/derivatives/**/<UUID>*.jpeg (skip what isn't on disk)

steps:
1. art set = scene labels like art, painting, statue, drawing, sculpture, mural, sketch, carving.
   visits = art photos chained with gaps under 90 min, at least 4 photos.
2. label-like photos (live text with years or words like oil, canvas, bronze, inv.):
   re-ocr with the ocrmac package, parse artist, dates, title, year, medium, museum,
   pair each label with the photo taken just before or after it.
3. unlabeled artworks: contact sheets of 20 tiles in /tmp, look at them yourself, record artist
   and title only if you recognise the work (confidence high/medium/low), otherwise movement,
   period, medium, subject, a 3-colour palette and what the work does in a few words.
4. write artworks.jsonl and theseus.md. theseus.md is a palette, not a profile: names, works,
   places, movements, materials, colours, one-offs. no conclusions, no style rules, no rankings.
5. write links between artists, works and movements that are art-history facts only
   (teacher/pupil, author, group, place, reference). shared motifs only as clearly marked rhymes.
6. build an html map: a force graph i can dive into, an atlas country → city → venue,
   and an anatomy of palette, animals, eras and media. no dates on the map unless i ask.
7. delete the contact sheets. report counts at each step.
```

The full playbook with schemas and checks is in [AGENTS.md](AGENTS.md).
