# The Readable Edition

## A reword-allowed remediation project for the dream entries

**Status:** proposal only. Nothing in `data/` has been changed. This document
describes a second, derived edition of the prose; it does not authorise editing
the archival transcription in place.

**Date:** 2026-12-08
**Branch:** `arena/862768a5-dream-journal`
**Baseline:** `scripts/punctuate_entries.py --verify` passes on all 394 edited
fields; the current manual checkpoint is
`d729dece0e8c599f66823cf3f6709bfec387646ed04e2e4e7fd828279438fed9`.

---

## 1. Executive summary

The remaining 547 fields are not mainly a punctuation problem. They are a
**deleted-text problem**: all punctuation, all capitalization and **every digit**
were removed upstream, and words were occasionally fused across stripped HTML.
Punctuation-only review can make them readable, but it cannot repair grammar
that was destroyed, and it deliberately cannot recover a sentence like
“the sole exception of the `th` chance”.

Recommendation:

1. **Keep the archive immutable.** `content` and `additional_author_text`
   remain the normalized transcription. The reworded text lives in a separate
   derived file, `data/9spaceking-dreams-readable.json`, linked by source
   SHA-256. Nothing about the existing punctuation checkpoint or `--verify`
   changes.
2. **Adopt a five-level edit contract (L0–L4)** that says exactly how far a
   reword may go: typography → mechanical repair → grammar repair → clause
   recast → evidence-backed fact restoration. L3 and L4 require a human.
3. **Use a constrained LLM editor, not a free-form rewriter.** The model
   returns a full candidate plus a machine-checkable edit log. A deterministic
   verifier validates every added, removed or reordered span. The model never
   gets to write directly to the dataset.
4. **Run a 60-field gold set and a 50-field pilot before production.** If the
   pilot cannot reach zero critical meaning changes and ≥95% publishable
   fields, stop and keep the manual punctuation-only pass.
5. **Spend the human time where it matters.** Models draft; humans review 100%
   of L3/L4, every verifier-flagged field, and a stratified sample of L0–L2.
   This is roughly **30–45 person-hours of review**, versus an estimated
   **90–180 hours** for a fully manual reword of the same 72,370 words. The
   project adds about 10–12 person-days of one-time tooling; the saving is in
   editorial attention and consistency, not in total calendar time.

The rest of this document records the measurements, evaluates 28 options and
explains why 21 of them were rejected as the project’s approach, then gives a
phased plan.

---

## 2. What we actually measured

All numbers below are reproducible from the commands in Appendix A.

### 2.1 The corpus

| Measure | Value |
| --- | ---: |
| Entries in the dataset | 1,031 |
| Entries with any text | 884 |
| Records in `machulsky61_full_text_normalized` | 794 |
| Prose fields in that scope (`content`, `additional_author_text`) | 978 |
| Characters in those fields | 753,436 |
| Fields already through the manual review | 432 (431 prose + 1 title) |
| — edited | 394 (one is a title) |
| — filed unchanged | 18 |
| — filed unresolved (some also edited) | 156 filings, 10 fields unresolved-only |
| Fields still queueable | **547** |
| Characters still queueable | **379,515** |
| Words still queueable | **72,370** |
| Records still queueable | 460 |

The arithmetic closes: 431 reviewed prose fields + 547 pending = 978 prose
fields. The 432nd reviewed field is a title.

### 2.2 How bad the pending text is

| Measure | Pending 547 | Reviewed 432 |
| --- | ---: | ---: |
| Fields with no internal sentence punctuation | **546 / 547** | 31 / 432 (mostly one-line comments) |
| Median words per terminal mark | **98.0** | **21.2** |
| Fields containing any digit | **0** | 0 |
| Fields with a usable title in the record | 4 | most |
| Fields with an `original_excerpt` to align against | **1** | some |
| Fields with an `archive_profile_url` | 0 | some |
| Fields ≥ 2,000 characters | 21 | — |
| Fields < 1,000 characters | 424 | — |

The reviewed sample is the target: a median of ~21 words per sentence. The
pending text is a median of **98 words per terminal mark** — one paragraph-sized
sentence.

### 2.3 Representative damage

- `dream_id_204135` opens with 300 words and **no punctuation at all**, then
  says “with the sole exception of the `th` chance”. The ordinal was deleted;
  the reviewer must not invent it.
- `dream_id_209200` says a name “is revealed to bepolland”, then later refers to
  “poll still has his fingers” and “Poll’s mocking suggestion”. The fused token
  is recoverable from the entry itself — but only if rewording is allowed.
- `dream_id_200362` contains “the of clubs or spades” and “The italicized parts
  art added by myself”. One is a dropped word, one is a typo; neither is a
  punctuation error.
- `dream_id_204185` is one sentence: “Some guy created the shortest notation for
  an infinite sum series noting it with are.” It needs a wording decision, not a
  comma.
- The 156 unresolved filings include phrases such as “the time was changed from
  to or something similar” and “this scene pretty much except across a vast
  landscape”. These are exactly the cases where punctuation-only review has
  hit its limit.

### 2.4 Why the obvious libraries do not solve this

A 120-field sample of the pending backlog was run through two widely used
sentence segmenters in a throwaway virtualenv:

```text
pysbd:   mean 1.23 sentences; 118 / 120 fields returned ONE sentence
syntok:  mean 1.00 sentences; 120 / 120 fields returned ONE sentence
reviewed sample (punctuated): pysbd mean 6.7 sentences
```

They are boundary *detectors*, not boundary *restorers*. With no punctuation
to detect, they correctly return the whole field as one sentence. Adding a
“split long sentences” heuristic on top just moves the guesswork; it does not
recover the author’s sentence.

Word segmentation has the same shape of failure:

```text
wordninja("therepetitivenessof") -> ["the", "repetitive", "ness", "of"]
wordninja("bepolland")           -> ["be", "poll", "and"]
wordninja("beyougettheidea")     -> ["be", "you", "get", "the", "idea"]
```

The first split is wrong (“repetitiveness” is one word); the second fabricates
“and” out of a name; the third loses the likely phrase “you get the idea”.
Dictionary-driven splitting cannot tell a fused name from two common words.

These two experiments are the reason the plan does not start with a library
and hope. The libraries are useful *components*, but none of them owns the
actual problem.

---

## 3. What “reword-allowed” is allowed to mean

“Reword-allowed” has two possible readings, and the difference matters:

