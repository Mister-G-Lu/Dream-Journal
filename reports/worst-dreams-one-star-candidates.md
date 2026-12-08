# Which dreams are my 1/5s?

**A profile of the 16 confirmed 1/5 dreams, and 8 unrated dreams worth rating.**

Historical analysis snapshot built from `data/9spaceking-dreams-indexed.json` (1031 records
as of 2026-12-07), `data/dream-timeline.json`, `data/jimdo-lore.json`, and the *Five star dream's*
spreadsheet. Reproduce current profile counts with `python3 scripts/one_star_profile.py`.

**Dataset update (2026-12-08):** Six additional user-supplied 4/5 metadata stubs now bring the
archive to 1,037 entries and 521 rated records. The historical motif analysis below used the
original 515 scored records; the six stubs have no text and were not used in that analysis.

---

## 1. The headline

Your 1/5 tier is tiny and extremely consistent: **16 dreams out of 515 scored entries — 3.1%**.
It is not "the scariest dreams". It is **"the dreams where I had no way out and was not allowed
to win"** — the ones where your signature move failed, your body or your powers betrayed you, or
you woke up mid-fear with nothing resolved.

Which means the search should be for **frustration and defeat**, not gore. Most of the corpus is
violent; only a sliver of it traps you.

**What to do with this document:** §2 is evidence, §3 is the shortlist to rate. If you only read
one thing, read the four candidates in §3 Tier A — the first one, `dream_id_201077`, is the one I'd
put money on.

---

## 1b. You already wrote the theory of your own 1/5s

This is the most useful thing in the whole repo, and it should have been the starting point:
`data/jimdo-lore.json` → `five_star_similarities` contains **eleven factors you wrote down yourself**
explaining what separates 5/5 dreams from 1–2/5 dreams. Three of them are directly about the bottom tier:

> **Feeling of accomplishment** — *"Many 1–2 star dreams are frustrating because powers fail or tasks
> are blocked (e.g. Fish & Superheroes netting vs. OZ&SHIOM reaching skyscrapers; **Darius reveal vs.
> owning hotel 'Darius'**)."*

> **Light / dark balance** — *"Five-star dreams include bright settings to contrast darkness
> (representing hope and joy), **unlike most 1-star dreams which stay gloomy**."*

> **Importance of conversation** — *"Only 9 of 60 five-star dreams were wordless… whereas
> **just over half of 13 nightmares were wordless**."*

And the lucidity factor is quantitative: *"About 51% of 5-star dreams (38 at the time) were lucid,
vs. ~15% overall. Nearly 20% of lucid dreams become 5-stars vs. ~5% overall, **with only one lucid
nightmare**."*

