# L2–L4 editorial review

This is the consolidated, navigable review. Each batch is a historical snapshot;
read later batches and author follow-ups before acting on earlier proposals.
It retains the batch discussions, author decisions, open questions, source
limitations and coverage caveats. Applied L2 edit tables and per-record
inventories are in the original documents. For these complete originals,
download the [lossless review history](archive/l2-l4-review-history.zip); its
Markdown files are unchanged snapshots from before consolidation. Extract it to
browse the original files; links to other repository files retain their original
relative paths. Dream content and the reader-facing site have not been changed
by this consolidation.

**Editorial rules:** L2 grammar fixes at confidence ≥0.80 may be published; L3
recasts require human review; L4 factual restorations require human review and
cited evidence. Missing values are not inferred, and `<unknown>` markers do not
claim a recovered fact. The [L0/L1 queue](readable-edition-review.md) remains
separate. Its active question queue is now closed (**0 fields / 0 questions**);
see the current [readable-edition review](readable-edition-review.md) and the
[resolutions log](../data/9spaceking-dreams-readable-resolutions.json). The 884
text-bearing records have coverage across these passes. The follow-up also reads
all 52 local spreadsheet-draft reconstructions line by line;
no nonempty prose fields remain outside the review passes in the current archive.
This coverage does not mean source originals were all recovered or the spreadsheet
drafts were verified against originals. The 153 records without prose still need
source recovery before a text review is possible. Undated records are in display order, not proven chronology.

## Batches