- **(a) Repair the upstream damage** with grammar-level edits while preserving
  every fact and the author’s voice. **This is the proposal.**
- **(b) Paraphrase for style** — make the entries smoother, more literary or
  more “correct”. **This is rejected** (see options 15, 17 and 27): it would
  replace the author’s voice with a model’s, and no diff could prove fidelity.

The current project rule is “never rewrite wording”. That rule exists to protect
archival integrity, and it should stay true for the archive. For the derived
edition, permission is granted in five explicit levels. A derived field carries
the highest level it used.

| Level | Name | Allowed | Example | Approval |
| --- | --- | --- | --- | --- |
| **L0** | Typography | Punctuation, capitalization, spacing, apostrophes, quotation marks, paragraph breaks | `i see jamie and i smile` → `I see Jamie, and I smile.` | Model + verifier + sample |
| **L1** | Mechanical repair | Split fused words, restore apostrophes, fix entity fragments, obvious typos, duplicated words | `the italicized parts art added` → `the italicized parts are added`; `therepetitivenessof` → `the repetitiveness of` | Model + verifier + sample |
| **L2** | Grammar repair | Articles, prepositions, agreement, tense consistency, pronoun case, dropped function words | `he let us me pass this time` → `he let me pass this time`; `resulting in his win of the third win` → `resulting in his third win` | Model + verifier + sample; all flagged cases human |
| **L3** | Clause recast | Rewrite a broken clause or sentence, preserving every proposition and every uncertainty | `the time was changed from to or something similar` → `the time was changed from one value to something similar` | **100% human** |
| **L4** | Factual restoration | Restore a digit, name, title or date **only from cited evidence** | `my th favourite dream` → `my 1st favourite dream` when the tracker says 1st | **100% human + evidence citation** |

L4 is not “the model guesses the number”. If no evidence exists, the reword
must work around the gap (“one particular chance”, “the tempo”) or leave the
field unresolved. **No digit may be added without an evidence reference.**

### 3.1 What is never allowed, at any level

- Adding a person, object, place, action, feeling or outcome that is not in the
  source.
- Removing or censoring sexual, vulgar, violent or embarrassing content.
- Changing who did what, negation, certainty, chronology, or the dream/lucid
  boundary.
- “Improving” the author’s deliberate style: run-on lists, repeated words used
  as emphasis, sentence fragments, invented names, Spanish/Japanese glosses,
  song lyrics, pseudo-code, or the reversed passage in `dream_id_203803`.
- Translating, summarizing, or “cleaning up” quotations.
- Touching `notes`, `original_excerpt`, titles, dates, ratings, tags or any
  metadata field.
- Rewriting the 52 `spreadsheet_events_draft` records. They are reconstructions,
  not author prose.

### 3.2 What a repair actually looks like

These are illustrative, **not applied and not reviewed**. They show the kind of
decision the edit contract is meant to make explicit.

| Source (archive) | Candidate (readable) | Class | Why it is allowed |
| --- | --- | --- | --- |
| `His name is revealed to bepolland I seem to recognize him falsely` | `His name is revealed to be Poll, and I seem to recognize him falsely` | L1 + L0 | The same entry later says “poll still has his fingers” and “Poll’s mocking suggestion”, so the fused name is recoverable from the entry itself. The comma/conjunction is typography. |
| `The italicized parts art added by myself` | `The italicized parts are added by myself` | L1 | `art` → `are` is an unambiguous typo in context; no meaning changes. |
| `revealing it to be the of clubs or spades` | `revealing it to be a card of clubs or spades` | L3 | A noun was dropped. The recast avoids inventing “ace” or “king”; a human must approve it. |
| `with the sole exception of the th chance` | `with the sole exception of one particular chance` | L3 | The ordinal was deleted. This preserves the exception without inventing a number; the alternative is to leave `th` unresolved. |
| `my th favourite dream` | leave as-is, file `unresolved` | — | The rank is a fact. Unless the tracker supplies it, no reword can recover it honestly. |

The last row is as important as the first four: **a good reword project is
allowed to decline**.

### 3.3 Why a separate layer instead of overwriting

The archive is evidence. The moment `content` is reworded in place, the repo
loses the ability to say what the upstream scrape actually contained, the
`reviewed_sha256` checkpoint becomes meaningless, and the existing tests that
assert exact stored strings start failing for the wrong reason. A separate
derived layer keeps all three intact:

- `data/9spaceking-dreams-indexed.json` — unchanged archive, still the source
  of truth for provenance.
- `data/9spaceking-dreams-readable.json` — derived edition, keyed by
  `record_id` + field, with source hash and edit log.
- The site reads both and shows a toggle, defaulting to the readable edition
  with a visible “editorially reconstructed” badge.

---

## 4. Hard constraints and design rules

These constraints come from the repository, not from taste.

1. **The archive is immutable.** No reword script may write to
   `data/9spaceking-dreams-indexed.json`. A test should enforce this by running
   the tool in a sandbox copy and hashing the original.
2. **Every derived field is traceable.** Source SHA-256, engine name/version,
   prompt hash, edit log, reviewer and date.
3. **Every change is typed and reversible.** The edit log must be sufficient to
   reconstruct the candidate from the archive without calling the model again.
4. **The verifier is deterministic.** Given the same candidate and source, it
   returns the same pass/fail result with no network access. That is what CI can
   run.
5. **The model is never the final judge.** It may generate and triage; it may
   not certify its own output.
6. **Human review is sampled, not optional.** L3/L4 and flagged fields are 100%
   human-reviewed.
7. **No silent model upgrades.** A prompt or model change starts a new edition
   version and re-runs the gold set.
8. **Offline CI.** The test suite must not require an API key, GPU, Java, or a
   model download.
9. **The dataset stays a single cacheable payload.** Adding ~400 KB of readable
   text to the build is acceptable; the existing `file://` and no-network
   properties must not regress.

The current workspace has 2 vCPU, 3.8 GB RAM, no GPU and no Java, and outbound
access is restricted. That is fine for the deterministic tooling; model
inference runs elsewhere (the maintainer’s machine or a zero-retention API).

---

## 5. Options considered — and why each was rejected

Verdicts:

- **Rejected** — not suitable as the project’s approach.
- **Partial** — useful as a component or lint gate, not as the solution.
- **Adopted** — part of the recommended plan.
- **Baseline** — keep as a fallback or comparison.

### 5.1 The option table

