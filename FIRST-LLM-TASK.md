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
(b) minimal — smallest change that fixes the damage — and (c)
voice-preserving, with probability ≥ 0.80?* Not fluency, not a field score,
not a license to paraphrase.

| Band | Confidence | Disposition |
| --- | ---: | --- |
| **A — mechanical** | 0.95–1.00 | Draft; 20% sample review |
| **B — repair** | 0.80–0.94 | Draft; 20% sample + all flags |
| **C — recast** | 0.60–0.79 | → maintainer queue; never auto-publish |
| **D — decline** | < 0.60 | → maintainer queue; file `unresolved` |

0.80 is the boundary: below it, the model admits it's choosing between
plausible readings. The maintainer owns the call.

**Closeness budget** (verifier-checked): token overlap ≥ 0.97 for L0–L2,
length ratio 0.85–1.35, every change declared, no new digits or names.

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

One JSON per field — `source` is verbatim archive text (model never sees
other entries or any tool); `gazetteer_hits` is the authority for
capitalization and "no new named entity"; `damage_flags` is advisory.
Temperature 0, pinned model, `prompt_sha256` stored. Any model — local or
zero-retention hosted — never a consumer assistant tool.

---

## 5. Outputs — Proposal JSON (compact, model-agnostic)

The LLM is a black box: feed in the source text, get a Proposal back. Works
with any model (local or hosted, temperature 0). One Proposal JSON per field,
written to a separate proposals file — never directly into the readable file:

```json
{
  "record_id": "dream_id_197725",
  "field": "content",
  "source_sha256": "<must match input>",
  "text": "<candidate readable text>",
  "max_class": "L0",
  "edits": [{"op": "split_sentence", "before": "...", "after": "...", "confidence": 0.98}],
  "unresolved": [{"span": "...", "confidence": 0.41}],
  "decision": "pending"
}
```

`decision`: `pending` → you set `accept` / `accept-with-edits` / `rework` /
`unresolved`. Rules: `edits[]` must reconstruct `text` from `source` exactly;
`confidence` required on every edit/unresolved span, 0.00–1.00;
`field_confidence` = minimum edit confidence.

---

## 6. Editor rules (system prompt)

> You are a conservative editor preparing a *readable edition* of a dream
> journal. The archive text is evidence. Repair upstream damage with the
> smallest change that makes the field readable.
>
> 1. Preserve every content word unless provably an upstream artifact. You
>    **may** add commas, periods, sentence breaks (punctuation repair — never
>    changes a word).
> 2. Never add a person, object, place, action, feeling, outcome, name, or
>    digit not in the source. A deleted digit (`th`, `years old`) may be
>    rephrased around but never invented.
> 3. Never censor or soften sexual, vulgar, violent content. Punctuate
>    factually.
> 4. Preserve deliberate style: run-ons, fragments, invented names, glosses,
>    lyrics, code, reversed passages. Deliberate run-ons stay.
> 5. Ambiguous span? Don't guess — `unresolved[]` with reason + low
>    confidence.
> 6. HTML entity fragments glued to words: `ldquo` → apostrophe `'`.
> 7. Score every edit with `confidence`.
> 8. No edits needed? Return `edits: []`, `unresolved: []`,
>    `field_confidence: 0.80`, mark `resolved`.

---

## 7. L2–L4 examples (real pending fields)

You said L0/L1 are done. Here is what L2–L4 look like on actual pending archive fields:

### L2 — Grammar repair (model + verifier + sample; flagged cases human)

Articles, prepositions, agreement, tense consistency, pronoun case, dropped function words. No content words added or dropped.

**Field:** `dream_id_200239.content` (pending)

```
Source:  ...where a mysterious woman she is never seen only her voice is heard gives them two things to guess...
Edit:    ...where a mysterious woman who is never seen — only her voice is heard — gives them two things to guess...
Class:   L2 | Confidence: 0.87 | Reason: dropped relative pronoun "who"; em-dash for voice interruption (typography)
```

```
Source:  ...the mysterious woman was in fact hermione except she was over years old confirming...
Edit:    ...the mysterious woman was in fact hermione except she was over [digit] years old confirming...
Class:   L4 | Confidence: <0.60 | Reason: age digit deleted upstream; rephrase around per §6 rule 2 or leave unresolved
```

### L3 — Clause recast (100% human)

