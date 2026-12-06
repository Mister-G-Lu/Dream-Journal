# Dream-Journal

Public Dream Journal backup for [`9spaceking`](http://www.dreamjournal.net/journal/user/9spaceking), combining search-indexed snippets, Internet Archive captures, and full-length normalized dream text scraped by [`machulsky61/Dream-Journal`](https://github.com/machulsky61/Dream-Journal).

## Data

- **`data/9spaceking-dreams-indexed.json`** — **974 entries** (dataset version 2):
  - **214 original records** from search-engine snippets and Wayback captures (retrieved 2026-10-29). Of these, **173 are unchanged**.
  - **41 overlapping records** matched by exact `dream_id` against `machulsky61/Dream-Journal`:
    - **34 truncated/incomplete texts replaced** with the complete-length upstream text. The pre-replacement text and status are preserved on each entry in `original_excerpt`, `original_content_status`, and (when present) `original_excerpt_truncated`.
    - **7 already-complete texts kept as-is** (with original capitalization, punctuation, and digits) because the upstream version contained the same words in normalized form. Where available, upstream author comments and ratings were still added (`209698`, `209718`, `211016`, `211130`, `211272`, `211413`, `211466`).
    - **15 of the 41 overlaps** also gained upstream `additional_author_text`.
  - **760 additional records** appended (sorted by `dream_id` ascending), covering the rest of the **801 `9spaceking` dreams** (`dream_id` 197621–213404) found in upstream `Data/limp1.pickle` (678 rows) and `Data/limp2.pickle` (123 rows). Upstream `Data/limp3.pickle`–`Data/limp13.pickle` contain no `9spaceking` rows.

## Upstream source and provenance

- Repository: [`machulsky61/Dream-Journal`](https://github.com/machulsky61/Dream-Journal) (MIT License, Copyright (c) 2024 Joaquin Machulsky)
- Pinned commit: `a5dd0046fad57cced825eb368424ca0a33c28b17` (2024-05-05)
- Retrieved: 2026-12-06 via the GitHub API, verified against upstream git blob SHA-1 hashes:
  - `Data/limp1.pickle` → `405702a70527d6ae2254709e3b86f35c8ddfd577`
  - `Data/limp2.pickle` → `7e429ea850a64bf17109b05dc18bcf385a106530`
- Pickles are loaded with an allowlist `SafeUnpickler` (only `pandas`/`numpy` containers and plain builtins); no upstream Python scripts are executed. Large upstream pickle files are **not** committed to this repository.

## Important caveats on upstream text

Entries with `content_status: "machulsky61_full_text_normalized"` have **complete-length** bodies, **not raw original formatting**:

1. **Lowercased, punctuation stripped, digits removed** by upstream NLP preprocessing. Numbers such as years (`2016`), scores, and quantities are blank; inline HTML removal sometimes glued words together (`thenew laneincredibly`) or left entity fragments (`quot`).
2. **No titles or dates** were captured upstream, so the 760 appended records have `title: null` and `date: null`. `dream_id` order does not reliably indicate dream date on dreamjournal.net.
3. **Upstream parser splits repaired:** upstream's cleaner split 29 of the 801 rows mid-sentence on the bare words `themes`, `characters`, or `activities` inside prose (26 in the dream body, 3 in `additional_comments`). Each was manually verified and rejoined with the literal split word; repairs are recorded per entry under `machulsky61_source.rejoined_columns`.
   - In `dream_id_205388`, `additional_author_text` was cut at a *second* occurrence of `characters` whose tail is absent upstream (`machulsky61_source.additional_comments_truncated_upstream: true`).
   - Misrouted `activities ... add l` tag soup was separated back into `dreamjournal_metadata.activities`.
4. **Ratings/metadata (`dreamjournal_metadata`):** upstream `-1` sentinels were converted to `null`. Note that upstream `cohesion` equals `1` on 724 of 801 rows (likely an upstream scraping artifact), so treat `cohesion` cautiously.

See `limitations` and `sources.machulsky61` inside the JSON for the machine-readable provenance and caveats.

## Spell check

`scripts/spellcheck_entries.py` applies a conservative proofreading pass over each entry's own prose (`content`, `additional_author_text`, `title`):

- **216 entries** changed: **283** whole-word misspelling corrections (e.g. `recieve` → `receive`, `seperate` → `separate`, `asain` → `asian`, `musuem` → `museum`, `occuring` → `occurring`, `pheonix` → `phoenix`, `availible` → `available`, `buildling` → `building`, `suspence` → `suspense`, `subconsious` → `subconscious`) plus **7** obvious grammar fixes in the readable entries (e.g. "As the get dangerously close" → "As they get dangerously close", "she smile and states" → "she smiles and states", "the two enemies power over me" → "the two enemies overpower me").
- Matching is case-insensitive and preserves each field's capitalization, so the normalized lowercase bodies stay lowercase.
- **Deliberately not changed:** proper nouns, fandom terms, and dream-specific character/person names; the documented machulsky61 normalization artefacts (lowercasing, stripped punctuation/apostrophes, removed digits, and words glued by upstream inline-HTML removal such as `thenew laneincredibly`); and the `notes` / `original_excerpt` provenance fields.

```bash
python3 scripts/spellcheck_entries.py            # apply in place (idempotent)
python3 scripts/spellcheck_entries.py --report   # dry run: list every change
```

The run is recorded in the top-level `spellcheck` block of the JSON. Re-running `merge_machulsky61.py` does not revert these edits.

## Normalization repairs (glued words and missing apostrophes)

`scripts/fix_normalization.py` reverses the two mechanical artefacts left by the upstream machulsky61 normalization (lowercasing, stripping all punctuation, and deleting digits) in the normalized dream text (`content` and `additional_author_text` of `machulsky61_full_text_normalized` records):

- **625 entries** changed: **1,926** glued-word splits (e.g. `thati` → `that i`, `thenew` → `the new`, `outthe` → `out the`, `itwith` → `it with`, `dreamand` → `dream and`) plus **1,325** restored apostrophes in contractions and possessives (e.g. `it s` → `it's`, `don t` → `don't`, `i m` → `i'm`, `sister s` → `sister's`).
- Glue fixes are applied before contraction fixes, so combined cases resolve correctly (e.g. `voicedon t` → `voice don't`, `thati ll` → `that I'll`, `mei m` → `me I'm`).
- The glue map is curated and lexicon-checked (wordninja + symspellpy + pyspellchecker + wordfreq); matching is case-insensitive and the normalized lowercase bodies stay lowercase.
- **Deliberately not changed:** proper names and fandom/dream-specific names (e.g. Selcarim, McGonnell, Shiom, noteFlight, SpaceKing, Diora, Lumy, Mairita, Tatjiana, Meleoron); the reversed-passage tokens in `dream_id_203803`; HTML-entity leftovers (`quot`, `mdash`, `hellip`) and non-apostrophe punctuation artefacts (`t shirt`, `m s`, `p m`); ambiguous fragments (music notes `g s` / `c s` / `d d`, test answers `c s`, `a s`, `the s`, `an s`, `rank s`, `sharp s`, `ap s`); misspellings and real words absent from the lexicon (e.g. `nighmare`, `expain`, `undetailed`, `frustratedly`, `ponykind`); and `notes` / `original_excerpt` / `title` / all non-normalized records.

```bash
python3 scripts/fix_normalization.py            # apply in place (idempotent)
python3 scripts/fix_normalization.py --report   # dry run: list every change
```

The run is recorded in the top-level `normalization_fixes` block of the JSON. Re-running `merge_machulsky61.py` does not revert these edits.

## Reproducing the merge

`scripts/merge_machulsky61.py` is **idempotent**: re-running it on an already-merged file produces byte-identical output and never overwrites `original_excerpt`.

```bash
python3 -m venv /tmp/dj-venv
/tmp/dj-venv/bin/pip install "pandas==1.5.3" "numpy<2"
/tmp/dj-venv/bin/python scripts/merge_machulsky61.py --download
```

Other options:

- `--pickle-dir /path/to/dir` — read local `limp1.pickle` / `limp2.pickle` (hashes still verified).
- `--rows-json /path/to/rows.json` — merge from pre-extracted upstream rows using only the Python standard library.
- `--dataset /path/to/input.json --output /path/to/output.json` — read/write alternate paths without modifying files in place.