| # | Option | What it would do | Verdict | Why it was rejected (or what survives) |
| ---: | --- | --- | --- | --- |
| 1 | **Do nothing; ship the normalized text as-is** | Leave the 547 fields as unpunctuated lower-case runs | **Rejected** | 546 of 547 have no internal punctuation and a median of 98 words per terminal mark. The site claims readable entries; 432 fields already read as prose. Doing nothing makes the archive internally inconsistent and pushes the cost onto every reader. |
| 2 | **Finish the manual punctuation-only pass** | Continue `batch-newest-022` downward for 547 fields | **Baseline, not sufficient** | It is the right fallback and the source of the gold set, but it cannot fix “the of clubs”, “parts art”, “the `th` chance”, or fused names. At the observed batch size (~12 fields/turn) it is also 40+ turns of work. Keep it as the comparison baseline. |
| 3 | **Manual reword by one editor, 100% of fields** | A human rewrites all 72,370 words | **Rejected as the sole method** | Highest quality ceiling, but 90–180 hours of close editing, high fatigue, inconsistent decisions across months, and no machine-checkable audit trail. Human judgement is still required — as review, not as the only engine. |
| 4 | **Regex / heuristic punctuator** | Capitalize after `.`, insert commas before conjunctions, split on “and then” | **Rejected** | English sentence boundaries are not regular. Heuristics would produce plausible but wrong breaks at scale, and cannot distinguish a new sentence from a list, a quotation, or a dream transition. It also cannot repair grammar or fused words. Its only safe use is a lint check (double spaces, space before punctuation). |
| 5 | **Sentence splitters: NLTK Punkt, spaCy `sentencizer`, PySBD, syntok** | Detect sentence boundaries | **Rejected** | Measured: PySBD returned one sentence for 118/120 unpunctuated fields; syntok for 120/120. They detect existing marks; they do not insert them. syntok’s fallback splits at conjunctions, which is exactly the wrong signal in dream prose. |
| 6 | **Dedicated punctuation-restoration models: `oliverguhr/fullstop-punctuation-multilang-large`, `deepmultilingualpunctuation`, NVIDIA NeMo Punctuation & Capitalization, `punctuator2`** | Insert `. , ?` and capitalization into unpunctuated text | **Partial — baseline/candidate generator only** | They solve the easiest 30% of the problem. They cannot split fused words, restore deleted digits, fix grammar, or know that a dream transition is a new sentence. They are trained on transcripts/news, so they favor short broadcast-style sentences and will over-split a 700-word dream. XLM-R checkpoints cap around 512 tokens, forcing chunks that lose context. Output is untyped and unauditable. Worth measuring on the gold set as a cheap baseline; not the project. |
| 7 | **Truecasing: `truecase`, `sacremoses`, spaCy rules** | Restore capitalization | **Rejected as standalone** | Casing is the smallest part of the damage, and truecasers are trained on news; they will capitalize ordinary sentence starts but mangle invented names (`Selcarim`, `McGonnell`, `Shiom`, `noteFlight`). Useful inside the deterministic pre-pass with a gazetteer, not as a strategy. |
| 8 | **Spellcheck / word-segmentation stack: Hunspell, `pyspellchecker`, `symspellpy`, `wordninja`, `wordfreq`, Harper** | Fix misspellings and split fused tokens | **Partial — pre-pass only** | Already largely exhausted: the repo has applied 109 glue splits, 52 spelling/verb fixes and 37 grammar fixes. The remaining failures are ambiguity, not lexicon misses: `wordninja` turns `bepolland` into “be poll and” and `therepetitivenessof` into “the repetitive ness of”. These tools cannot decide which split is a name. Keep them for candidate generation and confidence scoring; never auto-apply. |
| 9 | **Grammar linters: LanguageTool, Harper** | Flag grammar/style problems | **Partial — lint gate only** | Both assume well-formed input with punctuation and capitalization. On a 700-word unpunctuated run they emit cascades of fragments and subject-verb warnings; on dream names and invented terms they produce false positives. LanguageTool also needs Java and a server. Use them to lint the *derived* text, not to produce it. |
| 10 | **Grammarly** | Cloud grammar/style correction | **Rejected** | No generally available, ToS-clean bulk API for a 547-field pipeline; the developer offering is approval-gated and oriented to interactive text fields. The consumer product is a browser/desktop editor, not a batch tool. It would also “correct” voice, names and deliberate fragments, and it returns no machine-readable provenance. Uploading the whole journal to a consumer service is the wrong privacy posture even for public text. |
| 11 | **Other commercial style assistants: ProWritingAid, Ginger, WhiteSmoke, Sapling, Hemingway, DeepL Write, Wordtune, QuillBot** | Grammar/style/paraphrase suggestions | **Rejected** | Same structural problems: paid or enterprise APIs, per-seat limits, no batch/provenance model, and a style objective (clarity, concision, marketing tone) opposed to archival fidelity. DeepL Write, Wordtune and QuillBot actively paraphrase; they will change meaning and voice. Hemingway has no public API and only scores readability. |
| 12 | **Google Docs / Microsoft Word built-in grammar, or a Docs-based review workflow** | Human edits in a document with suggestions | **Rejected as system of record** | Copy/paste loses the JSON structure, field boundaries and hashes; suggestions are not exportable as a typed edit log; 547 fields would be unmanageable; and the review state would live outside Git. A Docs/Sheets export can be a convenience view, but the JSON must remain the source of truth. |
| 13 | **Browser Grammarly (or similar) over the built site** | Human corrects pages interactively | **Rejected** | No write-back to the dataset, no audit trail, one field at a time, and it cannot see the source/derived distinction. It would also tempt copy-editing the archive in place. |
| 14 | **GEC models: Gramformer, CoEdIT, GECToR, `happy-transformer`, T5-jgrammar** | Grammatical error correction | **Rejected** | These are trained on learner errors (BEA-style), not on text with punctuation and digits deleted. They are prone to unconstrained paraphrase, often need a GPU and old dependency pins, and some checkpoints carry non-commercial licences. They cannot process a 1,000-word unpunctuated field reliably. Gramformer is effectively unmaintained. |
| 15 | **Generic seq2seq / paraphrase / summarization: T5, BART, PEGASUS, `textattack`** | Rewrite or summarize the entry | **Rejected** | Summarization drops content by design; paraphrase models invent and flatten. Dream prose is non-linear and full of invented names, so any model that “improves” a sentence is a hallucination risk with no way to verify facts. Not acceptable for an archive. |
| 16 | **Machine-translation round-trip** | Translate to another language and back to “fix” grammar | **Rejected** | Guaranteed translationese, pronoun/gender changes, lost cultural references, and translation of the Spanish/Japanese glosses and song titles. It also changes meaning in ways no diff can certify. |
| 17 | **Blanket LLM rewrite: one prompt per entry, accept the output** | Ask a strong model to “clean up” the text | **Rejected** | This is the tempting failure mode. It produces fluent text that silently adds details, normalizes the author’s voice, invents numbers, and differs between runs. With no edit-level audit, a reviewer cannot tell a repaired sentence from a fabricated one. The model must be constrained, not trusted. |
| 18 | **Constrained LLM editing with a typed edit log** | Model proposes; deterministic verifier + humans dispose | **Adopted** | This is the only option that combines broad language understanding with archival control. The model handles semantics (what is a sentence, which word was dropped), while the verifier enforces surface fidelity and the human owns L3/L4. |
| 19 | **Local open-weight LLM: Llama 3.x 8B, Qwen2.5 7B/14B, Mistral 7B/12B via Ollama/llama.cpp** | Private inference on the maintainer’s hardware | **Adopted as a runtime option** | Best privacy and reproducibility; no per-token cost. Not viable in this 2-vCPU / 3.8 GB sandbox, and a 7B q4 model needs roughly 5–8 GB plus context. Use it where the hardware exists; otherwise use a zero-retention hosted model. Quality must still pass the gold set; smaller models are more likely to paraphrase, so the verifier matters more. |
| 20 | **Fine-tune a custom model on the 394 reviewed fields** | Learn the house style | **Rejected for v1** | The available supervision is punctuation/capitalization edits, not rewords; 394 examples would teach the model to punctuate, which the repo can already do. It would overfit to specific dreams, need a GPU and a re-training pipeline, and the evaluation would be circular. Revisit only after 500+ human-approved L2/L3 pairs exist. |
| 21 | **LLM-as-judge as the only quality gate** | Score candidates for fidelity/readability | **Rejected as the only gate** | Judges share the generator’s blind spots, are position-sensitive and non-deterministic, and cannot certify that a digit was not invented. Use a judge for triage and disagreement detection, never as the release gate. |
| 22 | **Crowdsourcing or freelance editors** | Hire people to reword batches | **Rejected** | The material is personal, sexual and identifies real people; NDAs and vetting would be required. Style consistency across dozens of editors is poor, and none of them can certify fidelity to a dream they did not have. Cost per 72K words is likely higher than the hybrid once vetting and rework are included. |
| 23 | **Ask the author to re-transcribe everything** | Ground truth from the source | **Rejected as a full pass; adopted for gold/L4** | 72,370 words at even 15 minutes per field is 100+ hours, and memory of a 2015 dream is not a reliable oracle. The author is the right person to adjudicate the gold set, ambiguous L3 cases and evidence-backed L4 digits — not to retype the backlog. |
| 24 | **Re-scrape dreamjournal.net, Wayback captures or the machulsky61 raw pickles** | Recover the original punctuated HTML | **Rejected as the primary strategy; adopted opportunistically** | The dataset’s own limitations say the tested individual dream-page URLs were not captured by the Internet Archive and direct fetches failed. Only 1 pending field has an `original_excerpt`; 0 have an archive profile URL. Coverage is nowhere near 547. The raw pickle path (`Data/limp1.pickle`) is upstream and not in this repo. If a page is recoverable, its punctuation is gold and should override any model output, but it cannot carry the project. |
| 25 | **Align against `original_excerpt` / archived snippets** | Copy literal punctuation from a verified source | **Adopted as evidence, rejected as coverage** | This is the most trustworthy signal and should be used wherever it exists. It covers 1 of the 547 pending fields, so it is a validator and a gold-set source, not a plan. |
| 26 | **Readability-metric optimization (Flesch, Hemingway score)** | Drive text to a target reading level | **Rejected** | Dream prose is intentionally odd; optimizing readability rewards rewriting voice. Flesch also rewards short words and sentences, which would truncate complex dream logic. Use sentence length only as a guardrail, never as an objective. |
| 27 | **Voice/style transfer model** | Make the reword “sound like” the author | **Rejected** | The author’s voice is already in the source; the damage is missing marks, not missing style. A style model would add a second generative layer and make provenance impossible. |
| 28 | **Do a first pass with an LLM and never tell the reader** | Ship reworded text as if it were the source | **Rejected** | Ethical and archival failure. The derived edition must be labelled, toggleable, and traceable to the archive. |

