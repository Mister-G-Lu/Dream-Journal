# Dream-Journal

Public Dream Journal backup for [`9spaceking`](http://www.dreamjournal.net/journal/user/9spaceking), combining search-indexed snippets, Internet Archive captures, and full-length normalized dream text scraped by [`machulsky61/Dream-Journal`](https://github.com/machulsky61/Dream-Journal).

## Data

- **`data/9spaceking-dreams-indexed.json`** — **1,028 entries** (dataset version 3):
  - **214 original records** from search-engine snippets and Wayback captures (retrieved 2026-10-29). Of these, **173 are unchanged**.
  - **41 overlapping records** matched by exact `dream_id` against `machulsky61/Dream-Journal`:
    - **34 truncated/incomplete texts replaced** with the complete-length upstream text. The pre-replacement text and status are preserved on each entry in `original_excerpt`, `original_content_status`, and (when present) `original_excerpt_truncated`.
    - **7 already-complete texts kept as-is** (with original capitalization, punctuation, and digits) because the upstream version contained the same words in normalized form. Where available, upstream author comments and ratings were still added (`209698`, `209718`, `211016`, `211130`, `211272`, `211413`, `211466`).
    - **15 of the 41 overlaps** also gained upstream `additional_author_text`.
  - **760 additional records** appended (sorted by `dream_id` ascending), covering the rest of the **801 `9spaceking` dreams** (`dream_id` 197621–213404) found in upstream `Data/limp1.pickle` (678 rows) and `Data/limp2.pickle` (123 rows). Upstream `Data/limp3.pickle`–`Data/limp13.pickle` contain no `9spaceking` rows.
  - **59 records labelled `rating: "5/5"`** from the author's `Five star dream's` spreadsheet, each with a `five_star_spreadsheet` provenance block.
  - **54 draft entries** (content_status `spreadsheet_events_draft`) added from that spreadsheet for the five-star dreams that have no surviving text in this dataset — see [Five-star spreadsheet](#five-star-spreadsheet-dataset-version-3). The 54 drafts and the 59 labels together cover **all 113 five-star dreams** the author tracks.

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

## Five-star spreadsheet (dataset version 3)

`scripts/label_five_star_dreams.py` reconciles the dataset with the author's own tracker, the Google Sheet [`Five star dream's`](https://docs.google.com/spreadsheets/d/1-P4MH3KED4iVHzKcUq0r7gmQEi-ryXYChI6OHCvLkjc/edit) (`1-P4MH3KED4iVHzKcUq0r7gmQEi-ryXYChI6OHCvLkjc`). All four worksheets were used:

- **`Events`** — the canonical 5/5 list: 104 dream rows (`R002`–`R114`) with up to eight event beats and a lucidity flag, split into year sections (2013/2014, 2015–2021).
- **`colors, feels, labels`** — dominant colours, genre, mood, emotions, size of dream, notable feature, powerful moment, "want to redo", inspiration, dream sign, difference from the previous dream, and free-text notes for each dream.
- **`Overall, Theory`** — star distribution, a one-line plot summary for the top ten dreams (`O2:O12`), rating-trend charts (`A33:H47`), the `Grouping of 5/5 Dreams` buckets (`A49:F63`), monthly dream/LD counts, and the reoccurring-character index. (`A23:I30`, "Theoretical Dreams vs Events", is an explicit wish-list of dreams the author has **not** had; it is excluded.)
- **`calendar`** — every 5/5 dream placed in its month, plus `Best of year` / `Runner-up` for 2015–2022. It also lists eight post-April-2021 five-star dreams (`True Sight`, `D& D`, `Wuxia World`, `Under the Sea`, `Mischevious Hero`, `Over the rainbow`, `School of Lewd`, `Futurama`) that the `Events` sheet never reached.

### 59 existing records labelled `5/5`

Each matched record gains `rating: "5/5"` and a `five_star_spreadsheet` block (label, inferred title, `events_row`, `colors_feels_labels_row`, year section, calendar slot, lucid flag, events listed, and the evidence used to match it). No dream text is altered.

- **52 matched from `Events`**: 47 `machulsky61` full-text entries (`dream_id_197694`–`211120`) plus 5 January–April 2021 Wayback entries (`dream_id_228202`–`228987`, `Events` rows `R110`–`R114`).
- **7 matched from `calendar` only** (May 2021 – July 2022, `dream_id_229499`–`233303`): these dataset records are title/date metadata rows, so their `content` is `null`; the spreadsheet block carries what is known about them.
- The 10 upstream `machulsky61` records whose `dreamjournal_metadata.rating` was already `5` but that never appear as spreadsheet rows are deliberately **not** re-labelled — the spreadsheet is the source of truth here.

### 54 draft entries for the spreadsheet-only dreams

Aug 2017 – Jan 2021 and Sep 2022 fall outside the dataset's coverage window (the `machulsky61` scrape stops around June 2017, Wayback dream-list chunks 2–27 were never transcribed, and the last snapshot is 2022-07-11), so 54 five-star dreams exist **only** in the spreadsheet. As the journal owner asked, those are now part of the dataset as clearly-marked drafts:

- `record_id` is stable (`spreadsheet_5star_<year>_<slug>`), so re-running the script updates rather than duplicates them; they are appended after the existing records in date order.
- `content_status` is `spreadsheet_events_draft` and `content_provenance.original_dream_text_recovered` is `false` — these entries must never be mistaken for the author's prose.
- `content` is a short reconstruction built **only** from spreadsheet data: the numbered `Events` outline, the colour/feel notes, the `Overall, Theory` one-line summary and rating trend, cell comments (e.g. ACTION! ROMANCE!'s "step class", E N I G M A's "charisma"/"ice ice"/"true synth" easter eggs, Violin fantasy's "Inside a car"), and the calendar placement. Beats are therefore named by category ("Fight", "Music", "Kiss") instead of being described.
- `five_star_spreadsheet` keeps every raw field (`events_listed`, `events_count`, colours, genre, mood, emotions, `size_of_dream`, `notable_feature`, `powerful_moment`, `want_to_redo`, `inspiration`, `dream_sign`, `sheet_notes`, `rating_trend`, `spreadsheet_comments`, grouping, calendar slot) plus `why_no_dataset_match`.

Coverage: 5 drafts from 2017, 16 from 2018, 9 from 2019, 22 from 2020, 1 from 2021 (`Sentinel's Abyss`) and 1 from 2022 (`Futurama`, calendar-only). Together with the 59 labels that is **113 five-star dreams**; the `Overall, Theory` distribution still reads 78 five-star dreams "correct as of 5/25/2020", i.e. before the rest of 2020 and 2021–2022 were added.

```bash
python3 scripts/label_five_star_dreams.py            # apply in place (idempotent)
```

The run is recorded in `sources.five_star_dreams_spreadsheet` (counts, the draft index, the draft policy, and the per-dream reasons they had no dataset match) and a `spreadsheet_events_draft` caveat is appended to `limitations`. `scripts/spellcheck_entries.py` and `scripts/fix_normalization.py` are no-ops on these drafts, so the three scripts can be run in any order.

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
