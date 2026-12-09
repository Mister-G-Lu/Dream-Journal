# Readable edition: L0/L1 review

**L0/L1 complete, confirmed by the maintainer on 2026-12-08. Original archive preserved byte-for-byte.**

**Current status (2026-12-08): the active clarification queue is closed — 0 fields / 0 questions.** The final author clarification identifies `Her daughter` in `dream_id_212525` as the “aforementioned daughter.” All author readings and the history of tentative interpretations are recorded in the [resolutions log](../data/9spaceking-dreams-readable-resolutions.json). This does not recover missing source originals or complete the 16 explicitly partial excerpts.

Remaining source gaps are a documented, nonblocking recovery backlog, not unfinished L0/L1 screening.

**Earlier author follow-up checkpoint (2026-12-08):** At that point, omitted numbers in the low-confidence items for starting coordinates, font size/duration, corrupted bra-size values, watch time, and classroom rank system had been marked `<unknown>`. Suggested readings for **Energy Game** and **Star Girl** were also applied with tentative, author-supplied status documented. The queue at that historical checkpoint contained **46 fields / 51 questions**; later author follow-ups have since closed it.

## Original full-pass checkpoint result

The initial checkpoint covers all **1,071 nonempty prose fields** (dream bodies and author comments) across **884 entries with text** in the 1,037-entry archive. The other **153 entries have no prose**; no text has been invented for them.

| Outcome | Fields |
| --- | ---: |
| Pass L0/L1 with no question in its queue | **1002** |
| Unanswered proposals explicitly recorded | **53** (59 questions) |
| Truncated / recovered excerpts preserved and noted | **16** |
| Unreviewed fields or unnoted mechanical findings | **0** |

These outcomes total 1,071 fields. A safe repair can be published while a different question on the same field remains open; it is counted in the proposal row, not falsely marked fully resolved.

## Format-break line structure (2026-12-09)

The three recovered format-break entries had been flattened to a single paragraph by upstream preprocessing. Their structure is still visible in the surviving prose itself — SCP record fields, one pseudo-code statement per line, scene transitions — so each was re-paragraphed as **L0 only** (blank lines inserted, no word added, removed or reordered):

| Record | Entry | Paragraphs | Basis |
| --- | --- | ---: | --- |
| `dream_id_217674` | Final SCP-682 Termination Log | 5 | `Item:` / `Tissue Test Record:` / `Termination Test Record:` / the expunged-events narrative / the termination account |
| `dream_id_203219` | The Program | 9 | the framing sentence, then one statement per line from `Dream begin.` to `End program.` |
| `dream_id_199064` | Cool Movie | 4 | the framing sentence, the middle section, `The scene flashes…`, the ending |

Applied through `readable_edition.py --apply` as batch `format-break-line-structure-2026-12-09`; the letter/digit invariant was asserted before applying and `--verify` re-checks it. The fourth format break (Lipogram Story) has no recovered text, so it has no line structure to restore. Line breaks beyond paragraph boundaries (indentation, blank lines inside the SCP log) are **not** recovered and were not invented.

## Applied and retired

- **80%+ L0/L1 proposals:** all qualifying proposed repairs at or above the threshold from that review are implemented. Sixteen accepted edit records were already published but still attached to partial proposals; those pending stubs are now removed. Confidence applies to the individual proposed repair, not to already-correct prose elsewhere in its field.
- **Missing abilities:** restored **The Suspense in 23 places**, including additional omissions found by the full scan. Existing named powers (`r p`, table turn, etc.) are retained. The missing name and the later missing object in `203261`, the missing quoted name in `209292`, and the omitted reference in the `207431` author comment are closed.
- **Author correction:** `203060` now ends with **“and I fall asleep.”** Its proposal is removed.
- **Partial questions at the initial checkpoint:** `203633` then had “with the help of The Suspense ability” while its damaged war/tribe clause remained proposed; the times in `204036` and ratings in `207526` were also left open at that point. Later author follow-ups addressed these and the other queue questions; the current queue is empty.
- **Author-confirmed music:** `203279` (School of Two Trees) now ends **“Thus it begins with octaves below C, and then moves to B and finally C.”** The author identified the notes as C → B → C; its corrupted-notation question is closed. No octave numbers, rhythm or tempo were inferred.
- **Full pass and follow-up:** 177 readable fields changed: **52 newly repaired fields and 125 refinements**. Repairs include spelling/grammar, glued seams, punctuation, quotation boundaries, explicit unknown-number markers in clear numeric gaps, and the long previously unpunctuated runs in **Serendipity**. No deleted numeric value was reconstructed as a fact.
- **Queue reconciliation:** the original review closed eight fields and added fourteen, leaving 60 fields and 68 questions. Subsequent author responses accepted wording, supplied readings, marked unknown values, and preserved uncertainty where requested. At the historical 46-field / 51-question checkpoint, the active queue still contained only nonblocking clarification questions. Further follow-ups resolved the final items, including the last `dream_id_212525.content` referent, “aforementioned daughter.” The active queue is now **0 fields / 0 questions**; see the resolutions log for the full decision history.