### 5.2 The short version of the rejection logic

- **Detectors** (sentence splitters) need punctuation to detect punctuation.
- **Restorers** (punctuation models) insert marks but cannot repair words,
  digits or meaning, and are trained on the wrong genre.
- **Correctors** (spellcheckers, grammar tools, GEC, commercial assistants)
  assume the text is already well formed and optimize for a different style.
- **Rewriters** (paraphrase, MT, blanket LLM) can produce fluent text but
  cannot prove fidelity.
- **Humans alone** are accurate but too slow and inconsistent for 72K words.
- **Sources alone** are the best evidence but cover almost none of the backlog.

The recommended design is therefore a **hybrid**: deterministic tools for what
is mechanical, a constrained model for what needs semantics, evidence for facts,
and humans for judgement.

---

## 6. Recommended architecture: “propose, verify, dispose”

```text
archive field (immutable)
        │
        ├─ A. deterministic pre-pass ── glue map, entity sweep, gazetteer,
        │                               doc-level context pack
        │
        ├─ B. candidate generation ──── punctuation model (baseline)
        │                               + constrained LLM (primary)
        │                               + optional second engine
        │
        ├─ C. deterministic verifier ── schema, spans, token budget,
        │                               digit policy, entity recall,
        │                               quote/URL/format preservation
        │
        ├─ D. semantic triage ───────── round-trip, NLI/embedding,
        │                               cross-model disagreement,
        │                               LLM judge (triage only)
        │
        ├─ E. human review ──────────── 100% of L3/L4 + flags,
        │                               stratified sample of L0–L2
        │
        └─ F. readable edition ──────── data/9spaceking-dreams-readable.json
                                        source SHA + edit log + status
                                        site toggle + badge
```

### 6.1 Stage A — deterministic pre-pass

Reuse, do not replace, the existing work:

