# Data formats

All files in `data/` are local and git-ignored.

## data/index.jsonl (written by step 1)

| field | meaning |
|---|---|
| id | Photos asset UUID |
| date | ISO timestamp |
| lat, lon | GPS, or null |
| country, city | from Apple's place index |
| venue | museum / gallery business name, else first point of interest |
| place | all points of interest |
| scene | Apple scene labels |
| text | Live Text words (unordered, max 80) |
| label_like | looks like a wall label |
| art | tagged as art by Apple (false for wall-label candidates kept only for their text) |
| visit | visit number from visits.csv, or null |
| image | local derivative path, or null |

## data/artworks.jsonl (written by you, steps 2–3)

One line per artwork photo.

```json
{"id": "UUID", "date": "2020-01-01T12:00:00", "venue": "Albertina", "city": "Vienna", "country": "Austria",
 "artist": "Albrecht Dürer", "life": "1471–1528", "title": "Celestial map, southern hemisphere", "year": "1515",
 "movement": "Northern Renaissance", "period": "16th c.", "medium": "woodcut", "type": "print",
 "subject": "star chart with constellation figures", "palette": ["black", "cream", "grey"],
 "does": "cosmic diagram", "notes": "", "confidence": "label", "source": "label"}
```

- `confidence`: `label` (read from a wall label), `high`, `medium`, `low`.
- `source`: `label` or `visual`.
- `type`: painting, drawing, print, sculpture, relief, object, architecture, installation, photograph, textile, manuscript, poster, natural_specimen, other.
- `palette`: three words from black, grey, white, cream, beige, brown, ochre, gold, silver, bronze, red, pink, orange, yellow, amber, green, olive, teal, blue, navy, pale blue, sky blue, violet, purple, flesh, bone, rust, salmon.
- `period`: "16th c.", "19th–20th c.", "21st c.", "antiquity", "deep time" (fossils, meteorites, minerals).

## data/theseus.md (written by you, step 4)

The palette file. Shape: [`examples/theseus.example.md`](../examples/theseus.example.md).

## data/links.jsonl (written by you, step 5)

```json
{"a": "Auguste Rodin", "b": "Antoine Bourdelle", "kind": "lin", "note": "Bourdelle was Rodin's assistant"}
{"a": "Antoine Bourdelle", "a_type": "a", "a_src": "o", "b": "Alberto Giacometti", "kind": "lin", "note": "taught him at the Grande Chaumière"}
{"a": "Character Heads", "a_type": "w", "b": "Heads and masks", "b_type": "t", "kind": "rhy"}
```

Names that match an existing node label (case-insensitive) attach to it; new names create nodes of `*_type` (default `x`) and `*_src` (default `o`, outside the archive).

Types: `c` country, `p` city, `v` venue, `a` artist or person, `w` work, `m` movement, `t` motif, `s` sound, `f` screen, `x` object or fashion.
Kinds: `lin` lineage or authorship, `mov` movement, `loc` place, `cite` reference, `rhy` shared motif or technique.

## map/data.json and map/data.js (written by step 6)

`{nodes, edges, stats}`. No dates by default; `build_map_data.py --with-dates` adds visit months (`frm`, `to`) for a private copy only. City coordinates are rounded to 0.1°. `data.js` is the same thing wrapped as `window.TASTE_DATA=…` so `map/index.html` opens straight from disk.
