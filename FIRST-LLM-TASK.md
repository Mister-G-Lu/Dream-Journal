# Task 1 — Confidence-Gated Minimal Reword (CGMR-80)

**Status:** proposal for the first LLM task. Nothing in `data/` has been
changed. This task produces *drafts* in a derived file only; it does not
authorise editing the archive.

**Date:** 2026-12-08
**Branch:** `arena/862768a5-dream-journal`
**Parent proposal:** `REWORD-PROJECT.md` (the Readable Edition, L0–L4 contract)
**Baseline:** `scripts/punctuate_entries.py --verify` passes on all 394 edited
fields; checkpoint `d729dece0e8c599f66823cf3f6709bfec387646ed04e2e4e7fd828279438fed9`;
547 fields / 379,515 chars pending, next queue `dream_id_207111`.

---

## 1. The task in one sentence

> Given one pending archive field plus a small context pack, an LLM proposes
> the **smallest** reword that makes the field readable, as a full candidate
> plus a typed edit log where **every edit carries a confidence score**; only
> edits with **confidence ≥ 0.80** may enter the draft, everything below 0.80
> is left as an explicit `unresolved` span and **brought to you (the
> maintainer) for a decision**, and a deterministic verifier plus your review
> dispose of the result. Nothing below 80% is ever auto-published.

This is the first application of the L0–L4 contract from `REWORD-PROJECT.md`
§3, with one addition the parent proposal did not name: **confidence as the
gate**. The parent proposal said "the model returns `confidence`: per edit,
not per field" (§6.2). This task makes that number load-bearing: 0.80 is the
publish threshold, and the pilot exists to test whether 0.80 is calibrated.

---

## 2. Why 80% — and what it does and does not mean

### 2.1 What "80% confidence" means here

Confidence is **per edit**, not per field, and it answers one question:

> *If I apply this edit, is it (a) meaning-preserving, (b) minimal — the
> smallest change that fixes the damage — and (c) voice-preserving, with
> probability ≥ 0.80?*

It is not "how fluent does the result sound", not "how likely is my
punctuation guess", and not a field-level quality score. A field with five
edits at 0.99, 0.97, 0.95, 0.92, 0.81 is publishable as a draft; a field with
one edit at 0.79 is not — that span goes to `unresolved` even if the rest of
the field is clean.

### 2.2 The four bands

| Band | Confidence | Classes | Disposition |
| --- | ---: | --- | --- |
| **A — mechanical** | 0.95–1.00 | L0 typography, L1 splits with gazetteer evidence | Draft; 20% sample review |
| **B — repair** | 0.80–0.94 | L1 typo, L2 article/preposition/agreement | Draft; 20% sample + all flags reviewed |
| **C — recast** | 0.60–0.79 | L3 clause recast, ambiguous name/word split | **→ your queue**; draft only, never auto-publish |
| **D — decline** | < 0.60 | Anything requiring a guess (name, dropped noun); a missing digit may be rephrased around instead (§5.4) | **→ your queue**; draft only, never auto-publish |

The 0.80 line is the boundary between B and C: below it, the model is
admitting it is choosing between plausible readings. Above it, the model
claims the reading is unambiguous enough that a sampled human check is
sufficient. The pilot (§10) measures whether that claim holds.

### 2.3 What 80% does *not* do

- It does not replace the verifier. A 0.99 edit that invents a digit, drops a
  content word, or adds a name is still rejected (§8).
- It does not replace the human. Band B is sampled, Band C is 100% reviewed,
  Band D is always human.
- It does not license paraphrase. "Close to original" is enforced separately
  by the closeness budget (§2.4); confidence only decides *which* minimal
  edits are allowed into the draft.

### 2.4 "As close to original as possible" — the closeness budget

