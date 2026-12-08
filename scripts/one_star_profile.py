#!/usr/bin/env python3
"""Profile the author's 1/5 ("worst") dreams and scan unrated entries for those motifs.

Built to answer: "which dreams would I probably rate 1/5?"

Two modes:

  profile            what the 16 already-rated 1/5 entries have in common.
  --scan ID [ID...]  print the motif checklist for specific unrated record ids.

Why a checklist and not a score: a bag-of-words classifier does not work here.
Leave-one-out naive Bayes over the 515 scored rows predicts the majority class
(3/5) for essentially every entry -- accuracy 0.445 with 0/16 one-star recall --
and the "failure"/"chase" vocabularies are *more* common in 5/5 dreams than in
1/5 ones. The rating therefore is not recoverable from the text; candidates have
to be read. This script keeps the reading reproducible and auditable instead of
hiding it behind a number.

Usage:
    python3 scripts/one_star_profile.py
    python3 scripts/one_star_profile.py --scan dream_id_201077 dream_id_204136
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "9spaceking-dreams-indexed.json"

# In the scraped historical range, captured 1-5 scores stop at this ID. The
# original 515-score profile (514 scraped + dream_id_201077 confirmed 3/5) was
# extended on 2026-12-08 by six user-confirmed 4/5 metadata stubs above this ID;
# other newer entries remain unrated/unknown rather than missing a score.
LATEST_RATED_ID = 213379

# Motifs distilled by reading all 16 rating-1 records. Each is a claim about the
# 1-star set, not a predictive feature -- the numbers next to them are how many
# of the 16 contain that motif.
MOTIFS = {
    "powers fail / sapped": (
        r"powers? (have been sap|were taken)|sapped|none of my powers"
        r"|(do(es)? not|don't|didn't|cannot|can't|fail) .{0,30}(work|scathe|affect|harm)"),
    "table turn fizzles":     r"table (have )?turn|tables have turned|turn the tables",
    "chased / trapped":       r"(being )?chased|chas(e|ing) me|hunted|trapped|cannot escape|no way out",
    "body won't obey":        r"cannot move|can't move|paralys|cannot open my eyes|go(es)? insanely slowly"
                              r"|strain(ed|ing)?|too (tired|weak)",
    "fear stated outright":   r"terrif|terror|so (scared|afraid)|dread|horror|scared",
    "woke in fear":           r"wake up|woke up|shocked myself awake",
    "authority crushes":      r"reprimand|scold|lectur|punish|severe|furious|angry|glare|loom",
    "betrayed / ignored":     r"betray|traitor|ignore[sd]? (me|my)|does nothing to help|does not (help|care)",
    "humiliation":            r"humiliat|embarrass|ashamed|shame|laugh(s|ed|ing)? (at|maniacally)",
    "task failure":           r"(forgot|forgotten|late|missed|fail(ed|ing)?) .{0,25}(do|bring|hand|the|class|assignment)"
                              r"|homework|assignment|low grades|scantron|bomb|virus",
    "insects / vermin":       r"\b(worm|worms|bug|bugs|insect|insects|ant|ants|crab|crabs|hermit)\b",
    "ends unresolved":        r"\b(ends|ended|wake|woke|fades|fading)\b",
}

# Phrases that usually mean the dream redeemed itself (the dreamer wins, turns
# things around, or enjoys it). Any of these is a reason to downgrade to ~2/5.
REDEEMING = [
    (r"tables? (have )?turned|turn the tables", "uses table turn"),
    (r"\bi (win|won|defeat(ed)?|escape[d]?|survive[d]?|pass(ed)?)\b", "dreamer wins"),
    (r"sigh of relief|relieved|triumph|victorious", "relief at the end"),
    (r"\blucid\b", "lucid (0 of 16 one-stars were)"),
    (r"smil(e|ing)|grin|laugh(ing)? with|exhilarat|amusing|i found (it|this) (fun|interesting)", "enjoyed it"),
]


def num(entry) -> int | None:
    m = re.match(r"dream_id_(\d+)$", entry.get("record_id") or "")
    return int(m.group(1)) if m else None


def meta(entry) -> dict:
    return entry.get("dreamjournal_metadata") or {}


def load() -> list:
    return json.loads(DATA.read_text(encoding="utf-8"))["entries"]


def profile(entries) -> None:
    rated = [e for e in entries if meta(e).get("rating") is not None]
    dist = Counter(meta(e)["rating"] for e in rated)
    ones = [e for e in rated if meta(e)["rating"] == 1]

    print(f"rows with a captured score : {len(rated)} of {len(entries)}")
    print(f"score distribution         : {dict(sorted(dist.items()))}")
    print(f"one-star share             : {100 * len(ones) / len(rated):.1f}%"
          f"  ({len(ones)} dreams = the whole 1/5 tier)")
    print()
    print(f"{'score':>5}  {'n':>4}  {'lucid':>6}  {'median len':>10}")
    for r in sorted(dist):
        group = [e for e in rated if meta(e)["rating"] == r]
        lucid = sum(1 for e in group if meta(e).get("lucidity"))
        lens = statistics.median(len(e.get("content") or "") for e in group)
        print(f"{r:>5}  {len(group):>4}  {100 * lucid / len(group):>5.0f}%  {lens:>10.0f}")
    print()
    fives = [e for e in rated if meta(e)["rating"] == 5]
    print("Motif prevalence, measured (not a score -- the base rates matter):")
    print(f"  {'motif':24s} {'1-star':>8s} {'5-star':>8s}")
    for name, pattern in MOTIFS.items():
        in_ones = sum(1 for e in ones
                      if re.search(pattern, (e.get("content") or "").lower()))
        in_fives = sum(1 for e in fives
                       if re.search(pattern, (e.get("content") or "").lower()))
        print(f"  {name:24s} {in_ones:>4d}/16 {in_fives:>4d}/56")
    print()
    print("Emotion tags on the 16 one-stars:",
          dict(Counter(w for e in ones for w in (meta(e).get("emotions") or "").split())))
    print(f"Theme tags present on          : {sum(1 for e in ones if meta(e).get('themes'))}/16")
    print()
    print("Endings (the one thing that separates 1/5 from 2/5):")
    print("  a 1/5 dream ends stuck, caught, or waking in fear -- it is never resolved.")
    print("  a 2/5 dream is boring, mundane, or a fragment; nothing awful happens either.")


def scan(entries, ids) -> None:
    by_id = {e["record_id"]: e for e in entries}
    for rid in ids:
        entry = by_id.get(rid)
        if entry is None:
            print(f"{rid}: no such record")
            continue
        text = (entry.get("content") or "").lower()
        hits = [name for name, pattern in MOTIFS.items() if re.search(pattern, text)]
        flags = [label for pattern, label in REDEEMING if re.search(pattern, text)]
        print(f"{rid}  rating={meta(entry).get('rating')}  "
              f"date={entry.get('date')}  len={len(entry.get('content') or '')}")
        print(f"   motifs     : {', '.join(hits) or '-'}")
        print(f"   redeeming  : {', '.join(flags) or '-'}")
        print()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--scan", nargs="+", metavar="RECORD_ID",
                    help="print the motif checklist for these record ids")
    args = ap.parse_args(argv)
    entries = load()
    if args.scan:
        scan(entries, args.scan)
    else:
        profile(entries)
    return 0


if __name__ == "__main__":
    sys.exit(main())