- `scripts/fix_normalization.py` for curated glue/contraction fixes.
- `scripts/spellcheck_entries.py` for the unambiguous typo list.
- `scripts/proofread_entries.py` for known names and terminal periods.
- A new gazetteer built from `jimdo-lore.json`, `dream-timeline.json`, reviewed
  fields, titles and the character directory. It is the authority for
  capitalization and the “no new named entity” check.
- A context pack per record: title/date if present, tags, rating, lore aliases,
  up to five similar approved rewords as few-shot examples, the entry’s own
  repeated names, and any `original_excerpt`.
- A damage report: fused-token candidates, missing-digit patterns, entity
  fragments, suspicious short tokens, non-ASCII spans, URLs.

No text is written at this stage. The output is a queue with context.

### 6.2 Stage B — candidate generation

Two engines, in this order:

1. **Punctuation/case baseline** (cheap, deterministic-ish). It establishes how
   much of the field is solvable without semantics and gives the verifier a
   lower bound.
2. **Constrained LLM editor.** Input: system policy + edit contract + context
   pack + source. Output: JSON with
   - `text`: the full candidate;
   - `edits`: a list of `{class, op, before, after, reason, evidence}`;
   - `unresolved`: spans the model refuses to guess;
   - `confidence`: per edit, not per field.

The model is instructed to return the **smallest edit set** that makes the
field readable, to preserve every content word unless it is provably an
upstream artifact, and to leave a gap rather than invent a number.

Run with temperature 0, a pinned model version, and a stored prompt hash. For
privacy, either run locally or use a provider with no-training/zero-retention
terms; optionally mask personal names with stable placeholders and restore them
after generation.

### 6.3 Stage C — deterministic verifier

This is the heart of the project. It runs offline in CI and rejects a candidate
before a human ever sees it.

| Check | Rule | Action on failure |
| --- | --- | --- |
| Schema | Valid JSON, required keys, known edit classes | Reject |
| Source hash | Candidate’s source SHA matches the archive | Reject |
| Edit reconstruction | Applying `edits` to the source reproduces `text` exactly | Reject |
| Typography | Starts with a capital, ends in `.!?…`, no double spaces, no space before `,.!?:` | Reject |
| Length | 0.85 ≤ candidate/source length ≤ 1.35 (per class) | Flag |
| Token budget | L0–L2: ≥97% of source content-word lemmas retained; insertions capped; deletions must be declared | Reject |
| Reordering | No content word may move more than one clause unless L3 | Flag → human |
| Digits | Candidate digit count = source digit count, unless a matching L4 evidence record exists | Reject |
| Names | Every gazetteer entity in the source appears in the candidate; no new capitalized token outside sentence starts | Reject |
| Quotes/URLs | Quoted spans, URLs, code, Spanish/Japanese text preserved verbatim | Reject |
| Sensitive content | Explicit/vulgar spans preserved; no censorship | Reject |
| Archive untouched | The run’s dataset hash equals the pre-run hash | Reject the whole run |
| Unresolved | Every skipped span is recorded with a reason | Flag |

The verifier never decides whether a sentence “sounds better”. It decides
whether the candidate is *allowed*. That separation is what makes a reword
project auditable.

### 6.4 Stage D — semantic triage

Three independent signals, used to prioritise human attention:

1. **Round-trip normalisation.** Lowercase the candidate and strip punctuation;
   compare its token multiset to the source. A large divergence means the
   model added or deleted content. This is not proof of error (L3 legitimately
   changes function words) but it is a strong flag.
2. **Entailment / embedding similarity** where a local model is available.
   Source should entail candidate and candidate should entail source for L0–L2.
   A one-way drop is a red flag.
3. **Cross-model disagreement.** If two engines produce materially different
   edits, the field goes to a human. Agreement is not proof, but disagreement
   is excellent triage.

An LLM judge can add a rubric score (faithfulness, readability, voice, no new
facts) for sorting the queue. It is never the release gate.

### 6.5 Stage E — human review

- **100%** of L3 and L4 edits.
- **100%** of verifier-flagged fields.
- **100%** of the 10 unresolved-only fields and the 156 unresolved notes.
- **100%** of any field ≥2,000 characters in whichever batch it appears, then
  a 50% sample of the rest of that size class.
- **20%** stratified random sample of L0–L2 fields per batch (at least 8
  fields), including the shortest and longest.
- **The gold set** (60 fields) reviewed before any production run and re-scored
  after any model/prompt change.

A reviewer sees the source, the candidate, a word-level diff, the edit log and
the verifier report. They choose `accept`, `accept-with-edits`, `rework`, or
`unresolved`. No reviewer edits the archive.

### 6.6 Stage F — publish

`data/9spaceking-dreams-readable.json` is written only after a batch is
accepted. The site build merges it by `record_id` and shows:

- a small badge: “Readable edition — editorially reconstructed from the
  normalized transcription”;
- a toggle: **Readable / Archive**;
- a link to the entry’s edit log (rendered as a collapsible diff);
- the archive text unchanged when toggled.

Search indexes the readable text and falls back to the archive; export includes
both. The derived file is additive, so the current 2.4 MB dataset and its
checkpoint are untouched.

---

## 7. Data model

### 7.1 Top level

```json
{
  "edition_version": 1,
  "generated_at": "2026-12-08",
  "policy": "L0-L4; see REWORD-PROJECT.md",
  "source": {
    "path": "data/9spaceking-dreams-indexed.json",
    "sha256": "<hash of the archive at generation time>"
  },
  "engine": {
    "name": "local:qwen2.5-14b-instruct-q4",
    "prompt_sha256": "<hash>",
    "temperature": 0
  },
  "fields": {
    "dream_id_204135": {
      "content": {
        "source_sha256": "<hash of the archive field>",
        "text": "This dream felt overly long and is not easy to recall. I am on a detective case ...",
        "status": "verified",
        "max_class": "L3",
        "edits": [
          {
            "class": "L3",
            "op": "replace",
            "before": "with the sole exception of the th chance",
            "after": "with the sole exception of one particular chance",
            "reason": "ordinal deleted upstream; reworded without inventing a number",
            "evidence": null
          }
        ],
        "checks": {
          "token_overlap": 0.991,
          "entity_recall": 1.0,
          "digits_source": 0,
          "digits_candidate": 0,
          "length_ratio": 1.06
        },
        "review": {
          "decision": "accept",
          "reviewer": "maintainer",
          "reviewed_at": "2026-12-08",
          "review_type": "full"
        }
      }
    }
  }
}
```