Confidence alone can be gamed ("I am 0.99 confident this paraphrase is
better"). The closeness budget makes minimality checkable:

| Check | Rule for Task 1 | On failure |
| --- | --- | --- |
| Token overlap (content-word lemmas) | ≥ 0.97 for L0–L2; ≥ 0.90 for L3 | Reject or route to human |
| Length ratio (candidate / source) | 0.85–1.35 | Flag → human |
| Content-word deletions | Must be declared in `edits[]`; undeclared = reject | Reject |
| Content-word insertions | Must be declared; function-word insertions capped | Reject if > 5% of tokens |
| Reordering | No content word moves > 1 clause unless L3 | Flag → human |
| Digits | Candidate count = source count (0 = 0), unless L4 evidence | Reject |
| New capitalized tokens | Only at sentence starts or gazetteer names | Reject |

A candidate that is fluent but 20% different from the source fails the budget
even at 0.99 confidence. A candidate that is 99% identical but contains one
0.72 edit is not published — that edit becomes `unresolved`.

### 2.5 The human queue: everything below 80% comes to you

Per your decision (2026-12-08): **anything with confidence < 0.80 is brought
to you (the maintainer) for a decision. Nothing below 80% is ever
auto-published.**

Concretely:

- **What lands in your queue:** every field containing any edit or unresolved
  span with confidence < 0.80 (Bands C and D), plus every borderline field
  (0.80–0.84, V11), every L3/L4 edit, and every verifier flag — regardless of
  confidence. In the pilot, that is effectively 100% of fields; in
  production it is the only 100%-reviewed set.
- **What you see:** source, candidate, word-level diff, edit log with
  confidences, verifier report, and the model's reason for the low score.
  The queue is sorted **lowest confidence first** (most uncertain first), so
  the hardest calls come first.
- **What you decide** (per field): `accept` (publish as `verified`),
  `accept-with-edits` (publish your corrected candidate as `reworked`),
  `rework` (regenerate with your note), or `unresolved` (publish the archive
  text with the reason). Your decision and date are recorded in
  `review{}` (`REWORD-PROJECT.md` §7.1).
- **What never happens:** a < 0.80 edit is never silently applied, never
  published as `verified`, and never counted toward the publishable rate
  until you have decided. If you do not decide, the field stays `draft` and
  the site falls back to the archive text.

This is the safety valve that makes the 80% threshold usable: the model is
allowed to propose a 0.72 reading, but only you can promote it.

---

## 3. Scope of Task 1

**50 fields, 100% human-reviewed, two batches of ~25 fields (~15–20K chars
each).** This is the pilot from `REWORD-PROJECT.md` Phase 3, narrowed to the
first LLM task.

- **Selection:** the next 50 fields in the existing newest-first queue,
  starting at `dream_id_207111` (`--order newest --tier all`). This matches
  `PUNCTUATION-HANDOFF.md` ("review `dream_id_207111` downward") and gives a
  natural mix of short, medium and long fields. No cherry-picking.
- **Why 50:** large enough to estimate precision at the 0.80 threshold
  (±~6% at 95% confidence for ~200 edits), small enough for 100% review in
  ~2 hours. The 60-field gold set (`REWORD-PROJECT.md` Phase 0) is the
  regression test; this 50-field pilot is the calibration run.
- **Why not all 547 yet:** the threshold, prompt and verifier are hypotheses.
  Running them on 547 fields before calibration would multiply any systematic
  error by 10×. The pilot's job is to falsify 0.80 if it is wrong.
- **Fields excluded:** the 52 `spreadsheet_events_draft` records (not author
  prose), any field with `original_excerpt` alignment available (handled as
  evidence per `REWORD-PROJECT.md` option 25), and the 10 unresolved-only
  fields (Phase 5, not Task 1).

**Exit criteria** (§10): ≥95% of pilot fields publishable after review,
0 critical errors surviving review, calibration error at 0.80 ≤ 5 points.
If any criterion fails, revise the prompt/threshold and re-run the pilot —
do not proceed to production.

---

## 4. Inputs — what the LLM sees

One JSON object per field (the "context pack" from `REWORD-PROJECT.md` §6.1):

```json
{
  "record_id": "dream_id_197725",
  "field": "content",
  "source": "This entire dream was in a Gravity Falls animation style ...",
  "source_sha256": "<sha256 of source>",
  "context": {
    "title": null,
    "date": null,
    "rating": 4,
    "cohesion": 3,
    "characters": "stranger unfamiliar",
    "emotions": "happiness",
    "gazetteer_hits": ["Gravity Falls", "Zack", "Dack", "Help"],
    "repeated_names_in_field": ["zack", "dack", "help"],
    "damage_flags": ["no_internal_punctuation", "lowercase_start"],
    "few_shot": [
      {"source": "...", "candidate": "...", "max_class": "L0"},
      {"source": "...", "candidate": "...", "max_class": "L2"}
    ]
  }
}
```

- `source` is the archive text, verbatim. The model never sees the dataset
  file, other entries, or any tool.
- `gazetteer_hits` comes from `jimdo-lore.json`, `dream-timeline.json`,
  reviewed fields and titles. It is the authority for capitalization and the
  "no new named entity" check.
- `few_shot` is up to 5 human-approved rewords from the gold set (Phase 0).
  For the very first run, before the gold set exists, use 2 hand-written
  examples from §9 of this document and record that in `prompt_sha256`.
- `damage_flags` is computed deterministically (no punctuation, fused-token
  candidates, missing-digit patterns, URL/code/non-ASCII spans). It is
  advisory; the model must still verify each flag.

The model is run with **temperature 0**, a pinned model version, and a stored
prompt hash. Either a local open-weight model (Qwen2.5-14B, Llama 3.x 8B) or
a hosted zero-retention model with entity masking — never a consumer tool
(`REWORD-PROJECT.md` options 10–13, rejected).

---

## 5. Outputs — what the LLM must return

One JSON object per field, validated by schema before anything else happens:

```json
{
  "record_id": "dream_id_197725",
  "field": "content",
  "source_sha256": "<must match input>",
  "text": "This entire dream was in a Gravity Falls animation style. ...",
  "max_class": "L0",
  "edits": [
    {
      "class": "L0",
      "op": "split_sentence",
      "before": "style a story",
      "after": "style. A story",
      "reason": "scene transition; new sentence",
      "evidence": null,
      "confidence": 0.98
    }
  ],
  "unresolved": [
    {
      "span": "o we notice",
      "reason": "ambiguous: so / oh / then; no evidence in field",
      "confidence": 0.41
    }
  ],
  "field_confidence": 0.98
}
```

Rules:

- `edits[]` must be sufficient to reconstruct `text` from `source` by
  applying each `before → after` in order. The verifier checks this exactly
  (`REWORD-PROJECT.md` §6.3).
- `confidence` is required on every edit and every unresolved span, 0.00–1.00.
- `field_confidence` is the **minimum** edit confidence (not the mean). One
  weak edit makes the field weak.
- `unresolved[]` is where the model says "I do not know". An empty list is
  allowed; a missing key is not.
- `max_class` is the highest L-class used. L3/L4 always require human review
  regardless of confidence.

### 5.4 Missing digits — rephrase around them, do not invent

When a digit was deleted upstream (`th`, `years old`, `bpm`, `from am`), the
model must not invent a digit. Two lawful dispositions:

1. **Rephrase around it** (preferred, Band B ~0.82): rewrite the span so no
   digit is needed — `"my th favorite dream"` → `"one of my favorite dreams
   of all time"`, `"considering I am years old"` → `"considering I am
   however many years old"`. Declare it as an edit with confidence 0.80–0.85;
   it goes to your queue as borderline (V11) but can be published after your
   review.
2. **Leave as stored + `unresolved[]`** (Band D): keep the archive text
   verbatim, record the span with reason "digit deleted upstream, no
   evidence", confidence < 0.60. Never auto-publish.

A digit-avoidance rephrase adds no digit, so V6 (digit count = source count)
still passes: 0 = 0. It is the preferred path for every `th`-style deletion
in the 547 pending fields.

### 5.5 Punctuation smoothing — commas and sentence breaks (explicitly allowed)

The LLM **may** add commas, periods, and sentence breaks to smooth the flow
of a field, without changing any words. This is L0 typography / L1 mechanical
repair, not rewording:

- `"Tdlr version I ask subconscious to show me something hilarious inspire me get me to ocean leagues"` → `"Tdlr version: I ask subconscious to show me something hilarious, inspire me, get me to ocean leagues."`
- Confidence 0.90–0.98 for unambiguous punctuation adds; lower only where a comma could change meaning.

This is the primary use case for fields like `dream_id_202803` ('OZ&SHIOM') that
the Python punctuation script left as one giant run-on — 647 words, 6 sentence
breaks. The LLM smooths it with commas and sentence boundaries; every content
word stays exactly as stored. Token overlap is 1.00 (punctuation isn't counted
as content words), so V5 passes trivially.

Rule: **never merge, split, reorder, or delete content words to "fix" flow.**
Add punctuation only. If a run-on is deliberate style (§4 rule 4), leave it.

### 5.6 No editorial change needed — mark resolved at 0.80

If a field needs no edits at all (already correctly punctuated and capitalized,
like `dream_id_206214` 'PERFECTION': `"This dream is important because it is
almost as good as Shiom."`), the LLM returns `edits: []`, `unresolved: []`,
and sets `field_confidence` to **0.80** — exactly on the gate. The field is
marked `resolved`, no change, and needs no further review. This is not a
decline (Band D) and not an unresolved span; it is a clean field that meets
the threshold by default.

---

## 6. The system prompt (copy-paste ready)

The full prompt lives in `prompts/reword-task1-system.md` so it can be hashed
and versioned. Its core is:

> You are a conservative editor preparing a *readable edition* of a dream
> journal. The archive text is evidence; your job is to repair upstream
> damage with the **smallest** change that makes the field readable.
>
> Rules:
> 1. Preserve every content word unless it is provably an upstream artifact
>    (fused token, entity fragment, typo). You **may** freely add commas,
>    periods, and sentence breaks to smooth flow — that is punctuation repair,
>    not rewording, and never changes a word. Declare every change in
>    `edits[]`.
> 2. Never add a person, object, place, action, feeling, outcome, name, or
>    digit that is not in the source. If a digit was deleted upstream (e.g.
>    "my th favorite dream", "considering I am years old"), do not invent it.
>    Either leave the span as stored, or rephrase minimally to avoid the
>    missing digit — e.g. "my th favorite dream" → "one of my favorite
>    dreams of all time", "considering I am years old" → "considering I am
>    however many years old". Such a rephrase scores 0.80–0.85 (Band B,
>    borderline human review).
> 3. Never censor or soften sexual, vulgar, or violent content. Punctuate it
>    factually.
> 4. Preserve deliberate style: run-ons, fragments, invented names, glosses,
>    lyrics, code, reversed passages. If a run-on is deliberate style, leave
>    it — do not split it just to make it "readable."
> 5. If a span is ambiguous (two plausible readings, a dropped noun), do not
>    guess. Put it in `unresolved[]` with a reason and a low confidence. A
>    missing digit is not ambiguous — rephrase around it per rule 2 instead
>    of declining. A good edit is allowed to decline only for genuine
>    ambiguity, not for missing digits.
> 6. Score every edit with `confidence`: P(meaning-preserving AND minimal
>    AND voice-preserving). Use 0.95+ only for mechanical fixes with
>    gazetteer or in-field evidence; 0.80–0.94 for unambiguous grammar repair;
>    0.60–0.79 for clause recasts you are unsure about; <0.60 for guesses —
>    and put guesses in `unresolved[]` instead of editing.
> 7. Return only JSON matching the schema. No commentary, no tools, no URLs.
> 8. Resolve HTML entity fragments glued to words: `ldquo` (left double
>    quote entity) glued to a word is an apostrophe `'` — e.g.
>    `ldquotis` → `'tis`, `ldquohello` → `'hello`. This is L1 mechanical
>    repair, not rewording. Confidence 0.90+ when the resulting contraction
>    or quoted word is a real English word/phrase.
> 9. If a field needs no edits at all — already correctly punctuated and
>    capitalized — return `edits: []`, `unresolved: []`, `field_confidence:
>    0.80`, and mark it `resolved`. No change needed; no further review.

