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

## Search on desktop or mobile

Run the lightweight search app with Python 3 (no dependencies):

```bash
python3 scripts/search_server.py
```

Open <http://127.0.0.1:8000> on that computer. To use it from a phone on the same trusted network, run `python3 scripts/search_server.py --host 0.0.0.0` and open `http://<computer-local-IP>:8000` on the phone. The server has no authentication or encryption, so only expose it on a trusted network. Stop it with Ctrl+C. `--port` changes the port and `--dataset` selects another compatible JSON file.

Search matches all space-separated terms, case-insensitively, as substrings across IDs, titles, dates, dream text, author comments, and Dream Journal metadata. Empty search browses all entries in source order. Only 20 summaries and the selected full entry are sent to the browser at a time; the original JSON stays on the server. The server loads the dataset on startup, so restart it after updating the JSON. Untitled, undated, excerpted, and normalized entries retain the limitations described above.