### 7.2 Status vocabulary

| Status | Meaning |
| --- | --- |
| `draft` | Generated, verifier passed, not reviewed |
| `verified` | Human accepted (or sampled and accepted) |
| `reworked` | Human edited the candidate; new candidate stored |
| `unresolved` | Deliberately left as the archive text, with a reason |
| `rejected` | Candidate failed; archive remains the displayed text |

Only `verified` and `unresolved` are published. A field with `rejected` falls
back to the archive and stays in the queue.

### 7.3 Why a sibling file, not an extra key on each entry

- Keeps `manual_punctuation_review.checkpoint.reviewed_sha256` valid.
- Keeps `--verify` and all existing tests meaningful.
- Makes the derived edition removable and regenerable.
- Avoids touching 978 entries to add one field.
- Lets the site payload include only the readable fields that exist.

---

## 8. The plan

### 8.1 Deliverables

| Deliverable | Purpose |
| --- | --- |
| `data/9spaceking-dreams-readable.json` | The derived edition; additive, keyed by source hash |
| `scripts/reword_entries.py` | Queue, context packs, verify, accept, stats, verify-edition |
| `scripts/reword_audit.py` | Gazetteer build, damage report, deterministic checks |
| `reports/reword-gold/` | 60-field gold set, reference rewords, rubric, bake-off results |
| `tests/test_readable_edition.py` | Schema, provenance, digit/entity rules, archive immutability |
| Site integration | Badge, Readable/Archive toggle, diff view, export fields |
| Docs | README section, `PUNCTUATION-HANDOFF.md` pointer, this proposal updated to “accepted” |

### 8.2 Per-batch operating loop

```bash
# 1. queue ~20K characters with context packs
python3 scripts/reword_entries.py --queue batch-r001 --max-chars 20000 \
    > /tmp/r001.jsonl

# 2. generate candidates (local or hosted; outside CI)
python3 scripts/reword_entries.py --generate /tmp/r001.jsonl \
    --engine local:qwen2.5-14b-instruct-q4 --out /tmp/r001.candidates.jsonl

# 3. deterministic verification + triage report
python3 scripts/reword_entries.py --check /tmp/r001.candidates.jsonl \
    --report /tmp/r001.report.md

# 4. human review; then accept the reviewed file
python3 scripts/reword_entries.py --accept /tmp/r001.candidates.jsonl \
    --batch batch-r001

# 5. rebuild and test
python3 scripts/build_static_site.py
python3 -m unittest discover -s tests
git add -A && git commit -m "Readable edition batch r001"
```

`--accept` writes only to `data/9spaceking-dreams-readable.json`. It refuses if
the archive hash changed since queueing, exactly like the punctuation tool.

### Phase 0 — Freeze and instrument (2 days)

- Add `data/9spaceking-dreams-readable.json` with an empty `fields` object and
  a schema test.
- Add `scripts/reword_entries.py` skeleton: `--queue`, `--check`, `--apply`,
  `--stats`, `--verify`; only `--queue` and `--check` are implemented first.
- Add a test that runs `--apply` against a temporary copy and asserts the real
  archive hash is unchanged.
- Build the 60-field gold set: 15 short/clean, 15 medium, 10 heavy damage,
  10 ambiguous/digit, 5 sensitive, 5 unresolved. Store it under
  `reports/reword-gold/` with reference rewords and a rubric.
- Freeze the current queue and record `pending_fields`/`pending_chars` so the
  project can prove it did not lose fields.

**Exit:** gold set and schema exist; `python3 -m unittest discover -s tests`
passes; archive hash unchanged.

### Phase 1 — Deterministic pre-pass (2 days)

- Run the existing normalization/spellcheck/proofread scripts (no-ops if
  already applied) and record the current state.
- Build the gazetteer from lore + reviewed corpus + titles.
- Generate the damage report: fused-token candidates, missing-digit patterns,
  entity fragments, URL/code/non-ASCII spans.
- Measure how many fields the punctuation baseline can handle without any
  wording change.

**Exit:** damage report covers all 547 fields; fused-token candidate list is
under 1% of tokens after manual curation; no archive writes.

### Phase 2 — Engine bake-off (3 days)

Run four configurations on the 60 gold fields:

| Configuration | Purpose |
| --- | --- |
| A. Deterministic + punctuation model | Lower bound; no semantics |
| B. Constrained LLM, engine 1 | Primary candidate |
| C. Constrained LLM, engine 2 | Disagreement signal |
| D. B + deterministic pre-pass | Expected winner |

Score with the rubric in §9. Pick the configuration with **zero critical
errors**, then the lowest human minutes per field. If no configuration reaches
that bar, stop the project and keep option 2.

**Exit:** a one-page bake-off report and a pinned engine/prompt.

### Phase 3 — Pilot (3 days)

- 50 real fields, stratified like the gold set.
- 100% human review, timed per field.
- Reject the batch if any critical error survives review.
- Measure how often the verifier catches a problem, how often it falsely
  blocks, and how often the model needs rework.

**Exit:** ≥95% publishable, 0 critical errors, ≤2 minutes average review time
per sampled field. Otherwise revise the prompt/engine and repeat.

### Phase 4 — Production batches (10–15 days)

- 547 fields in batches of ~20K characters (about 19 batches), ordered
  newest-first to match the existing queue.
- Per batch: generate → verify → human review sample → accept → commit.
- Any critical error rejects the whole batch and triggers a prompt review.
- Keep a running ledger of edit classes, reworks and unresolved fields.

**Exit:** every one of the 547 fields is `verified` or `unresolved` with a
reason; no batch has an open critical error.

### Phase 5 — Unresolved and L4 (2 days)

- Revisit the 10 unresolved-only fields and the 156 unresolved notes with the
  new permission model.
- For each L4 candidate, attach an evidence record (title, tracker cell,
  archived excerpt, date). No evidence, no digit.
- If the author is available, this is the highest-value 2 hours of review in
  the project.

**Exit:** every unresolved item has a decision and a reason; every L4 edit has
a citation.

### Phase 6 — Publish and integrate (3 days)

- Teach `scripts/build_static_site.py` to merge the readable edition.
- Add the badge, toggle, diff viewer and export fields.
- Update README and `PUNCTUATION-HANDOFF.md` to point at the new project.
- Add tests for schema, source hash, verifier, site toggle, and archive
  immutability.