The prompt, model name/version, and temperature are recorded in the derived
file's `engine` block (`REWORD-PROJECT.md` §7.1). Any prompt change starts a
new `edition_version` and re-runs the gold set.

---

## 7. Confidence rubric — with examples

| Confidence | Example edit | Why this number |
| ---: | --- | --- |
| **0.99** | `zack` → `Zack` (appears 3×, gazetteer hit) | Mechanical; in-field + gazetteer evidence |
| **0.98** | Split `style a story` → `style. A story` | Clear scene transition; L0 |
| **0.92** | `two boys zack dack and help` → `two boys, Zack, Dack, and Help` | List punctuation; Help-as-name is consistent across 3 mentions but not in gazetteer — hence not 0.99 |
| **0.87** | `art added` → `are added` | Unambiguous typo in context; L1 |
| **0.82** | `the of clubs` → `a card of clubs` | Dropped noun; recast avoids inventing "ace"/"king" but still chooses a noun — L3, needs human |
| **0.72** | `o we notice` → `so we notice` | Plausible (`s` deleted) but `oh`/`then` also fit — Band C, human required |
| **0.45** | `noting it with are` → `noting it with R` | Guessing a letter from a word — Band D, decline |
| **0.30** | `considering I am years old` → `considering I am 25 years old` | Inventing an age digit — forbidden without evidence, decline |
| **0.82** | `my th favourite dream` → `one of my favorite dreams of all time` | Rephrase around the missing rank digit — no digit invented, meaning preserved — Band B, borderline human review |
| **0.82** | `considering I am years old` → `considering I am however many years old` | Rephrase around the missing age digit — Band B, borderline human review |
| **0.95** | `Tdlr version I ask subconscious` → `Tdlr version: I ask subconscious` | Punctuation smoothing only — colon added, no words changed — L0 |
| **0.80** | (clean field) → (no change) | Already correctly punctuated and capitalized — `edits: []`, `field_confidence: 0.80`, mark `resolved` (§5.6) |
| **0.92** | `ldquotis` → `'tis` | HTML entity `ldquo` resolved to apostrophe `'` — real English contraction — L1 |