- [Initial proposals and decisions](#initial-proposals) (`five-star-higher-level-review.md` in the history ZIP)
- [All five-star records](#five-star-review) (`five-star-l2-l4-review.md` in the history ZIP)
- [52 spreadsheet-draft reconstructions](#draft-reconstructions-follow-up) (`draft-reconstructions-l2-l4-review.md` in the history ZIP)
- [Author follow-up: unknown values and readings](#author-unknown-values) (`author-follow-up-unknown-values-l2-l4.md` in the history ZIP)
- [Newest 100 records](#newest-100) (`recent-100-l2-l4-review.md` in the history ZIP)
- [100 additional text-bearing records](#next-100-text) (`next-100-text-l2-l4-review.md` in the history ZIP)
- [156 undated text-bearing records](#undated-156) (`undated-156-l2-l4-review.md` in the history ZIP)
- [200 additional text-bearing records](#undated-200) (`undated-next-200-l2-l4-review.md` in the history ZIP)
- [Remaining 310 text-bearing records](#remaining-310) (`remaining-310-text-l2-l4-review.md` in the history ZIP)

---

<a id="initial-proposals"></a>
## Initial proposals and decisions


**2026-12-08 · initial five-star batch, plus maintainer proposals**

L0/L1 screening is complete. This is a small follow-up, not a claim that L2–L4 are complete. The maintainer has supplied these editorial categories and publication rules:

- **L2 — grammar repair:** auto-publishable when confidence is at least 0.80.
- **L3 — clause recast:** 100% human review; never auto-publish, even at 0.80 or above.
- **L4 — factual restoration:** 100% human review **and an evidence citation**; never auto-publish. An explicit `<unknown>` marker records a gap, not a factual restoration.

Confidence is an editorial judgment, not evidence. These rules do not implement an automatic publishing mechanism: `readable_edition.py` still verifies stored changes using its existing L0/L1 invariants. Most first-batch suggestions below remain unscored and pending; two were subsequently applied in the [full five-star triage](#five-star-review). Excerpts in the pending table are from the effective readable edition, not necessarily the normalized archive; check them again before applying anything.

### Coverage and priorities

The archive has 113 records rated 5/5: 47 normalized full-text records, 52 spreadsheet-event drafts, 11 metadata-only records, two user-supplied excerpts, and one user-supplied restored text. The 102 records with body text include the drafts; they are **not** all recovered originals. These are record counts, not necessarily distinct dream counts: do not merge a metadata record with a draft without evidence.

This batch reviewed the bodies of 12 five-star records in context: `dream_id_211120`, `dream_id_197694`, `dream_id_198619`, `dream_id_199610`, `dream_id_200069`, `dream_id_200080`, `dream_id_200326`, `dream_id_200522`, `dream_id_200690`, `dream_id_201092`, `dream_id_201179`, and `dream_id_209086`. Their author comments, when present, were also read. The findings below are selected opportunities, not an exhaustive list even for these 12 records. The 52 reconstructions were not style-edited as if they were original prose, and AQUARIUS remains locked verbatim.

### Initial batch: wording proposals

These suggestions are unscored and remain pending; they should not be automatically applied. Some may require L3 rather than L2 judgment. The normalized source has lost punctuation and other information, so even apparently simple rewrites can change emphasis or hide uncertainty. Each replacement applies only to the quoted span, not the whole sentence or paragraph.

| Record and field | Current span | Suggested span | Rationale / risk |
| --- | --- | --- | --- |
| `dream_id_211120` · The Garden I Grew · content | “forcing the original person into a corner and then confronting him to his punishment” | “forcing the original person into a corner and then confronting him with his punishment” | Improves the preposition; the exact nature of the punishment remains unspecified. |
| `dream_id_211120` · The Garden I Grew · content | “I am very proud of this, and then move onto something else.” | “I am very proud of this, and then move on to something else.” | Makes the transition easier to read without changing the sequence. |
| `dream_id_197694` · Nice Meal With Sister · content | “We eat it, tasting very sweet, although noted when I was awake, not quite as sweet as real life cotton candy.” | “We eat it, and it tastes very sweet, although I noted when I was awake that it was not quite as sweet as real life cotton candy.” | Clarifies who made the waking comparison; preserves the comparison itself. |
| `dream_id_199610` · A Kiss in the Dark · content | “Someone comments how there seems to be no loops” | “Someone comments that there seem to be no loops” | Smooths the grammar; leaves the speaker unidentified. |
| `dream_id_200069` · Golden Glow · content | “although they are mostly gotten rid of with my traps” | “although my traps get rid of most of them” | Makes the clause more direct; preserves that most, not all, are stopped. |
| `dream_id_200080` · Just Kidding, Mongols · content | “We reach an airplane, or at least inferred airplane from the looks of what I stepped onto” | “We reach an airplane, or at least what I infer to be an airplane from the looks of what I stepped onto” | Preserves the author's uncertainty about the airplane. |
| `dream_id_200326` · A Sport From Scratch · content | “I think my subconscious was now struggling to create feelings now that I was nearly awake.” | “I think my subconscious was struggling to create feelings now that I was nearly awake.” | Removes a repeated “now”; keeps the author's interpretation as such. |
| `dream_id_200522` · Swamp Government · content | “I ask to see how close of a call it was, and he reveals only the tip of my toe barely managed to step past the line marking.” | “I ask to see how close a call it was, and he reveals that only the tip of my toe barely managed to step past the line marking.” | Improves the construction; does not alter the timing or result. |
| `dream_id_201092` · Up, Up, Down, Down · content | “I had then a false awakening where I wrote down the Doctor dream and the Konami code one before really waking up.” | “I then had a false awakening where I wrote down the Doctor dream and the Konami code one before really waking up.” | Moves the adverb only; keeps both apparent dream descriptions. |

Avoid flattening vivid repetition, changing tense throughout a dream, renaming characters, or treating strange dream events as mistakes. The author's voice and uncertainty take precedence over smoothing.

### L3: interpretation and structural questions

- **`dream_id_197694` — Nice Meal With Sister:** “some sand water” and “a string similar to a beautiful melody” are awkward, but the exact intended setting and music description are not certain. Ask the author rather than silently choosing “sand and water” or rewriting the music.
- **`dream_id_198619` — Intruder's Hour:** “feeling no force omitted from the rest of the monolith” could be a word substitution or a more complex description of the power. Do not change “omitted” to “emitted” without confirmation. The two missing times are now marked `<unknown>` at the author's request; no numbers are supplied.
- **`dream_id_200326` — A Sport From Scratch:** the long sentence beginning “I had to use a little lucid power” intertwines the breeze, the feeling of a touch, and the apparent loss. A larger sentence split may help, but first ask which actions and realization the author intended to connect; the narrator ultimately defeats the opponent, so do not normalize the sequence into a conventional sporting result.
- **`dream_id_201179` — Wild Technique:** the author later accepted “this dream started off is all green flowery place” as-is. The queue question was retired without changing the prose or claiming an original reading.
- **`dream_id_209086` — Giant Lighthouse:** the author later accepted Jamie's greeting and the closing comparison as-is. Both queue questions were retired without changing the text or claiming to recover the music reference.
- **`dream_id_200690` — Dream Guide:** the author initially requested `<unknown>` for the trailing “p.”, then requested deletion of isolated trailing `p.`/`P.` markers as possible paragraph artifacts. The readable edition no longer contains either marker or placeholder; the archive and resolution log retain the history. The marker's origin is not established.

### L4: archived follow-up and source status

- The author provided 20,000 leagues for OZ&SHIOM, did not recall the other L4 details, and directed `<unknown>` stubs and archival of the questions. The [follow-up decisions](#l4-archived-decisions) record the changes. The five questions in the four five-star L0/L1 queue rows have been retired with their former spans preserved in the [resolutions log](../data/9spaceking-dreams-readable-resolutions.json).
- AQUARIUS (`dream_id_228521`, locked) and Demonstration (`spreadsheet_5star_2020_demonstration`) remain explicitly partial. The 52 spreadsheet reconstructions remain drafts and 11 metadata-only records have no prose. Those source statuses are not claims of recovery, even though the author dismissed the L4 questions.
- The separate L3 first-batch interpretation questions, including **Intruder's Hour** and **Nice Meal With Sister**, remain recorded above; this follow-up does not invent interpretations or convert them into source restorations.

### Maintainer's additional proposals and decisions

These records are not labelled 5/5; they are included because the maintainer specifically supplied them. The original archive remains unchanged.

#### L2 — applied

- **`dream_id_200239.content` — Potter's Time Travel:** the effective text's “a mysterious woman, she is never seen only her voice is heard, gives them two things to guess” now reads “a mysterious woman who is never seen — only her voice is heard — gives them two things to guess”. The maintainer classified this as L2, confidence **0.87**. The existing verifier records the word change as a reasoned fix under its L0/L1 storage rules; that technical classification does not override the editorial L2 label.

#### L3 — pending human decision, never auto-publish

- **`dream_id_201891.content` — Cool, Cool, Very Cool:** the supplied proposal was to recast the garbled fragment `he says it is merely dquot jfirst named last name ji was quite impressed` as `he says it is merely 'J first named last name I' — I was quite impressed`, confidence **0.72**. The current archive actually reads `but he says it is merely "D", J. First name D, last name J. I was quite impressed`; its readable overlay reads `but he says it is merely "D. J.". First name D, last name J. I was quite impressed`. The supplied fragment and proposed name do not match that source context. **Not applied:** the actual name requires human evidence or a decision, especially as the author does not remember it. The separate malformed punctuation in the current overlay is not evidence for a different name.
- **`dream_id_204135.content` — The Case That Drained Me:** change `with the sole exception of the th chance` to `with the sole exception of one particular chance`, confidence **0.82**. The archive contains the former; the current readable edition already says `with the sole exception of chance <unknown number>`. **Not applied:** this is an L3 recast regardless of confidence, and would remove the explicit ordinal-gap marker. Human review is needed before changing it. No ordinal has been inferred.

#### L4 — unknowns marked, not restored

- **`dream_id_203260.content` — Mr. Koch's Class:** the missing grade was already marked `<unknown number>`; at the author's request it now reads `grade <unknown>`. The author does not remember the grade. The different missing ranks and quantities in this same field remain open in the existing L0/L1 queue.
- **`dream_id_200239.content` — Potter's Time Travel:** the missing age was already marked `[unknown number]`; at the author's request it now reads `she was over <unknown> years old`. The author does not remember the age.

Neither marker supplies a number or constitutes an evidence-backed factual restoration. Both underlying values remain unknown; a future factual restoration would require human review and a cited source.

### Safe next step

The author can accept, reject, or revise individual unscored suggestions and answer L3/L4 questions by record ID. Before implementing any accepted edit, verify its exact current context and preserve the archive, the locked excerpts, open questions, and L0/L1 checkpoint semantics. Run the existing readable-edition verifier and static-site checks after any implemented change. This batch is deliberately limited and leaves the rest unreviewed at this level.

*Complete original: `five-star-higher-level-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="five-star-review"></a>
## All five-star records


**2026-12-08 · 113 records triaged · original archive unchanged**

This pass prioritizes every record rated 5/5. The categories and publication rules are those supplied by the maintainer: **L2** grammar is auto-publishable at confidence ≥0.80; **L3** clause recasts always require human review; **L4** factual restoration always requires human review and an evidence citation. Confidence is a judgment, not proof. No general automatic publisher has been implemented.

### What was reviewed

- **47 normalized full-text records:** read the effective readable bodies and available author comments for grammar, interpretive passages, and missing evidence. “Full text” is the upstream status, not a guarantee that the original survived preprocessing intact. Earlier L0/L1 and first-batch findings were retained rather than reset.
- **One user-restored text and two user-supplied excerpts:** read as supplied. AQUARIUS is locked verbatim; both excerpts remain partial, and E N I G M A is attributed to the author's restoration rather than an independently retrieved page.
- **52 spreadsheet reconstructions:** compared each lead summary against its locally stored event outline and, when present, its one-line plot summary; inventoried the provenance and need for original text. This is **not** a line-by-line verification of every draft annotation against the live spreadsheet, nor an edit of the reconstruction as if it were original prose.
- **11 metadata-only records:** inventoried as having no body to edit. They still need source text before a prose review can be performed.

The archived per-record inventory accounts for all 113 **records**, not necessarily 113 distinct originals: avoid merging apparent duplicates without reliable matching evidence. A full contextual edit of 52 draft reconstructions or a factual verification against external sources was not performed. The local spreadsheet fields are transcribed evidence, not newly retrieved originals. Findings are selected issues, not proof that every possible defect was found.

### L2 repairs applied

The following changes are in the derived readable edition, not the archive; they were checked in context and scored individually. The exact archive and other metadata were not rewritten. Reasons are also stored with wording changes in the readable overlay; the spacing-only repair is verified under the existing L0 alphanumeric invariant. The previous five-star review contained two of these as unscored suggestions, now reviewed and applied.

*The table of applied edits is preserved in the original* `five-star-l2-l4-review.md` *in the history ZIP.*

No other wording suggestion is implicitly approved by this pass. The [first-batch report](#initial-proposals) retains its other unscored wording proposals, and the separately supplied L3 proposals for non-five-star records remain pending there.

### L3: author-reviewed changes

The author responded to four of the initial questions on 2026-12-08. These recasts were applied to the **readable edition only**, not automatically; the before and after are recorded below and the overlay keeps the reason for each. They are author-provided interpretations, not independently recovered source text. For the first, the author said “I think,” so the exact original wording remains uncertain.

| Record / field | Previous readable span | Applied reading | Author's clarification |
| --- | --- | --- | --- |
| `dream_id_198942.content` | `my dream's the romantic and action dreams seem to actually overlap` | `my dreams — the romantic and action dreams — seem to actually overlap` | Thinks it meant “my dreams: romantic and action.” |
| `dream_id_200812.content` | `Her expression right after she wakes up pretty much just pretend that she's in bed.` | `After she wakes up, she seems to be pretending to be in bed.` | Suggested that after she wakes up, she seems to be pretending to be in bed. |
| `dream_id_202596.content` | `show me this dream front your point of view` | `show me this dream from your point of view` | Confirmed “from your point of view” for the quoted goal. |
| `dream_id_202823.content` | `A past teacher I have none in real life` | `A past teacher that I didn't have in real life` | Clarified that the past teacher was not one the author had in real life. |

#### Follow-up: remaining four cases

On 2026-12-08 the author supplied a reading for `dream_id_203873.content`: `with the sheet music shown measures and others use it` → `with the sheet music measures shown`. This was applied as an author-reviewed L3 recast; the original archive remains unchanged. The earlier possible missing-measure-count question is superseded by this clarification, not an independently recovered number.

The author accepted the existing wording **as-is** for the other three cases, so the higher-level questions are dismissed without changing the prose:

| Record / field | Accepted as-is | Outcome |
| --- | --- | --- |
| `dream_id_204326.content` | `all beginning with "I love the way." and as the dream almost ends` | No recast or punctuation change. |
| `dream_id_209086.content` | Jamie's greeting and the closing music/comparison clause | Both corresponding questions retired from the L0/L1 queue, with the current text preserved. |
| `dream_id_201179.content` | `this dream started off is all green flowery place` | The corresponding L0/L1 question was retired; the current text remains unchanged. |

Acceptance closes these editorial questions; it does **not** establish missing wording, the music reference, or an independently recovered original. The queue's two retired rows are documented in the [resolutions log](../data/9spaceking-dreams-readable-resolutions.json). Other first-batch interpretation questions remain in the earlier report, including **Nice Meal With Sister**, **Intruder's Hour**, and **A Sport From Scratch**; the separate Dream Guide detail was subsequently marked unknown and archived below.

<a id="l4-archived-decisions"></a>
### L4: archived decisions

The author supplied **20,000** for the undersea passage and said the other listed details were not remembered, requesting `<unknown>` markers and removal from the active question list. The direct evidence for the number is the author's 2026-12-08 conversation message: “it’s 20,000 leagues under the sea.” The source page was not independently retrieved. This is an author-supplied restoration, not a claim of independent verification.

These decisions are archived below, not active clarification requests. The original indexed archive is unchanged; markers are editorial placeholders, **not** recovered facts. The four previous five-star L0/L1 queue rows and their original questions are also retained in the [resolutions log](../data/9spaceking-dreams-readable-resolutions.json), including the damaged URL and the stray `p.` that the author subsequently directed us to remove.

| Record / field | Archived decision in the readable edition |
| --- | --- |
| `dream_id_202803.content` | “Get me to **20,000 leagues under the sea!**” uses the author's number. The unidentified article link is `link to article <unknown>`; its target is not invented. |
| `dream_id_198619.content` | Both missing times are marked `from <unknown> to <unknown>`; the earlier separate L3 question about “force omitted” remains unchanged. |
| `dream_id_200362.content` | Both missing card descriptions use `<unknown>` before “of clubs”; the missing original formatting is noted as `[Original formatting: <unknown>]`. No rank or original style is inferred. |
| `dream_id_210776.content` | The missing repetition count is `I have only done it <unknown> times`. |
| `dream_id_205246.content` | The lost dating duration and age are marked `<unknown>`; no number is inferred. |
| `dream_id_202465.content` | `[Original formatting: <unknown>]` records the unknown italic/color boundaries without assigning text to either category. |
| `dream_id_209200.content` | The damaged NoteFlight address and missing tempo are marked `<unknown>`. The surviving damaged address remains in the immutable archive and resolution log, not as a guessed link. |
| `dream_id_203872.content` | The missing time is marked `from <unknown> am`. |
| `dream_id_204520.content` | The incomplete “absorb” phrase is marked `absorb <unknown>`. |
| `dream_id_200690.content` | The trailing `p.` was initially marked `<unknown>`. The author subsequently requested deleting isolated `p.`/`P.` markers, so the marker and its placeholder are now removed; the source and resolution log retain the original fragment. |

There are no five-star L0/L1 clarification rows left in the active queue. Other unrelated L0/L1 questions and the separate L3 first-batch wording questions have not been discarded.

#### Source status (not an active question list)

The two user-supplied excerpts remain partial, and AQUARIUS stays locked verbatim. The 52 spreadsheet reconstructions are still labeled drafts, and the 11 metadata-only records still have no prose. No `<unknown>` body was inserted into an absent dream or a locked excerpt, no draft was relabeled as an original, and unknown formatting was not reconstructed. These source limitations remain factual even though the author has dismissed the questions; preserve status and provenance if an original is later supplied.

*Complete original: `five-star-l2-l4-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="draft-reconstructions-follow-up"></a>
## 52 spreadsheet-draft reconstructions


**2026-12-08 · all 52 draft text fields reviewed · indexed archive unchanged**

This follow-up completes a deeper prose-level review of the 52 records previously marked **Draft summary triaged** in the [five-star review](l2-l4-review.md#five-star-review). Each complete reconstruction was read line by line in context, including its lead summary, rendered event outline, notes, comments, rating trend and one-line plot summary where present. The 52 fields contain 45,232 characters in total. The scope is the text of the **draft reconstructions**, not missing original dream prose.

The records are selected by `content_status == spreadsheet_events_draft`; the inventory at the end names every selected record. They are all 5/5 spreadsheet records. This pass reviewed the actual local reconstructed text more closely than the earlier cross-check of lead summaries against local tracker fields. It still does **not** verify every detail against a live spreadsheet, establish that a reconstruction is complete, or recover an original dream.

### L2: reviewed, no repairs applied

No high-confidence L2 grammar repair was justified. The lead summaries were read against the recorded event sequence and associated notes; no clear grammar defect in the editorially written summaries warranted a change. Some lead blurbs use intentional compressed, fragment-style synopsis phrasing; none was expanded because that would alter the summary style rather than fix an unambiguous error. The immutable indexed archive and derived readable edition are unchanged by this pass.

An offline spell/grammar lint was used as a candidate finder, not as an authority. Its flagged spelling and style suggestions were reviewed in context. They involved spelling variants (`grey` / `flavoured`), proper names and coined labels (`Virsieras`, `Korosensei`, `Coolio`), abbreviations and tracker shorthand (`V.`, `x2`, `x5`, `n/a`, `PTV`), quoted notes, and optional comma preferences. None established an unambiguous L2 correction to the reconstruction. Quoted spreadsheet wording and labels are retained rather than silently rewritten as if they were the lost dream text.

### L3: no recasts proposed

No L3 recast was applied or queued. The reconstructions deliberately summarize spreadsheet beats rather than narrate an original dream; changing their interpretation based on plausibility would overstate the evidence. Where a note is fragmentary or a label is unexplained, it remains as transcribed instead of being expanded.

### L4: source limits

No factual restoration was made. The available evidence remains the locally retained spreadsheet-derived fields and the reconstruction that represents them. The five-star rating and recorded calendar placement are dataset metadata, not independent confirmation of a dream's original wording. If the original prose or spreadsheet source is later recovered, preserve the current draft and its provenance until a field-by-field comparison can be made.

*Complete original: `draft-reconstructions-l2-l4-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="author-unknown-values"></a>
## Author follow-up: unknown values and readings


**2026-12-08 · 8 questions across 7 fields resolved at the author's direction · source archive unchanged**

After reviewing the lowest-confidence items, the author directed that omitted numerical values be marked `<unknown>` rather than guessed, and that those questions be closed as resolved. This includes number gaps even where the original wording was severely damaged. The author also supplied readings for two corrupted passages. The readable edition records these decisions; the immutable indexed archive retains the original text. The placeholders are gaps, not restored facts, and the two readings are author interpretations rather than independent source recovery.

### L4: omitted numbers marked unknown

Eleven `<unknown>` markers were added for the numeric omissions in these five fields. The earlier grade marker in `dream_id_203260.content` was already present and is not included in this count.

| Record / field | Omission | Applied readable marker(s) |
| --- | --- | --- |
| `dream_id_203260.content` — Mr. Koch's Class | The missing rank at the start, rank increase per week, upper rank, and total number of ranks. | `Teachers begin at <unknown> rank and you get promoted up <unknown> rank each week, up to <unknown> rank, for <unknown> ranks in total.` |
| `dream_id_213362.content` — Town of Magic | The starting coordinate pair. | `starting from (<unknown>, <unknown>) as I venture` |
| `dream_id_211807.content` — Strange Song Titles | Font point size and the first stage's duration in months. | `looking like <unknown>-point font`; `the first is for <unknown> months then onwards` |
| `dream_id_211306.content` — Soar, Unstable | Corrupted numeric example and the intended value in the size progression. | `guessing random numbers such as <unknown>, probably meant to say <unknown> based upon this progression` |
| `dream_id_210212.content` — Unhurried | The watch's reading. | `as my watch reads <unknown>` |

No numerical value has been inferred. The existing prose around these gaps was retained except where the marker had to occupy the missing-value slot.

### Author-supplied readings

These changes follow the author's interpretations. The author's tentative wording is preserved in this record of the decision; neither is presented as an independently recovered original.

| Record / field | Previous phrase | Applied reading | Status |
| --- | --- | --- | --- |
| `dream_id_209699.content` — Energy Game | `as I have thousands of light the energy in the game` | `as I have thousands of light, the energy in the game` | Author said this “could be” the intended wording; remains a tentative interpretation. |
| `dream_id_210955.content` — Star Girl | `a marco f king star girl` | `a Marco fucking star girl` | Author thinks this is the intended parody phrase. |

### Queue and provenance

Eight unresolved questions across these seven fields were removed from the active proposal queue and recorded individually in `data/9spaceking-dreams-readable-resolutions.json`. At that historical checkpoint, the queue contained **46 fields / 51 questions**; later author follow-ups have closed it to **0 fields / 0 questions**. The readable edition verifier covers all 1,071 nonempty prose fields; no source text, dates, ratings, or other metadata were changed by this follow-up.

*Complete original: `author-follow-up-unknown-values-l2-l4.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="newest-100"></a>
## Newest 100 records


**2026-12-08 · current site ordering · source archive unchanged**

### Scope and selection

This batch is the first **100 records in the site's default newest-first order**, without a search or filter, using the dates currently recorded in the dataset. Dated records precede undated records; dates sort descending, equal-date numeric Dream Journal IDs sort descending, and dataset order breaks remaining ties. This is a reproducible display-order selection, **not** a claim that IDs establish dream dates or that every displayed date is independently verified. The cutoff is `dream_id_230104`, dated 2021-07-19; the first record is dated 2026-12-06. `spreadsheet_5star_2022_futurama` is month-only (September 2022), not a day-level date. The two homepage snippets have null archive IDs; their site-generated `homepage_…` identifiers below are display keys, not recovered Dream Journal IDs.

The displayed date for `dream_id_217674` is 2025-05-27 but the author's Jimdo landmarks page places it in 2018. The repository preserves both observations rather than settling the conflict ([documented discrepancy](../data/jimdo-lore.json)). It appears here because this batch follows the site's stored-date ordering, not because the 2025 date is verified. Undated records were not included merely by guessing their position.

The 100 records consist of **17 with some body text and 83 without**. Of the text-bearing records, three are local full entries, one is an indexed full-text record, one is a normalized full-text record, eight are explicitly truncated profile excerpts, two are profile excerpts shown as captured, one is a homepage excerpt, and one is a calendar-only spreadsheet draft. The 83 without bodies comprise 82 metadata-only records and one title-only homepage record. These are records, not necessarily 100 distinct recovered dreams; no potential duplicates were merged.

All 16 available non-draft bodies were read in context, including the surviving portions of truncated excerpts; the calendar-only draft was checked against the locally recorded tracker data. This is not a review of missing text, a live spreadsheet verification, or proof that no other issue exists. The inventory accounts for all 100 records. Any author comments present were included; these selected records have no nonempty author comments.

### L2: applied grammar repairs

These are individual, high-confidence grammar repairs to the derived readable edition, with the original archive unchanged. The author's rules permit L2 publication at confidence ≥0.80. Each change has a reasoned fix in the overlay; the 2023 profile excerpt remains labeled as an excerpt and is not represented as a full recovery.

*The table of applied edits is preserved in the original* `recent-100-l2-l4-review.md` *in the history ZIP.*

No punctuation, ending, or wording was added to the eight explicitly truncated excerpts. Repetition, unusual dream events, the explicit content of excerpts, and the SCP log format were not normalized away.

### L3: proposals for human review only

No L3 proposal was applied automatically. These questions do not assert an answer or warrant silently changing the dream's meaning.

| Record / field | Passage | Question |
| --- | --- | --- |
| `local_eb33187db5ac427682a4e70bcd27ed9e.content` | `I plan some glass cubes wondering whether to make it really big but spend more budget.` | Does “it” mean one cube or the plan as a whole? A recast would choose a referent; leave it as written until clarified. |
| `dream_id_203850.content` | `We then plan to go back, except my mom has someone different; he drives even more recklessly than me` | Does this mean someone else drives the mother's car, or something else? The passage names a driver but does not fully specify the relationship. Do not supply a new subject or relationship. |
| `dream_id_236177.content` | `She is pinning some boy against the wall in a spread eagle position while he's naked and marking some research results.` | Is the girl or the boy marking the results? Attachment is ambiguous. The surviving excerpt is all that is available; no attribution is inferred. |
| `homepage_more-kissy.content` | `I'm talking to Kelly again who's on my left side, as she's talking normally I suddenly get a strange urge` | The speaker and sequence are intelligible, but punctuation could be recast for readability. Any recast needs author review. The archive record has a null ID, so the site-generated homepage slug is not an archive key usable for an overlay. |

### L4: source limitations and evidence

- **Eight truncated excerpts:** `dream_id_236337`, `dream_id_236265`, `dream_id_236228`, `dream_id_236140`, `dream_id_236123`, `dream_id_236087`, `dream_id_236006`, and `dream_id_236005`. Their visible tails are clipped or explicitly identified as partial. Do not complete a word, guess a name, or insert `<unknown>` as if it were the missing original. Their existing preserved-excerpt notes remain in the L0/L1 ledger.
- **Other excerpts:** the `homepage_more-kissy` text and `dream_id_236177` / `dream_id_236031` profile excerpts are only what the source exposed; a terminal period does not establish that the complete original was recovered. The L2 change above does not alter that status.
- **Calendar-only draft:** `spreadsheet_5star_2022_futurama` retains its original draft and tracker provenance. Only its month and best-of-year placement are recorded; no original events are reconstructed. It was also included in the earlier [five-star review](#five-star-review).
- **No-body records:** 82 metadata-only and one title-only record cannot receive prose-level L2–L4 review. Their absence is preserved as a source limitation, not replaced with an invented `<unknown>` dream body.
- **Format and dates:** `dream_id_217674` contains intentional SCP-style redactions and blank dimensions; no dimensions are inferred. Its conflicting dates remain visible, as noted above. No date or other missing fact was restored in this batch; factual restorations require author/human review and cited evidence.

*Complete original: `recent-100-l2-l4-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="next-100-text"></a>
## 100 additional text-bearing records


**2026-12-08 · continuation of the newest-first review · archive unchanged**

### Selection and scope

Starting after the 100 records in the [previous newest-first batch](#newest-100), this review takes the first **100 additional records containing a dream body or author comment** in the site's default stored-date order. Metadata-only records were skipped. Records rated 5/5 were also skipped because they were already covered in the [five-star review](#five-star-review); this avoids counting any five-star entries as new work. No records from the previous newest-first batch are repeated.

The batch contains **71 dated and 29 undated records**, comprising 80 normalized full-text records, 11 profile excerpts as shown, six explicitly truncated excerpts, and three indexed full-text records. All 100 available bodies and all 28 nonempty author comments were read. The six clipped entries were read only as far as the recovered text goes; no continuation was invented. The normalized texts may have lost punctuation, digits, and other source details. “Full text” is their upstream status, not proof of an undamaged original.

The first selected record is `dream_id_214090` (2017-09-23). The dated portion ends with `dream_id_197625` (stored as 2012-06-22); the remaining 29 have no date and follow in the site's display order, ending at `dream_id_212831`. **The undated records are not claimed to be the most recent dreams**, and dream IDs are not used to infer dates. Some stored dates may also be estimates: notably, `dream_id_197625` says in its author comment that the date was chosen at random because the exact date was not remembered. We retain that caveat rather than treating the date as verified.

The maintainer's rules still apply: L2 grammar changes at confidence ≥0.80 may be published; L3 recasts need human judgment; L4 factual restorations need human review and cited evidence. Confidence is editorial judgment, not evidence. This is a contextual pass, not a claim that every possible issue has been found.

### L2: applied repairs

All 12 repairs are in the derived readable edition. Archive prose and metadata remain unchanged, and each edit has an individual reason and confidence in the overlay. No clipped excerpt was completed.

*The table of applied edits is preserved in the original* `next-100-text-l2-l4-review.md` *in the history ZIP.*

### L3: author follow-up and remaining question

On 2026-12-08 the author responded to the seven cases below. These **author-reviewed** changes are applied only to the readable edition; the archive remains unchanged. The melody comparison is the author's tentative clearer wording, not a recovered transcript. The earlier question about the classroom was an editorial concern, not a claim that the intended scene was wrong; the author confirmed that Mr. Rieter was surprised to see the dreamer in class.

| Record / field | Earlier passage | Applied reading / author clarification |
| --- | --- | --- |
| `dream_id_211436.content` | `As I close her eyes` | `As I close my eyes`: the dreamer closed his own eyes. |
| `dream_id_211369.content` | `with the other two looking watch` | `with the other two keeping watch`. |
| `dream_id_211337.content` | `After reading this even I want Jack McGonnell, my old youtube name in real life, and Jamie Clark, her full name, to get married, a fake screenshot I created ...` | The author supplied `After reading this, I want Jack McGonnell and Jamie Clark to get married. The former is my old YouTube name, the latter is her full name.` The replaced screenshot reference remains preserved in the archive, not the readable text. |
| `dream_id_203993.content` | `he confirms he guides me, through, and we gradually make some progress through the man` | `he confirms he guides me, and we gradually make some progress by talking with the man`; the author clarified that progress was made by talking with them. |
| `dream_id_213251.content` | `it has almost no difference to the real playing` | `it has no real difference to the real melody`; the author suggested this was probably clearer. Treated as tentative. |
| `dream_id_212838.content` | `I shrug and state it's better to be undressed than overdressed` | The stated preference is unchanged and is now quoted: `I shrug and state, "It's better to be undressed than overdressed."` |
| `dream_id_212839.content` | `Where Mr. Rieter looks surprised to see me` | `Mr. Rieter looks surprised to see me`, following the sentence locating the scene in physics class. |

**Remaining uncertainty:** `dream_id_211337.content` — the author supplied the replacement for the final passage, so the request to update it is resolved. The preceding email/acronyms and their quotation boundaries remain unclear; no transcript has been invented.

Six fields in this batch already have questions in the L0/L1 queue: `dream_id_211306.content`, `dream_id_209700.content`, `dream_id_209699.content`, `dream_id_197627.additional_author_text`, `dream_id_197625.additional_author_text`, and `dream_id_213362.content`. Their existing questions remain untouched; this report does not retire or duplicate them.

### L4: source and evidence limits

No L4 fact was restored in this batch, and no newly encountered gap was silently assigned a number. Missing values are not established by a plausible guess.

- `dream_id_212988.content`: `about less than seconds left on the clock` appears to have lost a duration. An original or author-supplied value is needed; the event being a close call does not establish the number.
- `dream_id_212851.content`: `within only seconds` may have lost a number, but the source could also have been nonspecific. Seek evidence before asserting a particular duration.
- `dream_id_211306.additional_author_text`: `I also woke up minutes earlier than intended` appears to have lost a number. This is separate from the **existing** open question on the body; neither is retired here.
- `dream_id_197627.additional_author_text`: the missing school-home time is already in the queue. The dream's title is not sufficient evidence to fill that distinct reference.
- `dream_id_213362.content`: starting coordinates are already in the queue and must not be guessed.
- `dream_id_197625.additional_author_text`: the author explicitly says the date was chosen randomly; the stored date is a provisional display key, not a recovered date. The separate “promise of amazing” question remains open.
- The six clipped source excerpts are `dream_id_214090`, `dream_id_214018`, `dream_id_213998`, `dream_id_213904`, `dream_id_213896`, and `dream_id_213868`. Their original endings remain unavailable. The 11 profile excerpts “as shown” also do not establish that a full original was recovered merely because a sentence ends cleanly.
- Existing explicit unknowns were preserved rather than filled: `[unknown number]` in `dream_id_211318`, `dream_id_209700` and `dream_id_213329`; `[unknown dream]` in the author comment for `dream_id_211306`; and `[unknown word]` in `dream_id_213322`. These refer to the locally retained source/readable passages, not to independently recovered values.
- `dream_id_203219` is deliberately written as pseudo-code; its HTML-like fragments and structure were not normalized into a different program. Quoted dialogue, lyrics, dream powers, unconfirmed names, and the author's own uncertainty were likewise preserved.

*Complete original: `next-100-text-l2-l4-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="undated-156"></a>
## 156 undated text-bearing records


**2026-12-08 · continuation · archive unchanged**

### Scope and method

After the [previous 100 additional text-bearing records](#next-100-text), this pass follows the site's default stored-date/display order and reviews the next **156 records with dream prose**, excluding the first 100 site records and the previously reviewed 5/5 records. All 156 have an available body; 30 also have author comments. All 186 available fields were read in context. Every record in this batch is **undated**, with `machulsky61_full_text_normalized` provenance. The site's tie-break ordering is a display order, **not a dating method**; no chronology is inferred from IDs.

Normalized full-text status is an upstream description, not evidence that stripped digits or damaged wording were recovered. `dream_id_208052` says its date is incorrect and that it may be a false memory; `dream_id_208049` says its time is incorrect and the author cannot tell whether it was a real memory, a false memory, or a dream. Neither is assigned a date or classified as fact. The initial entry is `dream_id_212818`; the last is `dream_id_208014`.

L2 changes at ≥0.80 confidence are eligible for publication. L3 recasts and L4 factual restorations require human review; L4 additionally requires cited evidence. These rules and the archival separation remain in effect. This contextual review does not claim that every possible issue has been caught.

### Applied L2 grammar repairs

The 17 changes below are in the derived readable edition, each with a recorded confidence and reason; the archive remains verbatim. Two affected fields also have independently unresolved source questions; those questions stay open. These changes do not reconstruct dream events, numeric values, or attributed dialogue.

*The table of applied edits is preserved in the original* `undated-156-l2-l4-review.md` *in the history ZIP.*

### L3: human-review questions (not applied)

These are possible points for clarification, not directions to make dream logic more realistic. They are distinct from the already-tracked L0/L1 questions below.

| Record | Passage or context | Question |
| --- | --- | --- |
| `dream_id_212725.content` | `After a while they allow me through, by using the excuse to listen to music` | Who uses the excuse, and how is it connected to being allowed through? Avoid assigning an actor in a recast. |
| `dream_id_212523.content` | `this is never made clear in her private parts` | Is the uncertainty about the object, its placement, or both? Preserve rather than silently relocate the qualification. |
| `dream_id_211512.content` | `a timed test in because calculus class` | Was another word or course name intended? The damaged phrase does not identify it reliably. |
| `dream_id_210670.content` | `As I try to use something more accurate, such as I then remember that is no good at combat purposes` and `I use point both hands like finger guns, and because explosions` | What action or ability was attempted, and how were the explosions caused? Both clauses are damaged; do not choose an ability or agent. |
| `dream_id_209274.content` | The reverse-autograph conversation and its shifting speaker labels. | Who says the requested dedication and each subsequent line? The exchange is hard to attribute without author guidance. |
| `dream_id_208746.content` | `the winner is <my full name>my!` | Is the suffix part of a misheard name or damaged surrounding text? Preserve the privacy marker and avoid guessing. |
| `dream_id_208219.content` | `I usually say he yi` | What did the speaker say? Do not substitute a guessed greeting in a quotation. |

**Existing queue remains open:** `dream_id_212525.content` (two questions), `dream_id_211807.content` (two), and one question each in `dream_id_211601.content`, `dream_id_210955.content`, `dream_id_210680.content`, `dream_id_210272.additional_author_text`, `dream_id_210212.content`, `dream_id_209472.content`, `dream_id_209403.content`, `dream_id_209257.content`, `dream_id_208764.content`, and `dream_id_208655.content`. That is 12 fields / 14 existing questions; they are not new answers, and no pending question was retired.

### L4: evidence and uncertainty

No L4 factual restoration was applied. The following are local source limitations or questions, not verified facts:

- `dream_id_210698.content`: the dream's rating is described as `stars` without a number. A dream-internal rating must not be guessed from this record's metadata.
- `dream_id_210071.content`: `the minute time limit`, `minute time limits`, and `the minute limit` may have lost numerical duration(s); the limits cannot be reconstructed from context.
- `dream_id_210227.additional_author_text`: the playback factor in `x speed` is not established. The letter is retained without expansion.
- `dream_id_209176.content`: buildings are `no taller than stories` with no recoverable height; the separate math values are already explicit unknowns.
- `dream_id_208651.content`: `a bit game` could have lost a numeric bit depth, or may have another intended reading. Do not supply a value.
- `dream_id_208014.content`: the answer to how many towers there are and an estimate of the number of lines are not preserved. The author may have meant to leave an estimate unspecified; no number is assumed.
- Many records already mark missing values with `<unknown ...>` or `[unknown ...]`; these markers, obscured names, missing URL characters, and ambiguous source text are retained. The provenance for these observations is the local archive and derived readable text, not an independently recovered original.
- The author explicitly flags memory uncertainty in `dream_id_208052` and `dream_id_208049`. These qualifications remain in their author comments and are not treated as verified dates or events.

*Complete original: `undated-156-l2-l4-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="undated-200"></a>
## 200 additional text-bearing records


**2026-12-08 · continuation · source archive unchanged**

### Selection and scope

This pass follows the [156-record undated review](#undated-156): after the site's initial 100 records, it skips metadata-only and 5/5 entries already reviewed, then skips the 100 additional text-bearing records and the 156 just reviewed. The next **200** eligible records were read, from `dream_id_207991` through `dream_id_203992`, in the site's default stored-date/display order. All 200 have normalized bodies; **38** also have author comments. All **238** available prose fields were read in context.

All 200 are **undated** and their status is `machulsky61_full_text_normalized`. The order of undated records is a display tie-break, not evidence of chronology. The comments on `dream_id_207952` and `dream_id_207950` explicitly say the recorded date was incorrect; neither date has been inferred. Normalized full-text status is not proof that stripped characters, figures or original formatting have been recovered. This pass does not assert that every possible issue was found.

L2 grammar repairs at confidence ≥0.80 may be published in the readable edition; L3 recasts require human review, and L4 restorations require human review plus cited evidence. The source archive stays unchanged.

### Applied L2 repairs

Each of these 11 changes is individually declared and verified in the readable overlay; no missing dream event or value is supplied. Two edited fields also carry pre-existing, unrelated L0/L1 questions, which remain open.

*The table of applied edits is preserved in the original* `undated-next-200-l2-l4-review.md` *in the history ZIP.*

### L3: questions for human review, not applied

These refer to wording, not whether an unusual dream event is plausible. The passages remain as they were before this pass.

| Record / field | Passage or context | Question |
| --- | --- | --- |
| `dream_id_207969.content` | `the owner grasps her in her arms` and `she does know I could always kill him` | Which characters do the shifting pronouns refer to? Avoid silently assigning a speaker, owner, or intended victim. |
| `dream_id_207223.content` | The description of the man testing abilities: `he noted that he tried them ... it passed all the obstacles` | Who tested the abilities, and what passed the obstacles? The subject and object relationships are unclear. |
| `dream_id_205493.content` | `calling the people, which spread to call phones throughout the entire area` | What exactly was spreading: the call, the news, or something else? A fluent rewrite could invent the mechanism. |
| `dream_id_205428.content` | Jamie is thrown against a fake wall, then `he crashed through it` | Is the person who crashes through the wall the man or someone else? Preserve the pronoun until clarified. |
| `dream_id_204653.content` | `this mint which pints up nervous energy` | What was the mint said to do to the energy? Do not replace the unusual phrase with a guessed verb. |
| `dream_id_205021.content` | DJ is described with both `she` and `he` in the opening exchange. | Were the pronouns intended to change during the dream, or is one a slip? Do not standardize them without the author. |

#### Existing L0/L1 queue in this batch

The following **18 fields / 22 questions** were already open. They remain open; the two entries with L2 changes (`207526` and `204981`) keep their separate questions. The queue itself records the exact damaged spans and reasons.

- `dream_id_207945.additional_author_text` — 1 question.
- `dream_id_207796.content` — 1 question.
- `dream_id_207687.content` — 1 question.
- `dream_id_207623.content` — 1 question.
- `dream_id_207526.content` — 2 questions.
- `dream_id_207031.content` — 1 question.
- `dream_id_206797.additional_author_text` — 2 questions.
- `dream_id_205479.content` — 1 question.
- `dream_id_205193.content` — 1 question.
- `dream_id_205069.content` — 1 question.
- `dream_id_204981.content` — 1 question.
- `dream_id_204887.content` — 1 question.
- `dream_id_204859.additional_author_text` — 1 question.
- `dream_id_204504.content` — 1 question.
- `dream_id_204479.content` — 1 question.
- `dream_id_204443.content` — 1 question.
- `dream_id_204185.content` — 1 question.
- `dream_id_204036.content` — 3 questions.

### L4: source limits and evidence

No L4 factual restoration was made in this batch. These issues are based on the local archive/readable passages, not independently recovered source material:

- `dream_id_207213.content`: the restaurant prices, coupon amount and the descriptions or values of the first and second cheap items are incomplete (`costs dollars`, `a dollar coupon`, `the first cheap thing is, while the second is`). No amounts or item identities were inferred, even though a soup and dessert appear later.
- `dream_id_205352.additional_author_text`: the force and distance calculation has multiple omitted values and units in its prose. The author's existing `[unknown number]` markers and incomplete equations remain as-is; no physics calculation is treated as a recovered source value.
- `dream_id_205294.content`: `quickly in only seconds` may have lost a numeric duration; it remains unspecified.
- `dream_id_207174.content`: the cape is said to be `approximately this color`, but a color reference beyond the text is not established here. No missing image or shade is invented.
- `dream_id_206797.additional_author_text`, `dream_id_207623.content`, `dream_id_207687.content`, `dream_id_207526.content`, and `dream_id_204036.content` already have queue questions about lost dates, floors, ratings, or times. They remain unchanged and must not be inferred from context.
- Existing explicit unknowns and the author's uncertainty, including intentionally incomplete lyrics, dates, quotations and dream endings, are preserved. `dream_id_204079` explicitly labels its proposed alternate ending an artistic spin; it is not presented as a remembered dream event.
- The comments on `dream_id_207952` and `dream_id_207950` say the dates are incorrect. Those statements remain, and no corrected dates are supplied.

*Complete original: `undated-next-200-l2-l4-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---

<a id="remaining-310"></a>
## Remaining 310 text-bearing records


**2026-12-08 · continuation · original archive unchanged**

### Scope and coverage

Following the [previous 200-record batch](#undated-200), this pass reads the final **310 eligible records with available prose**, from `dream_id_203977` through `dream_id_197621`, in the site's default stored-date/display order. The selection skips the site's initial 100 records and the 5/5 records already covered by the five-star pass, then skips the previously reviewed 100, 156 and 200 eligible text-bearing records. Some entries were individually discussed or repaired in earlier targeted work; the exclusion prevents repeating an entire broad batch, not every past interaction with an entry.

All 310 are undated, `machulsky61_full_text_normalized` records with a body; 66 also have comments. All **376 available prose fields** were read in context. For undated records the site's tie-break is a display order, **not a chronology**. The author's notes in `dream_id_197656` and `dream_id_197621` say the date is incorrect or may be incorrect; no date is supplied here. Normalized full-text status does not establish recovery of deleted details, images or original formatting.

This exhausts the selected remaining non-5/5 text-bearing records in the current archive. Across all 884 records with any prose, 17 occurred in the initial newest-100 batch, 101 further records were covered by the separate 5/5 pass, and the other 766 were covered in successive text-bearing batches (100 + 156 + 200 + 310). This is **coverage, not a claim that all source originals were recovered or that every possible issue was found**: in particular, the five-star spreadsheet reconstructions were triaged against locally retained outlines rather than verified line by line against original dreams. The 153 records without prose cannot be reviewed as text.

The maintainer's rules remain: L2 grammar repairs at confidence ≥0.80 are publishable in the readable edition, L3 recasts require human review, and L4 factual restorations require human review and evidence citation. No L3 or L4 changes are applied by this pass.

### Applied L2 repairs

All 15 changes are in the derived readable overlay, with reasons and confidence recorded. The source archive and unrelated open questions remain unchanged. `dream_id_203436.content` also has an unrelated existing proposal; its proposal text was synchronized without retiring that question. In `dream_id_199589`, an earlier declared pronoun fix's `after` span was updated to remain valid after “position” became “potion”; the earlier reason remains recorded.

*The table of applied edits is preserved in the original* `remaining-310-text-l2-l4-review.md` *in the history ZIP.*

### L3: questions for human review, not applied

These are questions about the wording, not an invitation to rationalize unusual dream events.

| Record / field | Passage or context | Question |
| --- | --- | --- |
| `dream_id_203947.content` | `the empire had been tried to overthrown with multiple rebellions, each time a different dynasty` | Who attempted the overthrow, and does “different dynasty” describe each rebellion or the empire? A recast could wrongly settle the political relationship. |
| `dream_id_203516.content` | `a hand on my stomach, as a because to my nightmare` | How did the hand relate to the nightmare? Do not assign a causal explanation without the author. |
| `dream_id_203261.content` | `though as something happens and he never does, or perhaps he does and I just can't really remember` | What is it that DJ may or may not have done? Keep the author's uncertainty and avoid filling in an action. |
| `dream_id_201846.content` | `working what I shouted in seeing his following` | What was shouted, and how did it relate to the follower? The wording is damaged. |
| `dream_id_198964.content` | The child is described as `he`, then the quote is followed by `she explains`. | Is the speaker intended to be the child or someone else? Keep the pronouns rather than choose a speaker. |
| `dream_id_197654.content` | The cartoon host's name is written `Christ`, and there is a lone `p` in mid-sentence. | Is the name intentional, and what does the mid-sentence character represent? The earlier instruction to remove isolated **trailing** `p.` markers does not establish either answer. |

The earlier separate human-review question for `dream_id_201891.content` also remains in the [first-batch report](#initial-proposals): the supplied proposal did not match the surviving source. This pass does not silently replace the dream guide's name.

#### Previously tracked L0/L1 questions

These **17 fields / 17 questions** remain in the existing queue; their exact spans and reasons are retained there. A safe change elsewhere in a field never resolves a separate source question.

- `dream_id_203977.content` — 1 question.
- `dream_id_203904.content` — 1 question.
- `dream_id_203698.additional_author_text` — 1 question.
- `dream_id_203633.content` — 1 question.
- `dream_id_203474.content` — 1 question.
- `dream_id_203436.content` — 1 question.
- `dream_id_203260.content` — 1 question.
- `dream_id_203087.content` — 1 question.
- `dream_id_202848.content` — 1 question.
- `dream_id_202554.content` — 1 question.
- `dream_id_202551.content` — 1 question.
- `dream_id_202479.content` — 1 question.
- `dream_id_198889.content` — 1 question.
- `dream_id_197727.content` — 1 question.
- `dream_id_197690.content` — 1 question.
- `dream_id_197689.additional_author_text` — 1 question.
- `dream_id_197678.additional_author_text` — 1 question.

### L4: limitations and evidence

No L4 factual restoration was applied. Evidence below is the corresponding locally retained text in [the indexed archive](../data/9spaceking-dreams-indexed.json) and its readable overlay, not an independently recovered original.

- `dream_id_203802.additional_author_text`: `why I didn't think of using in this dream` may be missing the object or name of a technique. The two numerical durations and landmark are already marked unknown; do not supply an ability or figures from context.
- `dream_id_202551.content`: `managing minutes before my alarm clock` may have lost a number; the sleep time is a separate existing queue question. Neither value is recoverable from the surviving passage.
- `dream_id_198890.content`: the estimate in `I would estimate to pieces of paper` appears to have lost one or more quantities. The printer's claim of infinite supply is dream dialogue, not proof of the estimate.
- `dream_id_198455.content`: `as about to small doors open` may have lost a number or other words; the number of doors is not established.
- `dream_id_197656.additional_author_text` says the dream date is incorrect, while `dream_id_197621.additional_author_text` says it may not be correct. Both records are undated in the current archive, and no inferred correction was added.
- The author-requested unknown grade in `dream_id_203260`, unknown age in `dream_id_200239`, and other existing `<unknown ...>` and `[unknown ...]` markers remain. `dream_id_199536` explicitly says the dream notes are confusing; its unresolved words are not expanded. The reversed writing in `dream_id_203803` is intentional and remains reversed.
- Existing questions include missing birthday, font, ranks, time and name details, and unresolved URLs. They remain in the L0/L1 queue; neither semantic plausibility nor an apparent external title is evidence of the missing value.

*Complete original: `remaining-310-text-l2-l4-review.md` in the [history ZIP](archive/l2-l4-review-history.zip).*

---