- Run the full Python and jsdom suites; rebuild `docs/`; check `--check`.

**Exit:** site builds; tests pass; `docs/` current; the archive diff for the
whole project is empty.

### Phase 7 — Audit the already-punctuated 394 (2 days, optional)

- Run the verifier in read-only mode over the reviewed fields.
- Propose L1/L2 diffs only where the text is still clearly damaged.
- Apply nothing without review; do not reopen the checkpoint en masse.

**Exit:** a report of residual issues and a decision on whether to fix them.

### Total effort

| Phase | Person-days |
| --- | ---: |
| 0. Freeze + gold set | 2 |
| 1. Deterministic pre-pass | 2 |
| 2. Bake-off | 3 |
| 3. Pilot | 2 |
| 4. Production | 8–10 |
| 5. Unresolved + L4 | 2 |
| 6. Publish | 3 |
| 7. Audit (optional) | 2 |
| **Total** | **22–24 (24–26 with audit)** |

Part-time, that is roughly 5–6 weeks. The model work is small; the review is
the schedule.

---

## 9. Quality gates, metrics and sampling

### 9.1 Error taxonomy

| Severity | Definition | Example | Target |
| --- | --- | --- | --- |
| **Critical** | Changes a fact, adds/removes an entity, invents a digit, flips negation, changes who acted, censors content, or adds a new event | “Poll” → “Paul”; adds “three times”; removes a sexual sentence | **0 per batch** |
| **Major** | Meaning is materially harder to determine, or the sentence is still ungrammatical | wrong clause boundary that merges two scenes | ≤2% of sampled fields |
| **Minor** | Style, comma placement, capitalization of a common noun | “Mom” vs “mom” | ≤10% |
| **Cosmetic** | Spacing/typography | double space | 0 (verifier) |

### 9.2 Automatic metrics

- **Token overlap** (content-word lemmas): ≥0.97 for L0–L2; ≥0.90 for L3, with
  human review.
- **Entity recall**: 1.00 against the gazetteer; no new capitalized tokens
  outside sentence starts.
- **Digit fidelity**: source count = candidate count unless an L4 evidence
  record exists; then exact match to the evidence.
- **Length ratio**: 0.85–1.35.
- **Sentence length**: median 12–25 words per terminal mark; flag any sentence
  >60 words that is not a list, song, or code block.
- **Quote/URL/code preservation**: exact.
- **Round-trip divergence**: report the percentage of tokens that differ after
  stripping case and punctuation; high values route to human review.

### 9.3 Human rubric (1–5 each)

- **Faithfulness** — would the author recognise this as the same dream?
- **Readability** — can a new reader follow it without re-reading?
- **Voice** — does it still sound like the author, including oddity?
- **No new facts** — nothing added that is not in the source.

Acceptance: faithfulness ≥4, no new facts =5, readability ≥4, voice ≥3 on the
gold set; in production, no critical error and a mean faithfulness ≥4.2 in the
sample.

### 9.4 Sampling

- Gold set: 100%.
- Pilot: 100%.
- Production: 20% of L0–L2 per batch (minimum 8 fields), 100% of L3/L4, 100% of
  verifier flags, 100% of fields ≥2,000 characters in the first three batches.
- If a batch has one critical error, expand to 50%; if a second appears, reject
  the batch and re-run the engine/prompt.
- Record reviewer minutes per field; if the mean exceeds 3 minutes, the batch
  size or class mix is wrong.

### 9.5 Gold-set discipline

The gold set is the project’s regression test. Any change to the model, prompt,
verifier thresholds or edit contract re-runs it. A drop in any metric blocks
the change. This is deliberately stricter than “the output looked fine”.

---

## 10. Cost estimate

Order-of-magnitude only; re-check current provider pricing.

| Item | Estimate |
| --- | --- |
| Input tokens (379,515 chars, ~4 chars/token) | ~95K |
| Output tokens (similar length) | ~100K |
| Two candidates + judge + retries | ~400K–600K tokens total |
| Hosted model cost | roughly **$1–$30** at mid-tier rates |
| Local model electricity/time | a few hours on a 16 GB machine; not feasible on this 3.8 GB sandbox |
| Human review | **30–45 hours** |
| Storage | derived file ~0.4 MB; logs/candidates a few MB, keep only accepted logs in Git |
| CI | no model, no network; seconds |

The economic point: **token cost is noise; reviewer attention is the budget.**
That is why the plan spends effort on verifier precision and triage, not on
prompt cleverness.

---

## 11. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Model invents a fact or digit | Medium | High | L4 evidence rule; verifier digit count; 100% L3/L4 review; gold set |
| Voice homogenisation | High | Medium | “Repair, don’t rewrite” prompt; voice rubric; few-shot author samples; diff review |
| Proper names mangled | Medium | High | Gazetteer; no-new-capitalised-token rule; names restored only with evidence |
| Prompt injection in dream text | Low | Medium | Treat content as data; no tools; delimiters; no URL fetching |
| Privacy / provider training | Medium | High | Local model or zero-retention API; entity masking; no consumer tools; author consent |
| Reviewer fatigue | High | Medium | 20K-char batches; 20% sampling; commit per batch; stop rule |
| Model/version drift | High | Medium | Pin model + prompt hash; store outputs; gold set on every change |
| Cost overrun | Low | Low | Batch, cache, cap retries; token budget per batch |
| Licence problem | Low | Medium | Permissive models only; check checkpoint licences; no NC weights |
| Tests become flaky | Medium | Medium | Deterministic verifier in CI; model calls only in generation |
| Archive accidentally overwritten | Low | Critical | Separate file; hash guard; test on temp copy; code review |
| Reader mistakes derived for source | Medium | High | Badge, toggle, edit log, README, per-entry provenance |

---

## 12. Non-goals

- No new dream content, no completions, no “what probably happened”.
- No censorship or sanitisation.
- No translation of non-English lines.
- No title, date, rating, tag or metadata edits.
- No changes to the 52 spreadsheet drafts.
- No mass rewrite of the 394 already-punctuated fields without a separate
  decision.
- No replacement of the archive; the derived edition is additive.
- No training on the journal without explicit author consent.

---

## 13. Decisions needed before Phase 1