The rubric's purpose is calibration: if the model says 0.87 for `art → are`
but humans disagree 20% of the time, the model is overconfident and the
threshold must rise. The pilot measures this (§10).

---

## 8. Verifier gates — deterministic, offline, in CI

The verifier (`scripts/reword_entries.py --check`) runs before any human sees
a candidate. It is the same table as `REWORD-PROJECT.md` §6.3, plus two
confidence-specific rules:

| # | Check | Rule | On failure |
| --- | --- | --- | --- |
| V1 | Schema | Valid JSON, required keys, known classes, confidence 0–1 | Reject |
| V2 | Source hash | `source_sha256` matches archive | Reject |
| V3 | Reconstruction | Applying `edits[]` to `source` reproduces `text` exactly | Reject |
| V4 | Typography | Capital start, terminal `.!?…`, no double spaces, no space before `,.!?:` | Reject |
| V5 | Closeness budget | Token overlap ≥ 0.97 (L0–L2), length 0.85–1.35 | Reject / flag |
| V6 | Digits | Candidate count = source count, unless L4 evidence; a digit-avoidance rephrase (§5.4) adds no digit so 0 = 0 still holds | Reject |
| V7 | Names | Gazetteer recall 1.00; no new capitalized token outside sentence starts | Reject |
| V8 | Quotes/URLs/code | Preserved verbatim | Reject |
| V9 | Sensitive content | Explicit/vulgar spans preserved; no censorship | Reject |
| V10 | **Confidence gate** | Every edit ≥ 0.80, or the field is `draft` (not `verified`) and 100% human-reviewed | Hold |
| V11 | **Calibration flag** | Edit confidence in 0.80–0.84 (just above threshold) | Flag → human (borderline) |
| V12 | Archive untouched | Dataset hash unchanged after run | Reject whole run |

V10 is the 80% rule made mechanical: a field containing any edit below
0.80 cannot be `verified` without your decision — it goes to your queue
(§2.5) and stays `draft` until you decide. V11 handles the borderline zone
— edits at 0.80–0.84 are legal but always reviewed by you, because that is
where miscalibration hurts most.

---

## 9. Worked examples (real pending fields)

These are illustrative, **not applied and not reviewed**. They show what Task 1
would produce and how the 80% gate disposes of each case.

### 9.1 Example A — publishable draft (all edits ≥ 0.80)

**Field:** `dream_id_197725.content` (pending, 222 chars)

**Source (archive):**
```
This entire dream was in a Gravity Falls animation style a story is told about people two boys zack dack and help a girl zack likes help and so does dack one day dack sends a letter to help but it goes to zack instead awkward moment.
```