The compact readable edition now contains **662 repaired fields** and **600 declared repair spans**. The [accepted-resolutions log](../data/9spaceking-dreams-readable-resolutions.json) contains **221 resolution records**; it records decisions and is not an open work queue.

## Review and verification

- Screened every effective body and author comment, including unchanged archive fallbacks, with deterministic mechanical checks, contextual lexical / numeric-gap / missing-ability / malformed-link checks, and an offline Harper spelling/grammar candidate scan. Reviewed candidates in context rather than applying checker output blindly.
- Preserved intentional repetition, lyrics, pseudo-code, the reversed passage in `203803`, unusual dream logic, valid dialect variants, and uncertain character names. These are not defects solely because a checker dislikes them.
- L0 changes preserve every source letter/digit. Every L1 letter/digit change is covered by a declared replacement span and reason. The verifier now rejects undeclared changes, stale replacement spans, stale source hashes, and individual spacing defects.
- A digest-bound checkpoint covers the exact source/effective prose and pending questions. New or changed prose/questions invalidate it. The full audit does not skip fields merely because they already have an overlay.
- Queue retirement requires explicit acceptance and no remaining unresolved spans. An unrelated question on the same field is never silently retired.
- Ratings, dates, titles, tags, lore, and the locked AQUARIUS excerpt were not modified. Truncated tails were not completed.

Reproduce the checks:

```bash
python3 scripts/readable_edition.py --stats
python3 scripts/readable_edition.py --report --lexical
python3 scripts/readable_edition.py --verify
python3 scripts/build_static_site.py --check
python3 -m unittest discover -s tests
```

**Current validation (2026-12-09):** all **88 Python tests** and both jsdom suites (`test:smoke`, `test:lore`) pass on Node 22, and the readable-edition verifier, the sync-manifest/title/label checks and the rebuilt `docs/` freshness check all pass. The earlier figures of 135 and 83 tests belong to the retired standalone review run and its checkpoint.

`--report --lexical` intentionally includes false-positive review candidates (for example musical note repetitions and the reversed passage); it is not an automatic rewrite list. Only run `--complete-review` after reviewing future candidates and applying or noting them.

Archive SHA-256 (re-confirmed 2026-12-09): `0afae5b0755452cd7db62d81da30d7a9e28dc9e5099245e8591ab10b9cf4a6e8`.

## Handoff / next steps