So the author's own model is: **blocked goals → gloom that never lifts → no one to talk to →
no lucidity**. That is the same profile the data produced independently in §2, which is why I trust
it. It also gives a fourth practical test for candidates: *was there anyone to talk to, and did it
help?* A 1/5 is usually silent or one-sided (`197649` has no dialogue at all, just a laugh;
`203783` is you stuttering at a grandmother who won't stop).

One small reconciliation: the note says "13 nightmares" and "Fish & Superheroes" as a 1–2/5.
"Fish & Superheroes" is `197625`, **Fish & Heroes**, rated 3/5 — and the twelve `tone: nightmare`
entries in §2.4 plus the untagged ones land near 13. The author's categories are slightly fluid;
don't treat 13 or 15 as exact counts.

---

## 2. What the existing 1/5s look like

### 2.1 The hard numbers

| score | n | lucid | median length |
|---|---|---|---|
| **1/5** | **16** | **0%** | 518 chars |
| 2/5 | 128 | 9% | 462 |
| 3/5 | 233 | 13% | 817 |
| 4/5 | 81 | 22% | 1441 |
| 5/5 | 56 | 41% | 1499 |

Three things fall out of that table, and they matter more than any keyword:

1. **Not one 1/5 dream is lucid.** Lucidity is the escape hatch — when you're lucid you reroute the
   dream, so it can't end stuck. Any unrated dream that turns lucid is therefore very unlikely to be 1/5.
2. **Length doesn't matter.** Half your 1/5s are ~500 characters, but `207094` is 3,800 and
   `200396` is 1,193. A three-line nightmare can be 1/5; a long one can be 1/5.
3. **The tier is rare on purpose.** You have 128 2/5s and only 16 1/5s. 1/5 means "this crossed a
   line", not "this was unpleasant".

### 2.2 The whole 1/5 tier, by flavour

**Fear, with no exit (7):**

| record_id | dream | why it's 1/5 |
|---|---|---|
| `197656` | Absolutely Crushed | A D-battery rolls over you and a giant hand crushes you. *"One of my worst nightmares to this date… caused by putting my hand on my heart before sleep."* Still listed in your own lore as **"First nightmare, still one of worst."** |
| `197649` | Terrifying Witch | Can't reach the light switches, starts crying, a witch's laugh in the background. |
| `203783` | Granny | Grandma reprimands you; **table turn fails for the first time ever** and leaves you still in front of her. *"I was even more terrified than before"* → shocks yourself awake. |
| `202329` | — | Foggy darkness, screaming *"papa mama save me"*, dragged back by an invisible force. Family reports you were **sleepwalking and shrieking**. |
| `197686` | Terrible Computer Virus | Terrifying virus; grandma swings a ruler at it and **hits you instead**. |
| `200490` | — | Malware worms crawl over your body; *"filled with cold shiver and dread."* |
| `207950` | — | Chased by the usual bullies; a cop you beg for help **sells you out**. |

**Powers betray you (4):**

| record_id | dream | why it's 1/5 |
|---|---|---|
| `198601` | — | *"None of my powers work."* Ultimate punch doesn't scathe the leader, flight can't escape, electric pulses do nothing. You decline to go lucid and the dream fades to black. |
| `200697` | — | Telekinesis (your never-fails power) won't form; can't summon water either. |
| `203914` | — | Reverse psychology fails repeatedly, then **DJ himself is "powerless to do whatever I want him to."** |
| `200396` | — | Mah-jong aunt is unmoved by a finger-snap **and** by table turn, which "threatens to implode". |

**Small, grinding, mundane defeat (5):**

| record_id | dream | why it's 1/5 |
|---|---|---|
| `197626` | Mother Ruins Darius's Reveal | *"One of my most frustrating dreams ever — my mother ruins my revealing of myself as the crowned prince of Darius."* |
| `207094` | — | Forgotten English assignment → dread of mother's reprimand → lost in an endless school → **freezes to death in the snow**. |
| `201834` | — | Sister's hermit crab stabs her; you shout *"I told you not to have volatile hermit crabs."* |
| `203389` | — | Insects keep coming; regenerative bugs reassemble from the pieces you cut; you wake shocked. |
| `197684` | — | Bomb detonates early; you **strain to run and go insanely slowly**, waking still nervous. |

### 2.3 The author's own words (the strongest evidence in the dataset)

- `197626`: *"One of my most frustrating dreams ever."*
- `197656`: *"One of my worst nightmares to this date."*
- `203783` (the Granny dream): *"table turn didn't permanently resolve an event… I was even more
  terrified than before."*
- `205493` (rated 3/5) is your own retrospective benchmark, and it is about the Darius 1/5 by name:
  *"This dream oddly reminds me of crowned prince of darius dream with the same moon style
  receptionist desk along with a nearly achieved purpose however this was humorous compared to my
  desperation and frustration in the other dream."* **You rate by how much agency you had and how
  it felt, not by how bad the imagery was.**
- `209903` (unrated, 2017-01-05) contains a self-diagnosis worth quoting in full: *"this is very
  interesting because it is one of the very few times I give up on frustration without even
  considering [powers] or my true talent."* You are explicitly tracking the give-up threshold.

### 2.4 Your own nightmare ledger (Time.Graphics)

You already flagged 12 dreams as `tone: nightmare`. Five are the 1/5s above
(`197656`, `197686`, `197649`, `197626`, `203783`). The other seven **have no text in the dataset** —
they are the missing 1/5s:

| date | title | your description |
|---|---|---|
| 2007-12-28 | `\|0.0\|` | "Another horrible nightmare's estimated timing" |
| 2008-05-23 | Bad Cop Chase | "Estimated timing of a bad dream I had from 2008-2009" |
| 2015-02-25 | Power Loss | **"A really aggravating dream where I lose my powers"** |
| 2017-09-02 | Music and a Shocking Turn of Events | Organization leader "chickenscburger" torturing people with electricity at desks |
| 2018-02-27 | Angry Abby | **"The dream that made me feel emotionally worst (even more than nightmares)"** |
| 2018-05-03 | Future Death | Death of your future self from poison |
| 2020-10-16 | Bref and Saenihp | "One of the very few bad dreams I had in 2020" |

**"Power Loss" is the single best 1/5 candidate in the whole project** — the motif is *sapped
powers*, which is exactly the `198601` pattern, and the author already called it "really
aggravating" — the same word used for the Darius 1/5.

### 2.5 What does *not* discriminate (important)

I measured each motif against the 2/5 baseline. Several intuitions are wrong:

| motif | 1/5 | 2/5 | 5/5 | verdict |
|---|---|---|---|---|
| fear stated outright | **31%** | 4% | 7% | **strong** |
| insects / vermin | **19%** | 1% | 0% | **strong** |
| body won't obey | **13%** | 2% | 0% | **strong** |
| chased / trapped | **19%** | 4% | 5% | **strong** |
| "woke up" in the text | 25% | 14% | **29%** | **useless** — you wake from good dreams too |
| task failure / homework | 25% | 8% | **16%** | weak |
| table turn | 13% | 6% | 9% | weak |

And a plain bag-of-words classifier is worthless here: leave-one-out naive Bayes over the 515
scored rows scores **0.445 accuracy with 0/16 one-star recall** — it predicts 3/5 for everything.
**The rating is not recoverable from the text.** That is why the list below is short, read by hand,
and argued per dream rather than produced by a formula.

---

## 3. The recommendation

> **Applied, and one is now confirmed.** Seven of the eight below still carry an `inferred_rating`
> block in the dataset (see `scripts/tag_inferred_ratings.py`), and the site has a
> `◆ Inferred 1/5 (to rate)` filter plus a "review queue" sort so they can be worked through. The
> real `dreamjournal_metadata.rating` field is untouched for those seven — inferences are kept in a
> separate key so a real score can be added later without any reconciliation.
>
> **Update 2026-12-07: `201077` is rated.** The author confirmed the dream is **3/5**, not 1/5. The
> entry now carries a real `dreamjournal_metadata.rating: 3` with `rating_provenance`, the retired
> inference is preserved verbatim inside that provenance block, and the score counts as a 3/5 in the
> tables above. That is why the headline says 515 scored entries and the naive-Bayes accuracy moved
> from 0.455 to 0.445 — the model still gets it wrong, and on the confirmed score rather than a
> guess. The lesson is the point of §2.5: a 3/5 with one sarcastic moment of agency (inviting the
> machine closer, playing Jaws) reads like defeat, but the author remembers winning the tone war.

Seven still-unrated dreams, ranked by how confident I am that you'd give them 1/5. All are inside
the genuinely unrated range (record_id < 213379, the last id with a captured score) and none is
lucid.

### Tier A — rate these first

**1. `201077`** · 1,367 chars · no captured date (id position ≈ **August 2015**) · **RATED 3/5 on
2026-12-07 — the inference below was wrong**
> Powers sapped → a dictator forces you and the children to take scantron tests → you want to turn
> the tables but *"fear the consequences should my power fail"* → you befriend her, then betray her →
> she sends you down an escalator into near-boiling water to reach your trapped mother → you toss
> your lunchbox up, she ignores it and sneers *"how does it feel to be betrayed"* → you grit your
> teeth through the heat → a machine chases you and you **invite it closer** and play Jaws music.

This is the purest match in the corpus for the `198601` + `197626` pattern: powerlessness,
compelled compliance, a betrayal that rebounds on you, and the only moment of agency being a
sarcastic one. Cohesion 1. **Confidence: high (~70%).** This was the flagship candidate — and the
author scored it **3/5**, which is the clearest calibration data in the report: a dream can read as
blocked agency and still be an ordinary mid-tier entry, because the sarcastic last beat ("I invite
it to get very close and tease the subconscious to play Jaws music") is remembered as *winning*, not
as losing.

**2. `204136`** · 307 chars
> Grandmother becomes a towering Gandalf-shadow when you say something incorrect —
> *"I had made a great mistake"* — *"I am so scared I wake up, realizing that my hand was on my
> stomach again, a terrible position."*

The only unrated entry that states **both** fear and a wake-in-terror, the exact `203783` Granny
mechanism, with your own sleep-position superstition (the same one you blame in `197656`) attached.
Short, but `197649` is 246 chars. **Confidence: high (~65%).**

**3. `205583`** · 436 chars
> You meet yourself in darkness; the double looks dangerous; you table-turn — *obviously I don't
> mean to harm myself* — so it does nothing, and you *"futilely use table turn a few more times
> before finally giving up."*

Table turn failing is 1/5 evidence only when it *stays* failed (`203783`, `200396`). Here it does,
and the dream ends on "giving up" with no rescue. **Confidence: medium-high (~55%).**

**4. `213295`** · 396 chars · 2017
> You, grandpa and sister are chased by a bully **while having to mop the floors** — the chore makes
> you too slow to run — you barely escape by skipping the corners, then you try to summon Abby and
> *"the imagery is not powerful enough and she fizzles out."*

Chased-and-hobbled plus a failed summoning, with no win. The most "grinding" of the set.
**Confidence: medium (~50%).**

### Tier B — plausible, but I'd guess 2/5

**5. `207072`** · 665 chars — Chased through a building by your family; grandpa is always closer;
you hide inside a military transport, and **grandpa gets on the same ship** to keep you from
escaping. No resolution. Nearly identical in shape to `205869` below. **~45%.**

**6. `206802`** · 649 chars — Lost on a cruise, mum erupts, you snap back and then get *"entrenched
in cold sweat as I realize the powerful judge has dominated me and I had lost control."* Strong
"authority dominates me" beat, but it ends with you successfully calling the subconscious for help,
which is a partial win. **~40%.**

**7. `209292`** · 983 chars — A sentient vine blocks every attack *"nonchalantly"*, a trainer caps
your powers, and fire and water only delay people. But there's a grin and an escape, so the tone is
closer to a hard 3/5. **~35%.**

**8. `208115`** · 610 chars — You can't open your eyes; everything fuzzes to black; Jamie flashes
past and vanishes. Body-betrayal motif, but the dream ends with you blasting a temple apart with a
song, which reads as relief rather than defeat. **~35%.**

---

## 4. Deliberately not recommended

The orderings that looked strongest on keywords and then fell apart on reading — included so you
can see what I excluded and why:

- **`213868`** (2017-09-05) — *best* premise of anything unrated: trapped in a dark room with your
  sister, slimy green monsters that blend into the dark, *"we are quite scared"*, endless swarm.
  **But the record is a truncated archive excerpt** that cuts off mid-sentence. It probably is a 1/5
  and I'd rate it — I just can't confirm the ending from this data, so it's below the line.
- **`213896`** (2017-09-08) — "Unkillable" pest negates every attack *and* table turn; 22 can't throw
  him into seven nested black holes. Same truncation problem.
- **`208904`** — a genuinely brutal chase (hedge maze, arrows, ambush after ambush, "last save"
  costs your memories). But the dreamer ends **determined, swords out** — that's a 4/5 ending.
- **`205869`** — driving-test-through-thorns with *"hopeless darkness"*, thorns, a nervous spiral…
  and then you pass. The pass is what makes it 2/5.
- **`207718`** — an unbeatable metal monster kills someone over and over, *"I am powerless to stop
  it"*, and you win on the last attempt by dropping a skyscraper on it. Great dream, wrong tier.
- **`213115`** — *"something very frustrating happens… I yell out fuck this three times"*. Textbook
  frustration, but the dream content didn't survive; all you kept was the swearing. Rating it would
  be rating a memory of a memory.
- **`207322`** — English class, *"no matter what I do I keep on getting low grades… it seems
  hopeless."* Pure `207094` DNA in 210 characters. The only reason it's not on the list is that
  it's a single-scene fragment with no stakes; I'd expect 2/5.
- **`209903`** — the "one of the very few times I give up on frustration" line quoted above. The
  giving-up is about abstract art, though, and the rest of the dream is a good hotel stay and
  Saitama. 3/5.
- **`211306`, `208277`, `206518`, `212413`, `206752`, `207503`, `209489`** — either explicit
  material, or they end in a win/reversal, or the "betrayal" is something the dreamer *does* rather
  than suffers.

---

## 5. Caveats you should know before trusting any of this

1. **The captured score covers only half the journal.** `dreamjournal_metadata.rating` exists on
   514 of 1031 rows and **stops at `dream_id` 213379**. The unrated pool under that id is 283 entries;
   the 172 above it plus all 2021–2026 material (ids ≥ 216000) have **unknown**, not missing, ratings.
2. **Rating coverage collapses after mid-2016.** Only 11 of 85 entries in ids 211000–213000 carry a
   score, and **none of the 16 one-stars is above `dream_id` 207950**. So "no 1/5s in 2017+" is almost
   certainly a sampling artefact — I am not claiming your later dreams improved.
3. **The id→date axis is solid but only interpolates.** Spearman ρ = 0.97 across 242 dated rows, so
   id position is a reliable *ordering*. It is not a date: `201281` sits between 2015 rows yet is
   dated 2013, and `203850` sits between 2016 rows yet is dated 2024. The "≈ month" figures are
   linear interpolations between the two nearest *dated* ids, and the gaps get wide in 2017 (no
   dated record exists between ids 211488 and 213868). Treat them as ±months, not dates.
4. **This corrects an inference I made earlier.** I had guessed `201077` = the "Power Loss" nightmare
   because of the sapped-powers opening. The id axis rules that out: `201077` interpolates to
   **~August 2015**, while "Power Loss" is dated **2015-02-25**, which interpolates to ≈ id 199040.
   So **"Power Loss" is very likely a separate, still-missing record** — and still the best 1/5
   candidate in the project, it just isn't `201077`.
5. **Two different "unrated" numbers, on purpose.** 283 entries are unrated *and* sit below the
   last scored id (the credible pool I ranked); 370 unrated entries contain text at all, once you
   include 2021–2026 material and ids above the cutoff. Wherever I say "the unrated pool" I mean
   the 283.
6. **The sheet disagrees with the dataset.** *Five star dream's* counts **15** one-star dreams;
   the dataset has **16** rating-1 rows. The sheet is "correct as of 5/25/2020" and also carries a
   **6★ tier (10 dreams)** that doesn't exist in the dataset. If the true total is 15, one of the 16
   is a duplicate or a mis-click.
7. **2021–2026 material is outside the rated era, so I excluded it.** The 2022–2023 titled runs
   (`236140` Power Trip, `236123` Eternum Sunshine of Spotless Mind, etc.), the 2025 SCP-682 log (`217674`) and the
   three local journal dreams from 2026 are all unrated *and* post-date every captured score. Reading
   them against a 2012–2016 rating scale would be guesswork; `236140` is also a power-fantasy win,
   not a bad dream.
8. **Six nightmare titles have no text anywhere** — see §2.4. If you can recover any of them
   (Bad Cop Chase, Angry Abby, Music and a Shocking Turn…), they belong at the top of this list, and
   "Angry Abby" in particular is described as *worse than* your nightmares.
9. **The 1–5 semantics are inferred, not documented.** The sheet's ordering (1★15 → 5★78, avg 3.157)
   and the `197626`/`197656` annotations are the basis for reading 1 = worst.

---

## 6. If you want to go further

- Rate the twelve in §2.4 first — they're already classified by you as nightmares and six have no
  record at all.
- Reading order for the unrated pool, if you'd rather not trust my picks: `201077` → `204136` →
  `205583` → `213295` → `213868` (recover the full text) → `213896` (same).
- Re-run `python3 scripts/one_star_profile.py` after adding ratings; the motif table regenerates
  from whatever scores are present.
