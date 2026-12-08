# Dream-Journal

Public Dream Journal backup for [`9spaceking`](http://www.dreamjournal.net/journal/user/9spaceking), combining search-indexed snippets, Internet Archive captures, and full-length normalized dream text scraped by [`machulsky61/Dream-Journal`](https://github.com/machulsky61/Dream-Journal).

## Viewing the journal (search page)

The repository ships a prebuilt static search page in **`docs/`**. Pick whichever way is easiest:

- **Press play: open `docs/index.html` in a browser.** Double-click it or drag it onto a browser window — it works straight from `file://`, with no server, install, or network access. (The dream data is packaged as a script rather than JSON precisely so local files load; if a browser ever refuses, run `python3 -m http.server -d docs 8000` and open <http://localhost:8000>.)
- **Any static host:** upload the contents of `docs/` (`index.html`, `app.js`, `style.css`, `data/<digest>/entries.js`). No build step runs on the host.
- **GitHub Pages (live):** the repo is public and Pages is configured for *Deploy from a branch → `main` / `/docs`*, so once this pull request is merged to `main` the site is live at <https://mister-g-lu.github.io/Dream-Journal/>. Pages only publishes `main`, never a feature branch, so the URL 404s until this is merged (today's build is still from the pre-viewer `main`). To deploy a different branch or folder, change *Settings → Pages* the same way; `docs/` deliberately contains no build step.

What the page does:

- **Search** every entry's title (including aliases such as `PERFECTION` / `Sportsfection` / `SPORTSFECT`), dates, dream text, author comments, Dream Journal tags, timeline notes, and the five-star tracker. All words must match (case-insensitive); `"quoted phrases"` stay together. `5/5`, `lucid`, `2020`, and dream IDs all work.
- **Lucid mention badge:** marks entries where the exact word `lucid` appears in the title, displayed text, or author comment. This is keyword evidence—not a claim that the dream was lucid. It currently marks 169 entries; 51 are spreadsheet-only drafts, which are reconstructions rather than the author's original prose. Searching `lucid` is broader still: the search also treats a recorded lucidity score as a lucid-related match.
- **Word counts:** every card and entry page shows a live word count for the dream text (e.g. `921 words`), and entry pages break it down further (dream text vs. author comments). Nothing is stored in the dataset: the count is derived from the reader-facing text on every load, so a repaired, re-imported or edited dream can never display a stale number. A word is a run of letters or digits — contractions and hyphenated words count once, standalone punctuation does not — and the count follows the readable edition/archive toggle, so it always matches the text on screen. The **Add Entry** form counts words live as you type, using the same rule, and a filtered search reports the combined word count of its results in the summary.
- **Filter and sort:** quick filters (`★ Tracker 5/5`, `◆ Inferred 1/5 (to rate)`, `Has text (including drafts)`, `Drafts only`, `Lucid`, `Landmark`, `Milestone`, `In an arc`, `Format break`), era scoping (`#era=<slug>`), plus **More filters** for text status, source, rating evidence, known year range, lucid keyword mention, recorded lucidity score, tracker lucid flag, and non-draft text. **Default order is by dream date, newest first**, with lower dream IDs ("Earlier") sorted below higher IDs and year markers plus a year jump bar for jumping between years (undated dreams follow as their own group). Sort by oldest / **longest or shortest word count** / dream ID / **review queue** (inferred 1/5s first, high confidence leading) / dataset order. Length sorts are shareable (`#sort=longest`) and always put entries with no recovered dream text last, since an empty record has no meaningful length.
- **Dataset overview, export, & related dreams:** expandable, accessible bar charts summarize known dream years, the live word-count distribution (total, average and longest), source/completeness status, rating evidence, and the three distinct lucid-related signals. Download filtered matches as JSON or CSV (formula-guarded, with `word_count` and `comment_word_count` columns), or an individual entry as Markdown or JSON. Detail pages suggest up to five related entries using uncommon shared metadata or tracker tags.
- **Explore companion archive views** (all offline and `file://`-safe inside the single ~1.98 MB payload):
  - **Timeline (`#view=timeline`):** interactive, zoomable/pannable horizontal timeline powered offline by vendored **`vis-timeline` 8.6.0** (MIT/Apache-2.0, lazy-loaded from `docs/vendor/` only when opened), showing 15 named era background bands & clickable range bars, 7 collapsible group swimlanes (plus a Compact toggle), 68 tone-styled Time.Graphics `#135467` events, an optional 18-pin Milestones track, a click-to-inspect detail bar, a synchronized collapsible chronological index for keyboard/print access, honest tone/date-precision caveats, and the 19-entry Milestones Ladder (`1st` and `100th`–`1,800th`).
  - **Story Arcs (`#view=arcs`):** the 11 main recurring storylines (7 ongoing, 4 concluded), 5 sub-series (highlighting the First 3-Dream Streak, Mar 29 – Apr 1, 2017), ordered playlists with `Prev / Next in Arc` navigation on detail pages, and the 3 unanswered plot mysteries.
  - **Lore Codex (`#view=codex`):** Character directory & dossiers, 6-entry Antagonist Defeat & Rematch Scoreboard, responsive inline SVG monthly appearance sparklines (`Mastermind`, `Jamie`, `Abby`, 2015 – Aug 2017) with an accessible numeric table, 68 documented powers filterable by tier and activation trigger/hand (including `EXCEPTION:` callouts on all 13 implied powers and the `"The Suspense"` OnlineSequencer link), skills (with the 5 recorded lies), 9 weakness categories, and the 6-stat Dream-Self sheet.
  - **Insights (`#view=insights`):** Personal Top 10 Favorites shelf, **Top 10 Longest Dreams** (computed live from the same word counts the cards show, with a link into the longest-first sort), Format-Break Showcase (`Cool Movie`, `The Program` pseudo-code, `Final SCP-682 Termination Log`, `Lipogram Story`), 4 Big Theories, **live 5-star analytics** computed from the dataset (lucidity rate `54.3%` vs. the author's April 2019 `~51%` estimate, genre, colours, structural beats, and groupings), the 11 five-star similarities essay, and documented cross-source discrepancies.
- **Read** an entry with its content-status badge, timeline/lore context strip, cross-source date discrepancy callouts where applicable, `Prev / Next in Arc` navigation, five-star tracker block, upstream metadata, backup notes, pre-replacement excerpt, and — on **AQUARIUS** (`dream_id_228521`) — a local Web Audio API preview of its verified descending piano motif (`F♯4 → E4 → D4`).
- **Shareable links & keyboard shortcuts:** state lives in the hash (`#q=abby`, `#view=timeline&era=great-period`, `#dream=dream_id_215117`), `Back` and browser history restore focus, `/` focuses search from any view, and the Konami Code (`↑ ↑ ↓ ↓ ← → ← → B A`, ignored inside text fields) toggles a dismissible defense banner referencing the author's 100%-reliable power. 20 results per page; no external fonts, scripts, or hotlinked images are loaded.

Rebuild the page after changing the dataset or `web/` sources:

```bash
python3 scripts/build_static_site.py                          # regenerate docs/
python3 scripts/build_static_site.py --check                  # exit 1 if docs/ is stale (for CI)
python3 scripts/build_static_site.py --also /tmp/dream-site   # build an extra copy
python3 -m http.server -d docs 8000                           # optional local server
```

Colour tokens in `web/style.css` are named after what they are (`--five-star-gold`, `--full-text-green`, `--search-highlight-yellow`, `--link-and-button-purple`, …), not after generic roles, so edits never require decoding a hex value; the values that have a matching CSS named colour use it (honeydew, wheat, aliceblue, papayawhip), and every other value is a hex on a comment line that describes it in words. `tests/test_build_static_site.py` enforces that every token is both defined and used and that no rule paints a bare hex.

The build emits `docs/` from `web/`: it inlines a reader-facing subset of each entry (heavy provenance blocks stay in the dataset and below), prunes old `data/<digest>/` folders, stamps the payload's content hash into the data path so caches can never serve an old dataset, copies `app.js` / `style.css` next to `index.html`, adds a `.nojekyll` file (GitHub Pages would otherwise skip the `data/<digest>/` folder), and appends an asset-hash `?v=` to the CSS/JS links.

Tests: `python3 -m unittest discover -s tests` covers the build, payload invariants, timeline/lore schema, privacy scrubbing, and enrichment idempotence. `tests/static_site_smoke.mjs` and `tests/static_site_lore_smoke.mjs` drive the real page under jsdom when jsdom is available: `JSDOM_PATH=/path/to/jsdom node tests/static_site_smoke.mjs` and `JSDOM_PATH=/path/to/jsdom node tests/static_site_lore_smoke.mjs`.

### Responsive design and accessibility

The viewer keeps its dependency-free static architecture and follows
[WCAG 2.2 guidance](https://www.w3.org/WAI/WCAG22/quickref/) for keyboard access,
reflow and focus. In particular, see
[Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html),
[Bypass Blocks](https://www.w3.org/WAI/WCAG22/Understanding/bypass-blocks.html), and
[Target Size](https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html).

- Layouts wrap down to 320 CSS pixels; controls and entry links have at least
  44px touch height. Search/select text stays at 16px to avoid iOS input auto-zoom
  at default text sizing. Users can still zoom the page normally.
- A keyboard skip link, visible focus indicators, real entry links (including
  open-in-new-tab), focused entry headings, and restored result-link focus make
  traversal easier. Previous/Next labels work regardless of sort order.
- Only the short results summary is announced as a live status, not the entire
  list. Search instructions describe phrase matching and relevance sorting;
  active searches/filters have a clear action.
- Both scripts defer in document order, letting HTML/CSS render before the
  dataset executes. No external fonts, runtime libraries or network APIs are
  required. The dataset remains one cacheable payload for offline/file viewing.
- `--check` verifies every generated file, not just the dataset hash.

Optional real-browser regression checks (requires Node and Chromium):

```bash
npm install --no-save --package-lock=false jsdom playwright @axe-core/playwright
npx playwright install chromium
node tests/static_site_smoke.mjs
# In another terminal: python3 -m http.server --bind 0.0.0.0 -d docs 8000
node tests/static_site_browser.mjs
node tests/static_site_flows.mjs
```

The browser suite covers 320/375/768/1280px layouts in light/dark mode, 44px
control heights, keyboard skip navigation, browser history, focus restoration,
long searches, enlarged text, draft metadata, missing entries and `file://`.
It also runs axe WCAG A/AA checks on representative list/detail views.
The separate flow suite covers rapid typing/filter changes, entry-to-list
transitions, actual mobile scroll position, back/forward/reload, focused-input
history navigation, independent entry tabs, empty-result recovery, invalid
bookmarks, IME composition, data-load failure, nonrepeating random entries, and
the live word counters (per-card counts, longest/shortest sorts, the Top 10
Longest Dreams shelf, and live counts in the Add Entry form).
Search/filter/sort actions exit the reading view, and opening a dream scrolls
directly to its heading rather than hiding it below the mobile search form.
`SITE_URL`, `CHROMIUM_PATH`, `PLAYWRIGHT_PATH`, and `AXE_PATH` can override the
server URL, browser executable or tooling locations. Automated checks are not a
full WCAG audit; real-device Safari/Firefox and assistive-technology testing
remain useful before release.

## Data

- **`data/9spaceking-dreams-indexed.json`** — **1,037 entries** (dataset version 4; 884 with dream text, 113 labelled `5/5`, 52 spreadsheet drafts, 2 entries with user-supplied text, and 6 user-supplied metadata-only 4/5 stubs):
- **`data/9spaceking-dreams-agent-titles.json`** — the 763 agent-chosen titles for entries whose source had no title, keyed by `record_id` and applied by `scripts/name_untitled_dreams.py`. They are marked `agent_chosen_title_at_user_request` in `title_provenance`; see [Agent-chosen titles](#agent-chosen-titles-for-the-untitled-dreams-2026-12-08).
- **`data/9spaceking-dreams-sync-manifest.json`** — the durable `record_id` bridge for a future DreamJournal.net sync: **1,037 entries**, **977 with a numeric DreamJournal ID** plus a canonical lookup URL, and **60 without one** (3 homepage snippets, 3 direct entries, 54 five-star spreadsheet drafts). It marks the **764 agent-chosen titles** (`needs_source_title_check`) so a recovered source title can replace them honestly. Generated by `scripts/build_sync_manifest.py`; see [DreamJournal.net sync manifest](#dreamjournalnet-sync-manifest-2026-12-08).
- **`data/9spaceking-dreams-readable.json`** — the readable edition: **467 repaired fields** across the 1,071 prose fields, in a compact **~552 KiB** overlay. One row per dream, `[dream_id, content, additional_author_text, fixes?]`: the `dream_id_` prefix is folded into an integer, empty trailing cells are dropped, and only actually repaired prose is stored — everything else falls back to the archive. `fixes` records each wording repair as a short `after` span and an index into the shared `reasons` table. Per-field screening decisions and batch logs stay out of this display file. `scripts/readable_edition.py --verify` checks every repair against the archive, requires declarations covering **every** changed letter/digit, and checks **all** effective prose, including unchanged fallbacks. The proposals file holds only unanswered questions and preserved-excerpt notes, plus a small digest-bound full-review checkpoint; answered questions live in the separate resolutions log. See [Readable edition review](#readable-edition-review-2026-12-08).
- **`data/dream-timeline.json`** — standalone archive of the embedded [Time.Graphics timeline `#135467`](https://time.graphics/line/135467) (updated `2021-06-02`): 15 eras, 68 events, 7 groups, 19 milestones (`1st` and `100th`–`1,800th`), and 23 Jimdo landmarks with verified `record_id` links.
- **`data/jimdo-lore.json`** — structured, privacy-sanitized archive of [`9skdream.jimdofree.com`](https://9skdream.jimdofree.com/): dream-self profile & 6-stat analysis, 16 arcs/sub-series, 4 theories + 3 unanswered plot mysteries, Top 10 favorites, 11 five-star similarities, 4 format breaks, 68 powers (with `EXCEPTION:` notes on all 13 implied powers), skills (incl. 5 lies), 9 weakness categories, character dossiers, 6-entry antagonist defeat scoreboard, monthly appearance tallies (`Mastermind`: 23, `Jamie`: 72 incl. 2013-01-05, `Abby`: 49), external media provenance refs, and 6 documented cross-source discrepancies.
  - **214 original records** from search-engine snippets and Wayback captures (retrieved 2026-10-29). Of these, **172 have no dream-text replacement or addition**; **AQUARIUS** now has a recovered excerpt (see below).
  - **41 overlapping records** matched by exact `dream_id` against `machulsky61/Dream-Journal`:
    - **34 truncated/incomplete texts replaced** with the complete-length upstream text. The pre-replacement text and status are preserved on each entry in `original_excerpt`, `original_content_status`, and (when present) `original_excerpt_truncated`.
    - **7 already-complete texts kept as-is** (with original capitalization, punctuation, and digits) because the upstream version contained the same words in normalized form. Where available, upstream author comments and ratings were still added (`209698`, `209718`, `211016`, `211130`, `211272`, `211413`, `211466`).
    - **15 of the 41 overlaps** also gained upstream `additional_author_text`.
  - **760 additional records** appended (sorted by `dream_id` ascending), covering the rest of the **801 `9spaceking` dreams** (`dream_id` 197621–213404) found in upstream `Data/limp1.pickle` (678 rows) and `Data/limp2.pickle` (123 rows). Upstream `Data/limp3.pickle`–`Data/limp13.pickle` contain no `9spaceking` rows.
  - **59 records labelled `rating: "5/5"`** from the author's `Five star dream's` spreadsheet, each with a `five_star_spreadsheet` provenance block.
  - **52 draft entries** (content_status `spreadsheet_events_draft`) added from that spreadsheet for the five-star dreams that have no surviving text in this dataset — see [Five-star spreadsheet](#five-star-spreadsheet-dataset-version-3). Two further drafts, **Demonstration** and **E N I G M A**, have since gained user-supplied text. The 52 drafts, those two entries, and the 59 labels together cover **all 113 five-star dreams** the author tracks.

### Direct entries

**No candles** (2026-11-11), **Powerful and powerless** (2026-11-17), and
**Not quite utopia** (2026-12-06) were supplied directly by the journal owner on
2026-12-07. Their titles, dates, and dream content are preserved as submitted;
no lucidity or rating is inferred. Their local IDs are not DreamJournal.net IDs.

### Recovered AQUARIUS excerpt

On **2026-12-06**, the user supplied a partial recovered passage for
**AQUARIUS** (`dream_id_228521`, **2021-02-18**). It is preserved verbatim,
including the leading ellipsis, paragraph break and piano notes `(F# E D)`.
The record was previously metadata-only; it now uses
`content_status: "user_supplied_excerpt"` and is displayed as **Recovered excerpt**,
not full text or a spreadsheet reconstruction. Its archived title/date/URL,
5/5 rating and spreadsheet annotations remain unchanged. `content_provenance`
records the contribution date, partial status and earlier null content.
No recovery URL was supplied, and the original dream page was not independently
retrieved. At the time, the dataset had **1,028 entries**, with **881 containing dream text**.

### User-supplied metadata-only 4/5 stubs

On **2026-12-08**, six public Dream Journal links and their **4/5** ratings were
supplied by the journal owner: **Epileptic Official Trailer 2019** (`224116`),
**Real Midnight** (`222690`), **Master of the Seven Seas** (`220504`),
**As You Are** (`219423`), **High-Level Area** (`218596`), and **Mambo to Victory**
(`217226`). They are stored in descending ID order as
`user_supplied_metadata_only` entries, with `content: null`, unknown dates, and
provenance distinguishing the user's titles/ratings from recovered source text.
No dream text was found or reconstructed; the entries are searchable/filterable
by their supplied 4/5 score and link to the supplied journal pages.

### Recovered Demonstration excerpt

On **2026-12-07**, the user supplied a partial recovered passage for
**Demonstration** (`spreadsheet_5star_2020_demonstration`, **2020-05-06**):

> *"The subconscious shows the same scene without light and suffocating darkness
> can feel nightmarish while relaxing with candles and the kitchen staff there."*

The entry was previously a `spreadsheet_events_draft` reconstruction (the dream
falls in the Aug 2017 – Jan 2021 coverage gap); it now uses
`content_status: "user_supplied_excerpt"` and is displayed as **Recovered excerpt**.
The pre-recovery draft reconstruction is preserved verbatim in `original_excerpt`
with `original_content_status: "spreadsheet_events_draft"`, and the spreadsheet
block, 5/5 rating, timeline/lore tags and exact date are unchanged.
`content_provenance` records the contribution date and partial status. This is the
first draft to graduate to a recovered excerpt; after the subsequent E N I G M A restoration, the dataset has **52 drafts**
plus two entries with user-supplied text, and `scripts/label_five_star_dreams.py` preserves
the recovery if it is re-run. No recovery URL was supplied, and the original dream
page was not independently retrieved.

### Restored E N I G M A text

On **2026-12-07**, the user supplied the restored text of **E N I G M A**
(`spreadsheet_5star_2020_e_n_i_g_m_a`). It replaces the spreadsheet draft in
`content`, with the previous reconstruction retained in `original_excerpt`.
The existing rating, date, spreadsheet and timeline metadata remain intact.
The original page was not independently retrieved; the text is attributed to the
user's restoration, not to a verified source page. The tracker refresh script
preserves the restoration.

## Readable edition review (2026-12-08)

**L0/L1 is complete**, as confirmed by the maintainer. Remaining uncertain
source gaps are documented, nonblocking questions—not unreviewed proofreading.

All proposed repairs with **at least 80% confidence** are implemented. The 16
already-applied edit records that were still attached to partial proposals have
been removed from the pending queue, without deleting their unrelated open
questions. The maintainer's missing-ability reading **The Suspense** is restored
in **23 additional places**, and **“if all asleep” → “I fall asleep”** is applied.
Existing named abilities such as `r p` and table turn are not replaced. The
School of Two Trees music passage (`203279`) now reads **“Thus it begins with
octaves below C, and then moves to B and finally C.”**, using the author’s
confirmed note names without inventing octave numbers, rhythm or tempo.

The follow-up review screened **all 1,071 nonempty dream-body and author-comment
fields** across the **884 entries with prose**, not just the repaired overlay:

| Review outcome | Fields |
| --- | ---: |
| Pass L0/L1 with no open question | **995** |
| Specific unresolved proposals recorded | **60** (68 individual questions) |
| Truncated/recovered excerpts preserved and explicitly noted | **16** |
| Unreviewed or unnoted mechanical defects | **0** |

The other **153 entries have no dream prose to proofread**; they are not claimed
as recovered or complete. Remaining questions have **30–55% confidence**, not
unimplemented 80%+ repairs. They cover missing times/numbers, damaged wording,
uncertain names/music notation, and URLs whose stripped identifiers cannot be
safely reconstructed. The review and author follow-up changed **177 readable fields** (52 new repairs
and 125 refinements), including the long missed punctuation runs in
**Serendipity**. The archive, ratings, dates, titles, tags, lore, and locked
**AQUARIUS** excerpt remain unchanged.

The [review report](reports/readable-edition-review.md) lists every remaining
question. Recheck the result with:

```bash
python3 scripts/readable_edition.py --stats
python3 scripts/readable_edition.py --report --lexical       # every effective prose field
python3 scripts/readable_edition.py --verify
python3 scripts/build_static_site.py --check
```

`--report --lexical` includes contextual candidates, not automatic corrections:
proper names, repeated lyrics, reversed text, dialect variants, and numbered
outlines must not be “fixed” merely to silence a checker. After reviewing future
changes, applying safe repairs and noting uncertain spans, use
`--complete-review` to refresh the checkpoint. A prose/proposal change invalidates
the previous checkpoint; `--verify` then refuses a stale “all reviewed” claim.
`--resolve-queue` only retires explicitly accepted rows with no remaining open
spans, so publishing one safe edit cannot accidentally discard another question
on that field.

## Next steps after L0/L1

The next recommended phase is **metadata/completeness triage**, not another
corpus-wide rewrite. In priority order:

1. **Inventory title/date/provenance gaps.** The archive has **763 missing
   titles**, **736 missing dates**, and **41 month-only dates**. Match verified
   source or author evidence to stable record IDs; keep conflicting dates
   visible, and never interpolate a date from dream-ID order. Start with a
   read-only shortlist before applying any metadata changes.
2. **Recover original text where copies exist.** Prioritize **52 spreadsheet
   reconstructions**, **153 records without prose**, and **16 explicitly partial
   prose fields**. Keep reconstructions and recovered excerpts labelled until a
   real source or author-supplied original replaces them. The **68 remaining
   clarification questions** can be answered opportunistically, without
   reopening the completed L0/L1 screening pass.
3. **Author-only rating review.** Seven `Inferred 1/5` candidates still await
   actual ratings; their inferred badges are not confirmed scores.
4. **Release check and publish when approved.** Re-run browser/accessibility and
   offline-viewing checks, then review and publish this branch through the
   normal pull-request process. Real-device and assistive-technology checks
   remain useful; automated checks are not a full accessibility audit.

A deeper **L2/style pass is optional and not started**. It would need an agreed
scope and proposal-first review, preserving the author's voice, dream logic and
unknown facts rather than silently rewriting them.

## Rating analysis: which dreams are the 1/5s

`reports/worst-dreams-one-star-candidates.md` profiles the author's **1/5 tier** — the 16
entries carrying `dreamjournal_metadata.rating == 1` out of 515 scored records (3.1%) — and
proposes eight unrated dreams to rate. One of the eight has since been confirmed by the author
at 3/5 (see [below](#the-shortlist-is-recorded-in-the-data-as-inferences)). Headlines:

- The tier is **not** "the scariest dreams": it is **blocked agency**. No 1/5 is lucid
  (0/16, against 41% of 5/5s), 8/16 fail to use powers or signature moves, and the tier's
  own author annotations call it *frustrating* (`197626`, `197656`, `205493`).
- The author had already written the theory himself: the **eleven five-star factors** in
  `data/jimdo-lore.json` (`five_star_similarities`) name *"feeling of accomplishment"*,
  *"light / dark balance"*, *"softened ending"*, conversation and lucidity as the dividers.
- The captured score **stops at `dream_id` 213379**; 283 unrated entries sit inside the
  comparable range, and 172 more (plus all 2021–2026 material) have *unknown* ratings. None of
  the 16 one-stars is above `dream_id` 207950, so "no 1/5s in 2017+" is a sampling artefact.
- **The rating is not recoverable from the text.** Leave-one-out naive Bayes scores 0.445 with
  0/16 one-star recall. `scripts/one_star_profile.py` therefore emits a measured motif
  prevalence table and a per-entry checklist, not a score. The only motifs with real lift over
  the 2/5 baseline are *fear stated outright*, *insects/vermin*, *body won't obey* and
  *chased/trapped* — "woke up" and "task failure" are worse than useless.

```bash
python3 scripts/one_star_profile.py                                     # profile + motif table
python3 scripts/one_star_profile.py --scan dream_id_201077 dream_id_204136   # checklist per entry
```

### The shortlist is recorded in the data, as inferences

The seven remaining candidates are tagged in `data/9spaceking-dreams-indexed.json` with a
**separate top-level field**, never `dreamjournal_metadata.rating`:

```json
"inferred_rating": {
  "value": 1, "confidence": "high", "by": "agent-review", "date": "2026-12-07",
  "basis": "grandmother becomes a Gandalf-shadow and the dreamer states …",
  "evidence": "python3 scripts/one_star_profile.py --scan dream_id_204136"
}
```

The page renders these as a **dashed teal `Inferred 1/5` badge** (deliberately unlike the gold
5/5 star and the blue metadata badges), a detail panel that disclaims itself, and the
`◆ Inferred 1/5 (to rate)` filter. `scripts/tag_inferred_ratings.py` applies them idempotently
and **refuses to write over a real score**; `--clear` removes them all. `dream_id_201077` shows
the retirement path: a real score goes in `dreamjournal_metadata.rating` (counted by the
`score:1`–`score:5` filters and the rating chart, and badged as a plain `3/5` on the entry because
`rating_provenance` marks it as author-confirmed — scraped scores stay in the metadata panel), a `rating_provenance` block records how it was confirmed and preserves the old
inference for audit, and the site only shows the inferred badge/panel when no real score exists.
`tests/test_build_static_site.py` asserts no entry ever carries both an active inference and a
real score.

**Former top candidate, now rated: `dream_id_201077`.** Its punctuation was restored from the
author's own reading (all 264 word tokens unchanged, spoken line in quotes, *Jaws* capitalized) and
it was titled **How Does It Feel to Be Betrayed** by the review agent at the author's request. The
author confirmed in conversation on 2026-12-07 that it is **3/5**, not the inferred 1/5:

```json
"dreamjournal_metadata": { "rating": 3, ... },
"rating_provenance": {
  "method": "author_confirmed_in_conversation", "supplied_at": "2026-12-07",
  "previous_inferred_rating": { "value": 1, "confidence": "high", ... }
}
```

The confirmed score lives in the field the site treats as a real Dream Journal score, so it
counts in `score:3` filters and charts and is badged as a plain `3/5` on the entry; the retired
inference is preserved verbatim under
`rating_provenance` and no longer produces an `Inferred 1/5` badge, filter hit, or review-queue
position. `scripts/tag_inferred_ratings.py` no longer shortlists `201077`, and its guard would skip
it anyway. The remaining top candidates are `204136` (grandmother-as-Gandalf, *"I am so scared I
wake up"*), `205583`, and `213295`. Note that `201077` is **not** the *Power Loss* nightmare dated
2015-02-25: the id axis interpolates `201077` to ≈ August 2015, so *Power Loss* is still a missing
record.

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
2. **Titles and dates were not captured upstream.** Three titles were later supplied and confirmed by the user for `dream_id_205388` (Fight as a Hero), `dream_id_201273` (Poor Car Stopping), and `dream_id_197633` (My Heroine); most upstream-only records still have `title: null`, and the 760 appended records have `date: null`. `dream_id` order does not reliably indicate dream date on dreamjournal.net.
3. **Upstream parser splits repaired:** upstream's cleaner split 29 of the 801 rows mid-sentence on the bare words `themes`, `characters`, or `activities` inside prose (26 in the dream body, 3 in `additional_comments`). Each was manually verified and rejoined with the literal split word; repairs are recorded per entry under `machulsky61_source.rejoined_columns`.
   - In `dream_id_205388`, `additional_author_text` was cut at a *second* occurrence of `characters` whose tail is absent upstream (`machulsky61_source.additional_comments_truncated_upstream: true`).
   - Misrouted `activities ... add l` tag soup was separated back into `dreamjournal_metadata.activities`.
4. **Ratings/metadata (`dreamjournal_metadata`):** upstream `-1` sentinels were converted to `null`. Note that upstream `cohesion` equals `1` on 724 of 801 rows (likely an upstream scraping artifact), so treat `cohesion` cautiously.

See `limitations` and `sources.machulsky61` inside the JSON for the machine-readable provenance and caveats.

## Manual punctuation review

The upstream export removed every punctuation mark and all capitalization, so the
stored dream prose runs together. `scripts/proofread_entries.py` restores only the
mechanical parts (final period, `I`, known names); the editorial pass — sentence
boundaries, commas, quotation marks, apostrophes, capitalization — is a
record-by-record review stored in `manual_punctuation_review.batches`.

The review ran in **reader-priority order, then newest dream to oldest**, and is
**complete**: the two highlight tiers (122 fields — 101 punctuated and 21
confirmed already correct) came first, then the remaining 857 long-tail fields
(~620K characters) from `dream_id_213404` down to `dream_id_197622`.

Final state, locked by the dataset checkpoint and asserted by the test suite:

| Count | Value |
| --- | --- |
| Fields reviewed | **979** |
| Edited | **918** |
| Filed unchanged | **41** |
| Filed unresolved (kept as stored, reason recorded) | **241** |
| Declared word-level fixes | **196** |
| Review batches | **79** (64 of them newest-first) |
| Pending fields / chars | **0 / 0** |

```bash
python3 scripts/punctuate_entries.py --stats                     # pending work by tier
python3 scripts/punctuate_entries.py --queue batch-014 --tier highlights --max-chars 7000
python3 scripts/punctuate_entries.py --apply /tmp/review-014.txt --batch batch-014
python3 scripts/punctuate_entries.py --verify                    # re-check every applied field
```

Applying a batch enforces the review rules:

- **No new content.** Every batch is checked so that the field's letters and digits
  are unchanged; only punctuation and capitalization may differ. Repaired glued
  words or dropped words must be declared on a `!fix:` line and are stored with
  the batch, so each field's wording change is auditable. Across all highlight
  batches only **5** word-level fixes were needed.
- **Stale files cannot overwrite.** Each queued block carries the stored text's
  SHA-256; an apply whose hash no longer matches is refused.
- **Readable output.** Applied fields must start with a capital, end with terminal
  punctuation, and contain no double spaces or space-before-punctuation.
- **Uncertain text stays.** Where upstream deleted digits (ranks, ages, tempos,
  counts, years) or mangled a phrase beyond safe reconstruction, the text is left
  in place, kept verbatim inside quotes, or split only at an obvious word seam,
  and the reason is recorded under `unresolved` instead of being guessed at.

`tests/test_punctuate_entries.py` locks the comparison rules, the verify pass, the
tiered queue, and the "recorded, not rewritten" behaviour for unresolved fields.

Because the pass is finished, `--queue` now reports `0 pending`; `next_batch`
(`batch-newest-065`) is only the next label that would be used if new records
were imported. The batch loop, validation rules and editorial conventions above
are the operating manual for that case. Where upstream deleted digits (ranks,
ages, tempos, counts, years) or mangled a phrase beyond safe reconstruction, the
text was left as stored with a recorded `!note:` rather than guessed at; four
additional glued `quot` entity fragments that the earlier word-bounded sweep
missed (`202198`, `201891`, `197654`, `197643`) were rendered with declared
fixes.

## Spell check

`scripts/spellcheck_entries.py` applies a conservative proofreading pass over each entry's own prose (`content`, `additional_author_text`, `title`):

- **216 entries** changed: **283** whole-word misspelling corrections (e.g. `recieve` → `receive`, `seperate` → `separate`, `asain` → `asian`, `musuem` → `museum`, `occuring` → `occurring`, `pheonix` → `phoenix`, `availible` → `available`, `buildling` → `building`, `suspence` → `suspense`, `subconsious` → `subconscious`) plus **7** obvious grammar fixes in the readable entries (e.g. "As the get dangerously close" → "As they get dangerously close", "she smile and states" → "she smiles and states", "the two enemies power over me" → "the two enemies overpower me").
- Matching is case-insensitive and preserves each field's capitalization, so the normalized lowercase bodies stay lowercase.
- **Deliberately not changed:** proper nouns, fandom terms, and dream-specific character/person names; the documented machulsky61 normalization artefacts (lowercasing, stripped punctuation/apostrophes, removed digits, and words glued by upstream inline-HTML removal such as `thenew laneincredibly`); and the `notes` / `original_excerpt` provenance fields.

- A follow-up offline pass guided by [`harper-py`](https://github.com/Maksim-Burtsev/harper-py) (Apache-2.0 Rust grammar/spell checker scanned in overlapping 28-word windows over unpunctuated `machulsky61` prose) added **109** more glued-word splits across **88** entries in `scripts/fix_normalization.py` plus **52** spelling/irregular-verb fixes and **37** context-verified grammar/article/repeated-word/currency fixes across **82** entries in `scripts/spellcheck_entries.py` (while explicitly locking `dream_id_228521` *AQUARIUS* verbatim).

```bash
python3 scripts/spellcheck_entries.py                 # apply in place (idempotent)
python3 scripts/spellcheck_entries.py --report        # dry run: list every change
python3 scripts/spellcheck_entries.py --harper-audit  # optional offline audit (needs pip install harper-py)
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

### 52 draft entries for the spreadsheet-only dreams

Aug 2017 – Jan 2021 and Sep 2022 fall outside the dataset's coverage window (the `machulsky61` scrape stops around June 2017, Wayback dream-list chunks 2–27 were never transcribed, and the last snapshot is 2022-07-11), so 54 five-star dreams had no counterpart in the dataset. As the journal owner asked, those are now part of the dataset as clearly-marked drafts (two, **Demonstration** and **E N I G M A**, have since gained user-supplied text — see above):

- `record_id` is stable (`spreadsheet_5star_<year>_<slug>`), so re-running the script updates rather than duplicates them; they are appended after the existing records in date order.
- `content_status` is `spreadsheet_events_draft` and `content_provenance.original_dream_text_recovered` is `false` — these entries must never be mistaken for the author's prose.
- `content` is a short reconstruction built **only** from spreadsheet data: the numbered `Events` outline, the colour/feel notes, the `Overall, Theory` one-line summary and rating trend, cell comments (e.g. ACTION! ROMANCE!'s "step class", E N I G M A's "charisma"/"ice ice"/"true synth" easter eggs, Violin fantasy's "Inside a car"), and the calendar placement. Beats are therefore named by category ("Fight", "Music", "Kiss") instead of being described.
- `five_star_spreadsheet` keeps every raw field (`events_listed`, `events_count`, colours, genre, mood, emotions, `size_of_dream`, `notable_feature`, `powerful_moment`, `want_to_redo`, `inspiration`, `dream_sign`, `sheet_notes`, `rating_trend`, `spreadsheet_comments`, grouping, calendar slot) plus `why_no_dataset_match`.

Coverage: 5 drafts from 2017, 16 from 2018, 9 from 2019, 22 from 2020, 1 from 2021 (`Sentinel's Abyss`) and 1 from 2022 (`Futurama`, calendar-only). Together with the 59 labels that is **113 five-star dreams**; the `Overall, Theory` distribution still reads 78 five-star dreams "correct as of 5/25/2020", i.e. before the rest of 2020 and 2021–2022 were added.

```bash
python3 scripts/label_five_star_dreams.py            # apply in place (idempotent)
```

The run is recorded in `sources.five_star_dreams_spreadsheet` (counts, the draft index, the draft policy, and the per-dream reasons they had no dataset match) and a `spreadsheet_events_draft` caveat is appended to `limitations`. A draft that has since gained user-supplied text (`Demonstration` or `E N I G M A`) keeps that text and its preserved draft when the script is re-run. `scripts/spellcheck_entries.py` and `scripts/fix_normalization.py` are no-ops on these drafts, so the three scripts can be run in any order.

## Jimdo website & Time.Graphics timeline (dataset version 4)

`scripts/import_jimdo_and_timeline.py` enriches `data/9spaceking-dreams-indexed.json` from `data/dream-timeline.json` (backup of [`time.graphics/line/135467`](https://time.graphics/line/135467), updated `2021-06-02`) and `data/jimdo-lore.json` (backup of [`9skdream.jimdofree.com`](https://9skdream.jimdofree.com/)). It is **idempotent** and never modifies dream prose (`content`, `additional_author_text`), ratings, content statuses, or `AQUARIUS` (`dream_id_228521`).

```bash
python3 scripts/import_jimdo_and_timeline.py            # apply in place (idempotent)
python3 scripts/import_jimdo_and_timeline.py --report   # dry-run change list
python3 scripts/import_jimdo_and_timeline.py --check    # exit 1 if out of sync
```

- **Titles & dates filled conservatively:** 43 previously untitled entries gained verified titles (`untitled` 807 → 764, alongside the 3 user-confirmed titles on `main`; the remaining 763 were named by the reviewing agent on 2026-12-08 — see *Agent-chosen titles* below), 34 undated entries gained exact non-conflicting dates (`undated` 764 → 730), and 13 month-only 5/5 spreadsheet drafts were upgraded to exact day-level dates (`month-only` 54 → 41, with `previous_date` preserved in provenance).
- **Guessed, wrong, and conflicting dates preserved:** Early timeline entries flagged `guessed` or `wrong_date` (`dream_id_197621`, `dream_id_197656`, `dream_id_197686`) stay undated in `entry.date`. Cross-source conflicts (`dream_id_217674`: indexed `2025-05-27` vs. Jimdo `2018`; `dream_id_228521` *AQUARIUS*: locked `2021-02-18` vs. timeline `2021-02-28`; `dream_id_197694`: `2013-06-30` vs. July 2013; `dream_id_202465`: `2015-09-10` vs. Oct 2015; *Incredible Hotel*: `2017-12-31` vs. Feb 2019 draft) are preserved rather than silently overwritten, and surfaced on both entry detail pages and `#view=insights`.
- **Privacy & offline media:** Real-life classmates' surnames from `/dream-characters/other-characters/` are shortened to first names only, and the footer contact email address is omitted. Third-party images (`image.jimcdn.com` avatar, `s18.postimg.org` screenshot for `dream_id_200522`) and `"The Suspense"` (`onlinesequencer.net/1736967`) are recorded as external provenance references rather than hotlinked so the offline static build issues zero network requests.

## Agent-chosen titles for the untitled dreams (2026-12-08)

The source journal never exposed a title for 763 of its 1,037 entries. On 2026-12-08 the journal owner asked the reviewing agent to name every one of them, preferring cool, stylish titles. Those names now live in **`data/9spaceking-dreams-agent-titles.json`** (763 titles, one per previously untitled `record_id`) and are applied to `data/9spaceking-dreams-indexed.json` by **`scripts/name_untitled_dreams.py`**, which is idempotent and refuses to overwrite a title that came from another source.

```bash
python3 scripts/name_untitled_dreams.py            # preview the 25 first changes
python3 scripts/name_untitled_dreams.py --apply    # write the dataset
python3 scripts/name_untitled_dreams.py --check    # exit 1 if out of sync
python3 scripts/build_static_site.py               # regenerate docs/
```

- **Honest provenance:** these are *agent-chosen* titles, not recovered Dream Journal titles. Every one carries `title_provenance.method = "agent_chosen_title_at_user_request"`, `chosen_by = "review agent (LLM)"`, the request date, and a note saying the source record had no title. Entry pages already render `title_provenance.note` as a **Title note**, so a reader can always tell an invented name from a recovered one (`user_supplied_link`, `user_confirmed_match_from_supplied_url`, `renamed_at_user_request`, or a title imported from Jimdo / Time.Graphics).
- **Unique by construction:** the script rejects duplicate names across the whole journal (case-insensitive) and requires every title to stay under 200 characters. `--check` is the CI guard, and `tests/test_agent_titles.py` additionally asserts that no entry is left untitled, that all 763 names have the expected provenance, and that the title file and dataset agree.
- **One earlier agent-chosen name:** `dream_id_201077` (*How Does It Feel to Be Betrayed*) was already named by the agent on 2026-12-07, so the sync manifest flags **764** agent-chosen titles in total (763 from this pass plus that earlier one).
- **Everyday effects:** the names are ordinary titles everywhere else — search, the year jump bar, related dreams, Arc navigation, Markdown/JSON export, the timeline's matched entries, and the static payload. The old `Untitled · #id` fallback in `web/app.js` now has no entry to render.
- **Regenerating the names:** edit the title file (keep ids and titles unique), run `--apply`, then rebuild `docs/`. Do **not** copy these titles into `also_known_as`; that field is reserved for names the source actually recorded.

## DreamJournal.net sync manifest (2026-12-08)

DreamJournal.net was unavailable when this backup was assembled, so a future reconnect needs a stable way to find each record again. **`data/9spaceking-dreams-sync-manifest.json`** is that bridge. It is generated from the dataset and lists every entry with:

- `record_id`, `dreamjournal_id`, `source_kind`, the captured `source_url`, and a constructed `canonical_url` of the form `http://www.dreamjournal.net/journal/dream/username/9spaceking/dream_id/<id>`;
- the current `title`, `title_origin` (`agent_chosen`, `captured_source`, `jimdo_website`, `time_graphics_timeline`, `five_star_tracker`, `user_supplied`, `user_confirmed`, `renamed_by_owner`), and `title_provenance_method` when recorded;
- `date`, `content_status`, `syncable`, and `needs_source_title_check`;
- a `note` for the 60 entries that have no DreamJournal ID (homepage snippets, direct entries, spreadsheet drafts).

```bash
python3 scripts/build_sync_manifest.py            # write the manifest
python3 scripts/build_sync_manifest.py --report   # summary only
python3 scripts/build_sync_manifest.py --check    # exit 1 if out of date
```

**When the site returns:** fetch each `canonical_url` (or the captured `source_url`), compare the page title with the manifest, and only replace an `agent_chosen` title with a title actually seen on the page — keeping the old name in `title_provenance.previous_title` and recording `method = "recovered_from_source"`. Update a date or prose field only from that same observed page, and keep conflicts documented instead of silently overwriting them. Then regenerate this manifest so the pending checks reflect the sync.

The manifest is deterministic (no timestamps beyond the dataset's own `snapshot` date) and `tests/test_sync_manifest.py` keeps it in lockstep with the dataset, while `--check` is the CI guard. It is derived data: never edit it by hand — edit the dataset and regenerate.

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

## Earlier one-off search server (not needed)

An earlier change on a side branch added `scripts/search_server.py`, a Python server that paginated `/api/search` and `/api/dream` from the JSON. It was never merged, and the static page above does not need it: the browser searches the same entries client-side, so there is no server to start, and the same `docs/` folder works from `file://`, a local static server (`python3 -m http.server -d docs 8000`), or a hosted static site. The static build is generated from `web/` and checked by the tests in `tests/`.

### Add and publish a dream

1. Open the site (or `docs/index.html` locally) and expand **Add Entry**.
   Enter a title and dream text, optionally add a dream date and **Author comments**,
   and click **Download entry JSON**. Nothing is uploaded. Comments are part of
   your entry, not a public visitor comment thread.
2. From the repo root, run:

   ```sh
   python3 scripts/import_entry.py ~/Downloads/dream-entry.json
   python3 scripts/build_static_site.py --check
   git add data/9spaceking-dreams-indexed.json docs/
   git diff --cached --stat
   ```

   The importer validates the file, rejects repeat imports by entry ID, appends
   to the source dataset, and rebuilds `docs/`. Comments are stored in
   `additional_author_text` and become searchable and visible in the entry.
3. Review the staged text before committing. Once the commit lands on `main`,
   GitHub Pages publishes it. Keep private drafts and downloads out of Git.
   To add another dream, clear the form first so it gets a new entry ID.