Rewrite a broken clause or sentence preserving every proposition and uncertainty. Never auto-publish.

**Field:** `dream_id_201891.content` (pending)

```
Source:  ...he says it is merely dquot jfirst named last name ji was quite impressed...
Edit:    ...he says it is merely 'J first named last name I' — I was quite impressed...
Class:   L3 | Confidence: 0.72 | Reason: clause recast around garbled name "jfirst named last name ji"; human must decide what the name actually was
```

**Field:** `dream_id_204135.content` (pending)

```
Source:  ...with the sole exception of the th chance...
Edit:    ...with the sole exception of one particular chance...
Class:   L3 | Confidence: 0.82 | Reason: rephrase around missing ordinal digit per §6 rule 2; no digit invented; borderline human review (V11)
```

### L4 — Factual restoration (100% human + evidence citation)

Restore a digit, name, title, or date **only from cited evidence**. If no evidence exists, do not invent — rephrase around per §6 rule 2 or leave `unresolved`.

**Field:** `dream_id_203260.content` (pending)

```
Source:  ...my history class in real life th grade...
Edit:    NONE — digit deleted upstream, no evidence record available
Class:   L4 | Confidence: <0.60 | Disposition: unresolved, reason "grade digit deleted upstream; no tracker evidence"
```

**Field:** `dream_id_200239.content` (pending)

```
Source:  ...she was over years old confirming...
Edit:    NONE — age digit deleted upstream, no evidence record available  
Class:   L4 | Confidence: <0.60 | Disposition: unresolved, reason "age digit deleted upstream; no tracker evidence"
```

### What changes vs L0/L1

| Level | What it fixes | Who | Auto-publish? |
|-------|--------------|-----|---------------|
| L0 | Typography (punctuation, caps, spacing) | Model + verifier | Yes (≥0.95) |
| L1 | Mechanical (fused words, typos, entity fragments) | Model + verifier | Yes (≥0.95) |
| L2 | Grammar (articles, agreement, tense, function words) | Model + verifier + sample | Yes (≥0.80) |
| L3 | Clause recast (broken sentence rewrite) | 100% human | Never |
| L4 | Factual restoration (digit/name/title/date from evidence) | 100% human + citation | Never |

L2 stays within the closeness budget (token overlap ≥0.97). L3 drops to ≥0.90 overlap because a clause is being recast. L4 never touches text without an evidence record.

## 8. Verifier gates (deterministic, offline)

V1 schema · V2 source hash · V3 reconstruction · V4 typography · V5 closeness
budget · V6 digits · V7 names · V8 quotes/URLs/code · V9 sensitive content ·
V10 confidence gate (< 0.80 → `draft`, not `verified`) · V11 borderline flag
(0.80–0.84 → human) · V12 archive untouched.

---

## 9. Human review protocol — your queue

You review each field: source, candidate, diff, edit log with confidences,
verifier report. You choose:

- `accept` — publish as `verified`.
- `accept-with-edits` — publish your corrected version as `reworked`.
- `rework` — regenerate with your note.
- `unresolved` — publish archive text with the reason.

Rubric (1–5): faithfulness ≥ 4, no new facts = 5, readability ≥ 4, voice ≥ 3.
"No new facts" < 5 rejects the batch.

Nothing is auto-published. Undecided fields stay pending; archive text
falls back.

---

## 10. Operating loop (black box, in-place)

1. Pull the next pending field from the archive, starting at `dream_id_207111`.
2. Send it to any LLM with `prompts/reword-task1-system.md` as the system
   prompt (temperature 0). The model choice is yours — swap engines freely.
3. Get back a Proposal JSON. You review: `accept`, `accept-with-edits`,
   `rework`, `unresolved`. Record your decision in the `decision` field.
4. Accepted fields are written **in-place** into
   `data/9spaceking-dreams-readable.json` — one record per field, minimal
   data only. Undecided fields stay pending; the archive is untouched.
5. Rebuild and test: `python3 scripts/build_static_site.py && python3 -m
   unittest discover -s tests`

No dataset text changes. `data/9spaceking-dreams-indexed.json` stays immutable.

---

## 11. What comes next

Task 1 passes → Task 2 (production) → Task 3 (unresolved + L4) → Task 4
(publish: site badge, Readable/Archive toggle, diff view, export).