| # | Decision | Recommended default |
| ---: | --- | --- |
| D1 | Privacy tier: local model vs zero-retention hosted | Hosted zero-retention with entity masking for speed; local for sensitive fields; never consumer tools |
| D2 | Publish the derived edition on the site? | Yes, with badge + toggle + edit log |
| D3 | Scope: 547 pending only, or all 978? | 547 + 10 unresolved first; audit the rest in Phase 7 |
| D4 | Digits: restore from evidence or always work around? | Restore only with an evidence record; otherwise reword around the gap |
| D5 | Who approves L3/L4? | The author/maintainer; one named reviewer, recorded per field |
| D6 | Keep the manual punctuation queue running in parallel? | Pause it; the derived project subsumes the backlog. Keep `--stats` as the ledger |
| D7 | Engine choice | Decide on the gold set, not in advance |

---

## 14. First three commits (if approved)

1. `docs: add readable-edition proposal and schema test`
   — this document, an empty `data/9spaceking-dreams-readable.json`, and a test
   that the archive is untouched.
2. `feat: add reword queue and context packs`
   — `scripts/reword_entries.py` with `--queue`/`--check`, gazetteer builder,
   damage report.
3. `test: add 60-field gold set and baseline report`
   — `reports/reword-gold/`, rubric, and the punctuation-model baseline.

No dataset text changes in any of the three.

---

## Appendix A — Reproduction commands

```bash
# Current state
python3 scripts/punctuate_entries.py --stats
python3 scripts/punctuate_entries.py --hash
python3 scripts/punctuate_entries.py --verify

# Counts used in this document
python3 - <<'PY'
import json, re, statistics, sys
sys.path.insert(0, "scripts")
import punctuate_entries as pe

data = json.load(open("data/9spaceking-dreams-indexed.json"))
rows = pe.pending(data, "all")
print("pending", len(rows), "chars", sum(len(t) for _, _, t in rows))
print("words", sum(len(t.split()) for _, _, t in rows))
print("no internal punctuation",
      sum(1 for _, _, t in rows if not re.search(r"[.,;:!?]", t[:-1])))
print("median words per terminal",
      statistics.median(len(t.split()) / max(1, len(re.findall(r"[.!?]", t)))
                        for _, _, t in rows))
print("digits", sum(1 for _, _, t in rows if re.search(r"\d", t)))
PY
```

The PySBD/syntok and wordninja figures come from a throwaway virtualenv:

```bash
python3 -m venv /tmp/v
/tmp/v/bin/pip install pysbd syntok wordninja
# then run the segmenters over 120 pending fields and 60 reviewed fields
```

They are evidence for rejecting option 5 and option 8, not part of the
production dependency set. The repo should not add these packages just to
reproduce the proposal.

---

## Appendix B — Library and service landscape (one-line verdicts)

| Tool | Category | Verdict |
| --- | --- | --- |
| NLTK (Punkt) | Sentence tokenizer | Rejected: needs punctuation |
| spaCy (`sentencizer`, parser) | Sentence tokenizer | Rejected: needs punctuation; parser degrades on unpunctuated text |
| PySBD | Rule-based sentence splitter | Rejected: measured 1 sentence for 118/120 fields |
| syntok | Sentence/word segmenter | Rejected: 120/120 one sentence |
| `punctuator2` | LSTM punctuation | Partial: baseline only, no words/digits |
| `oliverguhr/fullstop-punctuation-multilang-large` | XLM-R punctuation/case | Partial: baseline only, 512-token chunks, genre mismatch |
| `deepmultilingualpunctuation` | XLM-R punctuation/case | Partial: same limits |
| NVIDIA NeMo Punctuation & Capitalization | ASR punctuation | Partial: GPU-oriented, transcript genre |
| `truecase` / `sacremoses` | Truecasing | Rejected alone: names, news bias |
| Hunspell | Spellchecker | Partial: lexicon only |
| `pyspellchecker` | Spellchecker | Partial: already used |
| `symspellpy` | Fuzzy spellchecker | Partial: already used |
| `wordninja` | Word segmentation | Partial: “bepolland” → “be poll and” |
| `wordfreq` | Frequency lexicon | Partial: scoring only |
| Harper (`harper-py`) | Grammar/spell linter | Partial: already used; lint gate |
| LanguageTool | Grammar/style linter | Partial: Java, fragments, false positives on names |
| Grammarly | Commercial grammar | Rejected: no batch API, no provenance, consumer privacy |
| ProWritingAid | Commercial style | Rejected: paid API, style objective |
| Ginger / WhiteSmoke / Sapling | Commercial grammar | Rejected: same |
| Hemingway | Readability | Rejected: no API, wrong objective |
| DeepL Write / Wordtune / QuillBot | Paraphrase | Rejected: meaning drift |
| Gramformer | GEC | Rejected: unmaintained, GPU, learner-error domain |
| CoEdIT | Instruction GEC | Rejected: licence/GPU/paraphrase risk |
| GECToR | GEC | Rejected: needs training, GPU |
| `happy-transformer` | GEC | Rejected: same |
| T5 / BART / PEGASUS | Seq2seq | Rejected: summarization/paraphrase |
| `textattack` | Adversarial text | Rejected: not an editor |
| `sentence-transformers` | Embeddings | Partial: triage only |
| `difflib` / `rapidfuzz` | Diff/similarity | Adopted: verifier |
| `jsonschema` | Schema validation | Adopted: verifier |
| OpenAI / Anthropic / Google LLM APIs | Constrained editor | Adopted with verifier |
| Ollama / llama.cpp | Local inference | Adopted as runtime option |
| Google Docs / Sheets | Review UI | Rejected as system of record; optional export |
| WordPress | Publishing | Not applicable: the site is static and offline-first |

---

## Appendix C — Why the layering matters for the existing tests

The current suite asserts, among other things:

- `normalize_for_compare` treats punctuation as free but letters/digits as
  meaningful;
- reviewed fields are never re-queued;
- the checkpoint hash matches the stored batches;
- the site build is current.

A reword pass that overwrote `content` would break the first and third
assertions for legitimate reasons, forcing the tests to be weakened. A separate
derived file keeps every existing assertion true and adds new ones:

- every readable field points at a real archive field and a matching SHA;
- applying the edit log reproduces the candidate;
- no archive hash changes during an apply;
- every L3/L4 field has a human approval record;
- every digit in a candidate has an evidence record;
- the site contains both the readable text and the archive text.

That is the difference between “we rewrote the journal” and “we published a
readable edition alongside it”. The second is the project worth doing.