L0/L1 screening is complete. **Updated 2026-12-09:** every entry now has a title (763 agent-chosen titles await source checks; no entry is untitled), 736 entries still have no date, and 54 carry month-only dates (`date` = `YYYY-MM`). The remaining work is a **read-only metadata/completeness inventory** that distinguishes recoverable source evidence from facts only the author can supply. Follow with original-text recovery (52 spreadsheet drafts, 153 records without prose, and 16 partial prose fields), author review of the seven inferred ratings, and release/browser checks before publishing. See [the prioritized next steps](../README.md#next-steps).

The table below preserves the **initial 59-question checkpoint** for historical reference; those entries are not active proposals. The live machine-readable queue is empty. Later decisions are in the [resolutions log](../data/9spaceking-dreams-readable-resolutions.json). A subsequent [five-star L2–L4 review](l2-l4-review.md#five-star-review) records separate source-gap findings.

## Initial question snapshot (historical; no longer active)

The machine-readable source of truth for current open questions is [readable-proposals.json](../data/9spaceking-dreams-readable-proposals.json), which currently contains **0 fields / 0 questions**. The table below is retained only to document the original checkpoint; its spans and reasons must not be treated as pending.

| Record | Field | Unresolved span | Confidence / reason |
| --- | --- | --- | --- |
| `dream_id_213362` | Dream | `starting from as I venture` | 35% — The starting coordinates were stripped upstream; the number or coordinate pair cannot be recovered. |
| `dream_id_212525` | Dream | `thinking her daughter disappear` | 55% — The relationship or pronoun referent is unclear; the surrounding text refers to the king and his daughter. |
| `dream_id_212525` | Dream | `Her daughter also gave off the illusion` | 55% — The relationship or pronoun referent is unclear; the surrounding text refers to the king and his daughter. |
| `dream_id_211807` | Dream | `looking like point font` | 35% — The font size was removed upstream; no numeric size is inferred. |
| `dream_id_211807` | Dream | `the first is for months then onwards` | 35% — Stage durations or thresholds are missing; their values cannot be recovered. |
| `dream_id_211601` | Dream | `She told me she has found one better than her current one, — me no bedroom closets this time, eha, well, my brother's room is not a closet exactly` | 40% — The dialogue and speaker labels are corrupted; the wording and attribution are unclear. |
| `dream_id_211306` | Dream | `guessing random numbers such asaorai, probably meant to say a based upon this progression` | 35% — The sizes and intended progression are corrupted and cannot be reconstructed safely. |
| `dream_id_210955` | Dream | `a marco f king star girl` | 35% — The parody lyric is corrupted and the intended wording is uncertain. |
| `dream_id_210680` | Dream | `if they would help us the paper loads` | 35% — The quoted phrase is corrupted and its intended wording is uncertain. |
| `dream_id_210272` | Author comment | `that left it was over` | 35% — The intended wording connecting the title and earlier dream is uncertain. |
| `dream_id_210212` | Dream | `as my watch reads` | 35% — The time shown on the watch is omitted; it cannot be reconstructed. |
| `dream_id_209700` | Dream | `as a stepping for going up` | 50% — “Stepping” may mean a step, a foothold, or a stepping stone; the missing noun or intended form cannot be recovered confidently. |
| `dream_id_209699` | Dream | `as I have thousands of light the energy in the game` | 30% — The game description is corrupted and cannot be reconstructed reliably. |
| `dream_id_209472` | Dream | `does not work of the time` | 35% — The missing proportion of time cannot be recovered. |
| `dream_id_209403` | Dream | `https www reddit com r quiver comments plw and_shes_spent` | 35% — The Reddit URL has lost punctuation and possibly digits from its post ID; preserve the text rather than invent a destination. |
| `dream_id_209257` | Dream | `some sn which makes fun of` | 45% — The apparent show abbreviation “sn” is uncertain; the source does not establish its expansion. |
| `dream_id_208764` | Dream | `my steps goal` | 40% — The missing description or number for the goal is uncertain. |
| `dream_id_208655` | Dream | `good time soul sister she was mine I'm yours you're going to go far kid complicated you raise me up one night town drive by crystallize waka waka africa star machine the magic inside we could happen let me go` | 40% — The unpunctuated song list has uncertain title boundaries. |
| `dream_id_207945` | Author comment | `was Mastermind, was the dream guide, had Doctor Who, and was Sora and Shiro` | 35% — The references preceding these dream characters appear omitted and cannot be recovered. |
| `dream_id_207796` | Dream | `the other half from modern s` | 35% — The omitted decade is unknown. |
| `dream_id_207687` | Dream | `it skips to from almost instantly, then goes to floor something just as fast. I go back down to and all the way up to` | 35% — Several elevator floor numbers are missing; their positions and destinations are unclear. |
| `dream_id_207623` | Dream | `the ship is at least floors high` | 35% — Several floor and exit numbers are omitted, including in the evacuation announcement. |
| `dream_id_207526` | Dream | `the movie's ratings have dropped to on rotten tomatoes` | 35% — Several ratings and other values are missing, and their formats are unclear. |
| `dream_id_207526` | Dream | `the very first time I get.` | 45% — The final phrase is incomplete; it may refer to an opportunity but the exact missing words are uncertain. |
| `dream_id_207031` | Dream | `traps that would allow me to alert this man's locations or actions` | 55% — The intended recipient or meaning of “alert” is unclear. |
| `dream_id_206797` | Author comment | `impossible to be true on` | 35% — The date or other information following “on” appears to be missing. |
| `dream_id_206797` | Author comment | `false on` | 35% — The information following “on” appears to be missing. |
| `dream_id_205479` | Dream | `there are multiple of steps necessary` | 50% — It is unclear whether a count was omitted or “of” is extraneous. |
| `dream_id_205193` | Dream | `I slip past lightings and guards` | 50% — It is unclear whether “lightings” refers to lights, lighting installations, or is a damaged word; do not silently select a different obstacle. |
| `dream_id_205069` | Dream | `Each resembled in a box` | 50% — The intended verb is unclear; perhaps the items appeared or were represented in boxes. |
| `dream_id_204981` | Dream | `suitcases leading through a sifting black mats` | 45% — The description is damaged; the intended noun and action are unclear. |
| `dream_id_204887` | Dream | `those words turn into the messages top` | 45% — The wording is unclear and could involve a lost word boundary. |
| `dream_id_204859` | Author comment | `https www noteFlight com scores view acdbabcedefddaccdff` | 35% — This normalized Noteflight score link has lost punctuation and possibly digits from its identifier; the exact destination is unknown. |
| `dream_id_204504` | Dream | `then across a barbed wire` | 40% — The action before “across” is missing; its exact wording is not recoverable. |
| `dream_id_204479` | Dream | `Is first name sigglename meant to look and sound like suggest, name, last name.` | 35% — The name description is damaged and cannot be reconstructed confidently. |
| `dream_id_204443` | Dream | `in lower caseglas well as an extra screen welcoming me with nonsenseng lsvcmhere` | 35% — Text is corrupted; the intended words cannot be fully reconstructed. |
| `dream_id_204185` | Dream | `noting it with are` | 40% — The notation is unclear and may be corrupted. |
| `dream_id_204036` | Dream | `my watch already said` | 35% — The watch reading appears to be missing. |
| `dream_id_204036` | Dream | `needed to be back around.` | 35% — The return time appears to be missing. |
| `dream_id_204036` | Dream | `I wake up at,` | 35% — The wake-up time appears to be missing. |
| `dream_id_203977` | Dream | `Even Needs he seemed to be at a lack of words` | 40% — Unclear whether “Needs” is a name or corrupted text. |
| `dream_id_203904` | Dream | `the font looks like, therefore` | 35% — The font description appears to be missing; its appearance cannot be inferred. |
| `dream_id_203698` | Author comment | `my actual birthday is.` | 35% — The birthday date appears to be missing. |
| `dream_id_203633` | Dream | `they are warring with the because being an elite force sent to the core to negotiate peace` | 35% — This clause appears corrupted and the missing words cannot be recovered confidently. |
| `dream_id_203474` | Dream | `Various things happen, although I cannot remember the entire scenery, concludes with my voice` | 50% — The subject of the concluding clause is unclear or missing. |
| `dream_id_203436` | Dream | `I begin to doubt the partner whoever chose` | 50% — It is unclear who chose the partner and how the clause was intended. |
| `dream_id_203260` | Dream | `Teachers begin at are of a rank and you get promoted up of a rank each week, up to rank, for ranks in total` | 30% — Several ranks and quantities appear to be missing. |
| `dream_id_203087` | Dream | `pointless sites com` | 45% — The website address has lost punctuation and cannot be confidently reconstructed. |
| `dream_id_202848` | Dream | `he is mechanical model, model model, yellow model` | 40% — The description of the dream-journal models is damaged; the original labels or word boundaries cannot be established. |
| `dream_id_202554` | Dream | `named Cory Corey` | 50% — The source contains two possible spellings of the name. |
| `dream_id_202551` | Dream | `went to sleep at am` | 35% — The sleep time was removed upstream; it is not recoverable from the surviving text. |
| `dream_id_202479` | Dream | `I my presentation remembered this detail` | 45% — The relationship between the narrator and the presentation is unclear. |
| `dream_id_198889` | Dream | `the girl protagonist dances with her boyfriend's it's complicated` | 45% — The relationship description and punctuation are unclear; the intended wording is uncertain. |
| `dream_id_197727` | Dream | `Show name, show motto: I'm name and she's name` | 35% — These name and motto placeholders cannot be expanded confidently. |
| `dream_id_197690` | Dream | `the alarm showing and beeping` | 45% — A displayed time may be missing. |
| `dream_id_197689` | Author comment | `I could mandatory change how I sang` | 45% — “Mandatory” may be a typo for an adverb or a different word; the intended mechanism is uncertain. |
| `dream_id_197678` | Author comment | `It is inferred that I could make my vision even better, than perfect vision is very arguable because is just the normal vision` | 45% — The sentence has multiple possible interpretations and cannot be repaired confidently. |
| `dream_id_197627` | Author comment | `Is the usual time I get home from school.` | 35% — The time appears to be missing. |
| `dream_id_197625` | Author comment | `the promise of amazing.` | 35% — The noun or phrase following amazing appears incomplete and cannot be inferred reliably. |

## Preserved-excerpt notes

These 16 excerpts are explicitly partial. Missing endings are not L0/L1 repairs and must not be invented.

- `dream_id_236337` — The man the legend the suspense: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_236265` — 9sk-Impact: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_236228` — Perfect Murder-: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_236140` — Power Trip: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_236123` — Eternum Sunshine of Spotless Mind: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_236087` — Dungeons and Dragons 2000th dream: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_236006` — Malenia Blade of Miquela: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_236005` — Interest in A New Girl: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_228521` — AQUARIUS: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_214090`: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_214018`: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_213998`: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_213904`: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_213896`: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `dream_id_213868`: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
- `spreadsheet_5star_2020_demonstration` — Demonstration: Source is explicitly truncated; do not invent a terminal boundary or complete clipped words.