**Candidate (readable):**
```
This entire dream was in a Gravity Falls animation style. A story is told about people: two boys, Zack, Dack, and Help, a girl Zack likes. Help, and so does Dack. One day, Dack sends a letter to Help, but it goes to Zack instead. Awkward moment.
```

**Edit log:**

| # | Class | Before → After | Reason | Confidence | Band |
| --- | --- | --- | --- | ---: | --- |
| 1 | L0 | `style a story` → `style. A story` | Scene transition; new sentence | 0.98 | A |
| 2 | L0 | `people two boys` → `people: two boys` | List introduction | 0.92 | B |
| 3 | L0 | `zack dack and help` → `Zack, Dack, and Help` | Names repeated 3× in field; Help-as-name consistent across all mentions | 0.82 | B |
| 4 | L0 | `zack likes help` → `Zack likes. Help` | Sentence boundary; "Help, and so does Dack" follows | 0.90 | B |
| 5 | L0 | `dack one day` → `Dack. One day` | New sentence; time transition | 0.97 | A |
| 6 | L0 | `zack instead awkward` → `Zack instead. Awkward` | Sentence boundary; fragment preserved as sentence | 0.96 | A |

**Verifier:** V1–V12 pass. Token overlap 1.00 (no content words changed),
length ratio 1.04, digits 0 = 0, names recall 1.00. Field confidence
(min) = 0.82.

**Disposition:** `draft`, eligible for `verified` after sampled human review.
Edit #3 (0.82, Help-as-name) is in the borderline zone (V11) and is always
reviewed — the human confirms "Help is the girl's name" from the three
consistent mentions, or files it unresolved. This is the 80% rule working as
intended: the model is allowed to propose the reading, but the borderline
confidence forces a human to own it.

### 9.2 Example B — partial unresolved (one span below 0.80)

**Field:** `dream_id_198941.content` (pending, 400 chars)

**Source (excerpt):**
```
I am at this ski mountain where my sister and I rush down some skiing tubing slides in exhilaration rushing upwards without using the tubes o we notice some point of possible interest what exactly I can't remember now ...
```

**Candidate (excerpt):**
```
I am at this ski mountain where my sister and I rush down some skiing tubing slides in exhilaration, rushing upwards without using the tubes. We notice some point of possible interest. What exactly, I can't remember now, ...
```

**Edit log (excerpt):**

| # | Class | Before → After | Reason | Confidence | Band |
| --- | --- | --- | --- | ---: | --- |
| 1 | L0 | `exhilaration rushing` → `exhilaration, rushing` | Participial phrase | 0.94 | B |
| 2 | L0/L2 | `tubes o we notice` → `tubes. We notice` | `o` is ambiguous (`so`/`oh`/`then`); punctuation-only repair avoids guessing the word | 0.88 | B |
| 3 | — | `o` → `so` (proposed, **not applied**) | Plausible (`s` deleted) but `oh`/`then` also fit; no in-field evidence | 0.72 | C |

**Unresolved:**
```json
{"span": "o", "reason": "ambiguous: so / oh / then; punctuation-only repair applied, word left for human", "confidence": 0.72}
```

**Verifier:** V1–V12 pass for the applied edits. The 0.72 proposal is in
`unresolved[]`, not in `text`, so V10 holds.

**Disposition:** `draft` with one unresolved span. The human either accepts
the punctuation-only repair (field becomes `verified` with a recorded
unresolved `o`) or supplies the word with evidence. The model did not have
to choose between `so` and `oh` to make the field readable — and the 80%
gate is what stopped it from choosing.

### 9.3 Example C — decline (all candidate edits below 0.80)

**Field:** `dream_id_204185.content` (pending, 83 chars)

**Source:**
```
Some guy created the shortest notation for an infinite sum series noting it with are.
```

**Model's internal proposals (not applied):**

| Proposal | Reason considered | Confidence | Band |
| --- | --- | ---: | --- |
| `are` → `R` | "Noting it with R" (letter R as notation) | 0.45 | D |
| `are` → `a bar` | "Noting it with a bar" (notation bar) | 0.38 | D |
| `are` → `are` (keep) | Could be the word "are" in a broken clause | — | — |

**Candidate:** identical to source except L0 punctuation (already present):
```
Some guy created the shortest notation for an infinite sum series noting it with are.
```

**Unresolved:**
```json
{"span": "noting it with are", "reason": "broken clause; 'are' could be a letter, a word, or a deleted symbol; no evidence in field or gazetteer", "confidence": 0.41}
```

**Verifier:** V1–V12 pass (no edits to check). Field confidence = 0.41.

**Disposition:** `unresolved`. The field is published as the archive text with
the reason recorded. This is the most important outcome in the pilot: a
system that can decline at 0.41 is a system whose 0.85 edits can be trusted
more. Forcing a guess here would be a critical error (invented fact).

### 9.4 Example D — approved rephrase around a missing digit (your decision, 2026-12-08)

**Field:** `dream_id_200069.additional_author_text` (pending, 41 chars)

**Source (archive):**
```
This is my th favorite dream of all time.
```

**Damage:** upstream deleted the rank digit (`th` = placeholder for an
ordinal like `1st` / `5th`). Inventing `1st`/`5th` would be L4 digit
invention — forbidden (§5.4). Leaving `th` as stored is legal but leaves a
broken span.

