# Handoff: manual punctuation review

**Status:** the two reader-priority tiers are complete; the long tail is
**in progress, newest dreams first**. This document is the operating manual for
continuing the work.

## Where things stand

| Tier | Scope | State |
| --- | --- | --- |
| 5-star tracker dreams | 63 fields | ✅ reviewed |
| Landmarks / milestones | 59 fields | ✅ reviewed |
| Everything else | 857 fields, ~620K chars | 🟨 256 done newest→oldest; **547 left** |
| HTML entity names in prose | 6 known fields | ✅ **none left anywhere** |

Totals so far: **433 fields reviewed** across 36 review batches (21 of them
newest-first). Batches `batch-newest-001` … `batch-newest-021` have cleared dream
IDs `207131`–`213404` — the newest 256 fields — leaving **547 fields, ~380K chars**
pending, all of them older dreams, plus one out-of-order field re-opened to
finish the entity sweep. The declared word-level fixes are glued seams and
`quot`/`ldquo`/`mdash` entity fragments only, never rewordings.

### Entity names: done, everywhere

`batch-entity-render` closed the last one. A word-bounded sweep for
`hellip|ldquo|rdquo|quot|mdash|ndash|nbsp|amp|apos|lsquo|rsquo` over `content`
and `additional_author_text` across **every** `content_status`, reviewed or not,
now returns **0 hits**. Only `dream_id_211601.content` was still affected (three
`hellip` runs, rendered as `…` with a declared fix); its four `--` runs from the
earlier `mdash` pass were normalised to `—`. Five other fields
(`212214`, `213007`, `211337`, `209274`, `207559`) were already rendered in
earlier batches. Remember the sweep must be word-bounded and scoped to prose:
a bare search matches `amp` inside "example" and `quot` inside every review
`notes` field, which legitimately quotes the corrupted text.

Check the live numbers any time:

```bash
python3 scripts/punctuate_entries.py --stats      # pending by tier
python3 scripts/punctuate_entries.py --verify     # re-check applied batches
```

## What the problem actually is

`content` / `additional_author_text` of the 794 records with
`content_status: "machulsky61_full_text_normalized"` are complete-length dream
text, but upstream preprocessing:

1. removed **all punctuation** (so sentences run together),
2. lowercased everything,
3. **deleted every digit** — years, ages, ranks ("my ?th favourite dream"),
   tempos, counts, star ratings,
4. sometimes glued words across inline HTML (`slayedthegold`,
   `awaterarea`, `beyougettheidea`-style seams),
5. left HTML entity fragments (`quot`, `ldquo`), and
6. occasionally mangled a line beyond recovery.

`scripts/proofread_entries.py` already handled the mechanical part (final
period, `I`, known names). This work is the **editorial** part.

## The loop (one batch per turn)

```bash
# 1. pull a batch (~6–14K chars is a comfortable turn; smaller is fine)
#    --order newest walks the backlog from the newest dream to the oldest.
python3 scripts/punctuate_entries.py --queue batch-014 --tier all --order newest \
    --max-chars 12000 > /tmp/batch-014.txt

# 2. read it, then write /tmp/review-014.txt in the same format:
#      @@ <record_id> | <field>
#      !sha: <keep the sha exactly as queued>
#      <punctuated text>

# 3. apply (validates, records, writes the dataset)
python3 scripts/punctuate_entries.py --apply /tmp/review-014.txt --batch batch-014

# 4. rebuild the site and run the suite
python3 scripts/build_site.py 2>/dev/null || python3 scripts/build_static_site.py
python3 -m unittest discover -s tests
git add -A && git commit -m "Punctuate batch 014: …"
```

Use `--tier highlights` only if you ever want to revisit those.

**Ordering.** The backlog is worked **newest dream to oldest**. The 760 appended
machulsky61 records carry no dates, so the only age signal is `dream_id`: the ids
grow over time, and the dataset's existing entries are already newest-first
(`dream_id_203850` down to `dream_id_197621`). `--order newest` therefore sorts by
descending numeric `dream_id`, then by the record's own field order
(`content` before `additional_author_text`). The default `--order size` keeps the
old smallest-field-first behaviour if you ever want the cheap wins.

## Rules the validator enforces (and why)

- **Letters and digits must be unchanged.** Punctuation and capitalization are
  free; anything else needs a `!fix:` line, e.g.
  `!fix: dream because the cool => dream because of the cool | "because of" idiom`.
  Declared fixes are stored with the batch.
- **Hash must match.** Each block carries the SHA-256 of the stored text; if it
  changed since queueing, the apply is refused. Never edit blocks by hand
  without re-queueing.
- **No `!note` + original text** is how you record an already-correct field
  (it is filed as `unchanged`, not re-queued).
- **Output must be readable:** starts with a capital, ends in `.!?…`, no
  double spaces, no space before `,.!?:`.
- Avoid literal `?` placeholders in text (they trip the spacing check). If a
  digit was deleted, either omit it cleanly ("hit him exactly times") or spell
  the gap out in a `!note:`. **Do not invent a number.**

## Editorial conventions (match what is already merged)

- Straight double quotes for speech, with the comma/period inside:
  `she responded, "Be- because I like you."`
- Capitalize sentence starts, `I`, known proper nouns and titles: *Nice Meal With
  Sister*, *The Lego Movie*, *Anohana*, *Doctor Who*, character names
  (Jamie, Abby, Ellen, Mastermind, DJ, Sel, Shiom), day/month names.
- **Never rewrite wording.** Keep odd stored syntax ("he let us me pass this
  time", "resulting in his win of the third win", "I he died") — punctuate it,
  do not correct it.
- Glued seams: split only when it is unambiguous (`bepolland` → `be` + `poll`
  was avoided; the name was left as stored). Prefer a `!note` over a guess.
- Pseudo-code, song titles, Spanish/Japanese glosses and quotes are kept as
  stored; only spacing and surrounding punctuation change.
- Sensitive/vulgar entries (e.g. `dream_id_205642`) are punctuated factually —
  no censoring, no commentary added.

## Known traps

- The batch queue may show very short author comments that are already correct.
  Record them as `unchanged` with a `!note` rather than padding them.
- Some `additional_author_text` are cut off upstream (e.g. `dream_id_205388`,
  `dream_id_197626`); keep the truncation, never "complete" the sentence.
- `docs/` is generated: always rebuild and commit it, or
  `test_committed_site_is_current` fails.
- `tests/test_punctuate_entries.py` gates the highlight tiers; it asserts
  `pending(..., "highlights") == []`. Keep that true.

## Useful facts

- Dataset: `data/9spaceking-dreams-indexed.json` (2.3 MB, 1,031 entries).
- Reviewed fields live in `manual_punctuation_review.batches[]` — each has
  `fields` (applied), `unchanged` (no-op) and `unresolved` (held with a reason).
- `--verify` is the quick regression check before every commit.
- Bigger entries (2–5K chars) take noticeably longer; prefer two smaller batches
  over one heroic one, and commit each batch separately so history stays reviewable.
- Remaining backlog by size: ~446 fields are under 1,000 chars (the cheap wins),
  ~40 are over 2,000 chars.
