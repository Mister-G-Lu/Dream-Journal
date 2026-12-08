# Task 1 — Confidence-Gated Minimal Reword (CGMR-80)

**Status:** proposal for the first LLM task. Nothing in `data/` is changed.
Proposals live in a separate candidates JSON; only accepted fields are
written to `data/9spaceking-dreams-readable.json`, kept minimal — one record
per field, only what's needed to reconstruct each edit, so it stays small.
`data/9spaceking-dreams-indexed.json` stays immutable.

**Date:** 2026-12-08
**Branch:** `arena/862768a5-dream-journal`
**Parent:** `REWORD-PROJECT.md` (Readable Edition, L0–L4 contract)

---

## 1. The task in one sentence

Given one pending archive field plus a small context pack, an LLM proposes
the **smallest** reword that makes the field readable — full candidate plus a
typed edit log where **every edit carries a confidence score**. Only edits
with **confidence ≥ 0.80** enter the draft; everything below 0.80 is left as
an explicit `unresolved` span and brought to the maintainer for a decision.
A verifier runs first, and nothing below 80% is ever auto-published.

---

## 2. Confidence — per edit, not per field

Confidence answers: *If I apply this edit, is it (a) meaning-preserving,
(b) minimal — the smallest change that fixes the damage — and (c)
voice-preserving, with probability ≥ 0.80?*

It is not fluency, not a field-level score, and not a license to paraphrase.

| Band | Confidence | Disposition |
| --- | ---: | --- |
| **A — mechanical** | 0.95–1.00 | Draft; 20% sample review |
| **B — repair** | 0.80–0.94 | Draft; 20% sample + all flags reviewed |
| **C — recast** | 0.60–0.79 | → maintainer queue; never auto-publish |
| **D — decline** | < 0.60 | → maintainer queue; do not edit, file `unresolved` |

The 0.80 line is the boundary: below it, the model admits it is choosing
between plausible readings. The maintainer owns the call.

**Closeness budget** (verifier-checked): token overlap ≥ 0.97 for L0–L2,
length ratio 0.85–1.35, every deletion/insertion declared, no new digits or
names without evidence. A fluent paraphrase 20% different fails the budget
at 0.99 confidence.

---

## 3. Scope — 50-field pilot

- **Selection:** next 50 fields in the newest-first queue, starting at
  `dream_id_207111` (~15–20K chars, two batches of ~25).
- **Excluded:** 52 `spreadsheet_events_draft` records (not author prose).
- **Review:** 100% human review in the pilot. In production, sampling drops
  to 20% of L0–L2 but Band C/D, borderline (0.80–0.84), L3/L4, and all
  verifier flags stay 100% reviewed.
- **Exit criteria:** ≥ 95% of pilot fields publishable after review; 0
  critical errors surviving review; calibration error ≤ 5 points. Failures
  trigger a prompt/threshold/engine revision and re-run — no production.

---

## 4. Inputs (context pack)

One JSON object per field — `source` is verbatim archive text (the model
never sees other entries or any tool); `gazetteer_hits` is the authority
for capitalization and "no new named entity"; `damage_flags` is advisory
only. Temperature 0, pinned model version, stored `prompt_sha256`. Local
or zero-retention hosted model — never a consumer assistant tool.

---

## 5. Outputs — proposals live in a separate candidates JSON

The LLM's candidate for each field goes to a **separate candidates JSON**
(e.g. `/tmp/r001.candidates.jsonl`), never directly into the readable file.
Only fields you `accept` are written to `data/9spaceking-dreams-readable.json`.

One JSON object per field: `record_id`, `field`, `source_sha256` (must match
input), `text` (candidate), `max_class` (highest L-class; L3/L4 need human
review), `edits[]` (class/op/before/after/reason/confidence),
`unresolved[]` (span/reason/confidence; may be empty but key required),
`field_confidence` = minimum edit confidence.

Rules: `edits[]` must reconstruct `text` from `source` exactly (verifier
checks); `confidence` required on every edit and unresolved span, 0.00–1.00.

---

## 6. Editor rules (system prompt)

> You are a conservative editor preparing a *readable edition* of a dream
> journal. The archive text is evidence. Repair upstream damage with the
> smallest change that makes the field readable.
>
> 1. Preserve every content word unless it is provably an upstream artifact.
>    You **may** add commas, periods, and sentence breaks to smooth flow
>    (punctuation repair, not rewording — never changes a word).
> 2. Never add a person, object, place, action, feeling, outcome, name, or
>    digit not in the source. A deleted digit (`th`, `years old`) may be
>    rephrased around but never invented.
> 3. Never censor or soften sexual, vulgar, or violent content. Punctuate
>    factually.
> 4. Preserve deliberate style: run-ons, fragments, invented names, glosses,
>    lyrics, code, reversed passages. If a run-on is deliberate style, leave
>    it.
> 5. If a span is ambiguous, do not guess — put it in `unresolved[]` with a
>    reason and low confidence.
> 6. Resolve HTML entity fragments glued to words: `ldquo` → apostrophe `'`.
> 7. Score every edit with `confidence`.
> 8. If a field needs no edits, return `edits: []`, `unresolved: []`,
>    `field_confidence: 0.80`, mark `resolved`.

---

## 7. Verifier gates (deterministic, offline)

V1 schema · V2 source hash · V3 reconstruction · V4 typography · V5 closeness
budget · V6 digits · V7 names · V8 quotes/URLs/code · V9 sensitive content ·
V10 confidence gate (< 0.80 → `draft`, not `verified`) · V11 borderline flag
(0.80–0.84 → human) · V12 archive untouched.

---

## 8. Human review protocol — your queue

Every pilot field is reviewed by the maintainer. You see source, candidate,
word-level diff, edit log with confidences, and verifier report. You choose:

- `accept` — publish as `verified`.
- `accept-with-edits` — publish your corrected candidate as `reworked`.
- `rework` — regenerate with your note.
- `unresolved` — publish archive text with the reason.

Rubric (1–5): faithfulness ≥ 4, no new facts = 5, readability ≥ 4, voice ≥ 3.
"No new facts" < 5 is a critical error and rejects the batch.

Nothing in your queue is ever auto-published. Undecided fields stay `draft`;
the site falls back to the archive text.

---

## 9. Operating loop (proposed)

```bash
python3 scripts/reword_entries.py --queue batch-r001 --max-chars 20000 > /tmp/r001.jsonl
python3 scripts/reword_entries.py --generate /tmp/r001.jsonl --engine local:qwen2.5-14b-instruct-q4 --out /tmp/r001.candidates.jsonl
python3 scripts/reword_entries.py --check /tmp/r001.candidates.jsonl --report /tmp/r001.report.md
python3 scripts/reword_entries.py --review-queue /tmp/r001.candidates.jsonl --out /tmp/r001.your-queue.md
python3 scripts/reword_entries.py --accept /tmp/r001.candidates.jsonl --batch batch-r001
python3 scripts/build_static_site.py && python3 -m unittest discover -s tests
```

`--accept` writes only accepted fields to `data/9spaceking-dreams-readable.json`
and refuses if the archive hash changed since queueing. No dataset text changes.

---

## 10. What comes next

Task 1 passes → Task 2 (production) → Task 3 (unresolved + L4) → Task 4
(publish: site badge, Readable/Archive toggle, diff view, export).