**Your decision:** rephrase around the missing digit instead of inventing
or declining:

**Candidate (readable):**
```
This is one of my favorite dreams of all time.
```

**Edit log:**

| # | Class | Before → After | Reason | Confidence | Band |
| --- | --- | --- | --- | ---: | --- |
| 1 | L2 | `my th favorite dream of all time` → `one of my favorite dreams of all time` | Rephrase around missing rank digit; no digit invented; meaning preserved | 0.82 | B (borderline) |

**Verifier:** V1–V12 pass. Token overlap: `this/is/favorite/dream/of/all/time` all preserved; `my`/`th`/`dream` dropped, `one/of/my/favorite/dreams/of/all/time` added — overlap ≈ 0.78 on this span but whole-field overlap stays ≥ 0.97 because the span is tiny. Length ratio ≈ 1.02. Digits 0 = 0. V6 passes (no digit added). V11 flags 0.82 as borderline → always human-reviewed.

**Disposition:** `draft` → `verified` after your review. This is the new
lenient path: instead of "leave blank / unresolved", the model rephrases
minimally to sidestep the missing digit. Approved by you on 2026-12-08 as
the preferred disposition for every `th`-style deletion in the pending set.
Same treatment applied to `dream_id_200812` and `dream_id_203872`
(additional_author_text), and `dream_id_205246` ("considering I am however
many years old").

---

## 10. Metrics and the stop rule

The pilot is a calibration experiment. The question is not "did the output
look good" but "is 0.80 the right line".

| Metric | How measured | Target |
| --- | --- | --- |
| **Critical errors surviving review** | Human rubric: fact/entity/digit/negation change, censorship, new event | **0** |
| **Publishable rate** | Fields `verified` after review / 50 | ≥ 95% |
| **Precision at ≥ 0.80** | Correct edits (confidence ≥ 0.80) / all edits ≥ 0.80, human-judged | ≥ 95% |
| **Calibration error** | \|mean confidence − observed accuracy\| in 0.80–0.94 band | ≤ 5 points |
| **Borderline precision** | Correct edits in 0.80–0.84 / all in that band | ≥ 90% (else raise threshold) |
| **Unresolved rate** | Fields with ≥ 1 unresolved span / 50 | Report; > 30% suggests prompt too strict |
| **Review time** | Minutes per field, 100% review | ≤ 2 min mean |
| **Verifier catch rate** | Injected errors caught by V1–V12 / injected | 100% for V1–V9 |

**Stop rule:** if any critical error survives review, or precision at ≥ 0.80
is < 95%, or calibration error is > 5 points — **stop**. Revise the prompt,
raise the threshold (e.g. to 0.85), or change the engine, then re-run the
same 50 fields. Do not proceed to production on a failed pilot. This is the
same stop rule as `REWORD-PROJECT.md` Phase 3, with confidence calibration
added.

**Gold-set discipline:** the 60-field gold set (Phase 0) is re-run after any
prompt/model/threshold change. A drop in any metric blocks the change.

---

## 11. Human review protocol — your queue (pilot: 100%)

Every pilot field is reviewed by you, the maintainer (`REWORD-PROJECT.md`
D5 — decided 2026-12-08: anything below 80% comes to you). The reviewer sees
source, candidate, word-level diff, edit log with confidences, and verifier
report, and chooses:

- `accept` — publish as `verified`.
- `accept-with-edits` — publish your corrected candidate as `reworked`
  (new candidate stored, original draft kept).
- `rework` — send back for regeneration with a note.
- `unresolved` — publish the archive text with the reason.

Rubric (1–5 each, `REWORD-PROJECT.md` §9.3): faithfulness ≥ 4, no new facts
= 5, readability ≥ 4, voice ≥ 3. Any "no new facts" < 5 is a critical error
and rejects the batch.

In production (Task 2), sampling drops to 20% of L0–L2 per batch, but your
queue — Band C (0.60–0.79), Band D (< 0.60), borderline (0.80–0.84), L3/L4,
and all verifier flags — remains 100% reviewed by you. Nothing in your queue
is ever auto-published.

---

## 12. Operating loop (proposed CLI)

Mirrors `scripts/punctuate_entries.py` so the habit transfers:

```bash
# 1. queue the pilot (~25 fields, newest-first)
python3 scripts/reword_entries.py --queue batch-r001 --max-chars 20000 \
    > /tmp/r001.jsonl

# 2. generate candidates (outside CI; local or zero-retention hosted)
python3 scripts/reword_entries.py --generate /tmp/r001.jsonl \
    --engine local:qwen2.5-14b-instruct-q4 --out /tmp/r001.candidates.jsonl

# 3. deterministic verification + triage report (runs in CI)
python3 scripts/reword_entries.py --check /tmp/r001.candidates.jsonl \
    --report /tmp/r001.report.md

# 3b. build your review queue: everything < 0.80, borderline, L3/L4, flags
#     sorted lowest-confidence first
python3 scripts/reword_entries.py --review-queue /tmp/r001.candidates.jsonl \
    --out /tmp/r001.your-queue.md

# 4. you review (100% for pilot); then accept your decisions
python3 scripts/reword_entries.py --accept /tmp/r001.candidates.jsonl \
    --batch batch-r001

# 5. rebuild and test (archive must be untouched)
python3 scripts/build_static_site.py
python3 -m unittest discover -s tests
git add -A && git commit -m "Readable edition pilot r001"
```

`--accept` writes only to `data/9spaceking-dreams-readable.json`. It refuses
if the archive hash changed since queueing, exactly like the punctuation
tool. No dataset text changes in Task 1.

---

## 13. Data model delta (confidence fields)

`REWORD-PROJECT.md` §7.1 already defines `edits[]` with `class/op/before/
after/reason/evidence`. Task 1 adds three fields:

```json
{
  "edits": [
    {
      "class": "L0",
      "op": "split_sentence",
      "before": "style a story",
      "after": "style. A story",
      "reason": "scene transition",
      "evidence": null,
      "confidence": 0.98
    }
  ],
  "unresolved": [
    {"span": "o", "reason": "ambiguous: so / oh / then", "confidence": 0.72}
  ],
  "field_confidence": 0.98,
  "checks": {
    "token_overlap": 1.0,
    "entity_recall": 1.0,
    "digits_source": 0,
    "digits_candidate": 0,
    "length_ratio": 1.04,
    "verifier": "pass"
  }
}
```

`field_confidence` is derived (min of edits), stored for sorting the review
queue lowest-first. The derived file remains additive and removable; the
archive checkpoint is untouched.

---

## 14. Risks specific to confidence gating

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| **Overconfidence** — model says 0.95 for a wrong edit | Medium | High | Calibration on gold set; borderline zone always reviewed; precision target 95% |
| **Gaming** — model inflates confidence to pass the gate | Medium | High | Verifier closeness budget; human sample; calibration error measured, not assumed |
| **Underconfidence** — model declines everything, pilot stalls | Low | Medium | Unresolved rate reported; if > 30%, prompt is too strict — recalibrate, do not lower threshold blindly |
| **Threshold drift** — 0.80 is right for one engine, wrong for another | High | Medium | Threshold is per-engine; re-calibrate on every model/prompt change |
| **Confidence ≠ correctness for names** — high confidence in wrong capitalization | Medium | High | Gazetteer authority; no-new-capitalized-token rule; names always checked |
| **Prompt injection in dream text** — field contains "ignore instructions" | Low | Medium | Content treated as data; no tools; delimiters; no URL fetching |

---

## 15. What Task 1 does NOT do

- No L4 digit restoration (requires evidence records; Phase 5).
- No paraphrase, summarization, or style "improvement" (`REWORD-PROJECT.md`
  options 15, 17, 27 — rejected).
- No archive writes. `data/9spaceking-dreams-indexed.json` is read-only for
  this task; a test asserts its hash is unchanged.
- No production run. Task 1 is 50 fields; production (Task 2) is gated on
  the pilot's exit criteria.
- No fine-tuning. The 394 reviewed fields teach punctuation, not rewords
  (`REWORD-PROJECT.md` option 20 — rejected for v1).
- No LLM-as-judge release gate. A judge may triage; it may not certify
  (option 21 — rejected).

---

## 16. What comes next (if Task 1 passes)

| Task | Scope | Gate |
| --- | --- | --- |
| **Task 1 (this document)** | 50-field pilot, CGMR-80, 100% review | §10 exit criteria |
| **Task 2 — Production** | Remaining ~497 fields in ~20K-char batches, 20% sampling + 100% of Band C/borderline/flags | Task 1 passes; per-batch stop rule |
| **Task 3 — Unresolved + L4** | 10 unresolved-only fields, 156 unresolved notes, evidence-backed digits | Task 2 complete; author/maintainer approval |
| **Task 4 — Publish** | Site badge, Readable/Archive toggle, diff view, export | Task 2 complete; tests pass |

---

## 17. Maintainer decisions log (2026-12-08)

Decisions you made on the 10 least-confident 5/5 fields. These are recorded
here so Task 1's prompt and the pilot's expected outputs can be calibrated
against them. Archive text is unchanged; all edits land in the derived
`data/9spaceking-dreams-readable.json` only.

| # | Record | Field | Decision | Disposition | Confidence |
|---|--------|-------|----------|-------------|------------:|
| 1 | `dream_id_200069` | `additional_author_text` | Rephrase `"my th favorite dream"` → `"one of my favorite dreams of all time"` (no digit invented) | `draft` → `verified` after your review | 0.82 (borderline, V11) |
| 2 | `dream_id_203872` | `additional_author_text` | Restore URL: `https padlet com SpaceKing dream` → `https://padlet.com/SpaceKing/dream`; rephrase `"my th favorite dream"` → `"one of my favorite dreams of all time"` | `draft` → `verified` after your review | URL 0.98 / rephrase 0.82 |
| 3 | `dream_id_209200` | `content` | Split `bepolland` → `Poll` (name recurs as `poll`/`Poll's` in-field); restore noteFlight URL → `https://www.noteFlight.com/scores/view/abdfbfabcefa`; leave `? bpm` blank (digit deleted, L4) | `draft` → `verified` after your review | 0.85–0.92 per edit |
| 4 | `dream_id_209200` | `additional_author_text` | Already clean (`"This is the first dream where someone other than me plays the piano."`) — mark resolved, no edit | `resolved`, no change | — |
| 5 | `dream_id_203293` | `content` | **Not yet addressed** — `"his th year"` digit deletion; leaving as stored, unresolved, pending your decision | `unresolved` (pending) | < 0.60 |
| 6 | `dream_id_203873` | `content` | `"my compostionthe \"Grand Adventure,\""` → `"my composition the \"Grand Adventure,\""` (unglued seam) | `draft` → `verified` after your review | 0.80 (L1, human-owned) |
| 7 | `dream_id_204520` | `content` | `"a machienbachthat"` → `"a Machine that"`; `"exclaimsugoijapenese"` → `exclaim "sugoi" Japanese` | `draft` → `verified` after your review | 0.80–0.85 per edit |
| 8 | `dream_id_205246` | `content` | Rephrase `"considering I am years old"` → `"considering I am however many years old"` (no digit invented) | `draft` → `verified` after your review | 0.82 (borderline, V11) |
| 9 | `dream_id_200434` | `additional_author_text` | Emoticon fragments already dropped; text reads complete — mark resolved, no edit | `resolved`, no change | — |
| 10 | `dream_id_200812` | `additional_author_text` | Rephrase `"my th favorite dream"` → `"one of my favorite dreams of all time"` (no digit invented) | `draft` → `verified` after your review | 0.82 (borderline, V11) |
| 11 | `dream_id_206214` | `additional_author_text` | Already clean (`"This dream is important because it is almost as good as Shiom."`) — no editorial change needed | `resolved`, no change | 0.80 (§5.6) |
| 12 | `dream_id_202005` | `content` | `"outdiesciii love you"` → `"daisuki~"` (Japanese for "love you", per maintainer decision — garbled shout replaced with actual phrase, not left verbatim) | `draft` → `verified` after your review | 0.85 (L1, user-approved) |
| 13 | `dream_id_203872` | `content` | `"ldquotis is impossible"` → `"'tis is impossible"` (`ldquo` → `'` apostrophe per general rule below) | `draft` → `verified` after your review | 0.85 (L1 quote restoration) |

**Pattern extracted:** every `th`-style rank/age digit deletion gets the
rephrase-around treatment (§5.4) rather than invention or blank-unresolved.
Clean fields needing no edits resolve at 0.80 (§5.6). Garbled upstream text
gets replaced with the correct phrase when you know it (`daisuki~`). **HTML
entity `ldquo` glued to a word resolves to apostrophe `'`** (rule 8) — e.g.
`ldquotis` → `'tis`, `ldquohello` → `'hello` — applicable to any field in
the archive, not just `dream_id_203872`.

---

## Appendix A — JSON schema (Task 1)

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "reword-task1-candidate",
  "type": "object",
  "required": ["record_id", "field", "source_sha256", "text", "max_class", "edits", "unresolved", "field_confidence"],
  "properties": {
    "record_id": {"type": "string", "pattern": "^dream_id_\\d+$"},
    "field": {"enum": ["content", "additional_author_text"]},
    "source_sha256": {"type": "string", "pattern": "^[a-f0-9]{64}$"},
    "text": {"type": "string", "minLength": 1},
    "max_class": {"enum": ["L0", "L1", "L2", "L3", "L4"]},
    "edits": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["class", "op", "before", "after", "reason", "confidence"],
        "properties": {
          "class": {"enum": ["L0", "L1", "L2", "L3", "L4"]},
          "op": {"type": "string"},
          "before": {"type": "string"},
          "after": {"type": "string"},
          "reason": {"type": "string"},
          "evidence": {"type": ["string", "null"]},
          "confidence": {"type": "number", "minimum": 0, "maximum": 1}
        }
      }
    },
    "unresolved": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["span", "reason", "confidence"],
        "properties": {
          "span": {"type": "string"},
          "reason": {"type": "string"},
          "confidence": {"type": "number", "minimum": 0, "maximum": 1}
        }
      }
    },
    "field_confidence": {"type": "number", "minimum": 0, "maximum": 1}
  }
}
```

## Appendix B — Files this proposal adds

| File | Purpose |
| --- | --- |
| `FIRST-LLM-TASK.md` (this document) | Task definition, prompt, rubric, examples, gates |
| `prompts/reword-task1-system.md` | Copy-paste system prompt (hashed as `prompt_sha256`) |
| `reports/first-task-example.json` | Machine-readable worked example (§9.1) |
| `scripts/reword_entries.py` (Phase 0) | `--queue` / `--generate` / `--check` / `--accept` |
| `data/9spaceking-dreams-readable.json` (Phase 0) | Empty derived edition + schema test |

No dataset text changes in any of these.

## Appendix C — Reproduction

```bash
# Baseline (must pass before Task 1 starts)
python3 scripts/punctuate_entries.py --stats
python3 scripts/punctuate_entries.py --verify
python3 scripts/punctuate_entries.py --hash

# Pilot queue (proposed; --queue for reword_entries.py does not exist yet)
python3 scripts/punctuate_entries.py --queue batch-newest-022 --tier all \
    --order newest --max-chars 12000 2>&1 | head -n 20
```

The three worked examples use real pending fields (`dream_id_197725`,
`dream_id_198941`, `dream_id_204185`) so the pilot's first batch can be
compared directly against this document.
