#!/usr/bin/env python3
"""Record the agent's *inferred* 1/5 ratings on the shortlisted unrated dreams.

These are NOT Dream Journal scores. `dreamjournal_metadata.rating` is the only
field that carries a real score from the author's site, and it is left untouched
here. Every rating written by this script lands in a separate top-level key:

    "inferred_rating": {
      "value": 1,
      "confidence": "high" | "medium" | "low",
      "by": "agent-review",
      "date": "2026-12-07",
      "basis": "one-line reason, referring to the 1/5 profile",
      "evidence": "scripts/one_star_profile.py --scan <record_id>"
    }

so the static site can show "inferred 1/5" as its own badge, filter and sort,
distinct from the author's confirmed scores and the 5/5 tracker.

Idempotent: re-running rewrites identical values. `--clear` removes the block
from every entry (useful when the author replaces an inference with a real
score).

Usage:
    python3 scripts/tag_inferred_ratings.py            # apply
    python3 scripts/tag_inferred_ratings.py --report    # dry run
    python3 scripts/tag_inferred_ratings.py --clear     # remove all inferences
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "9spaceking-dreams-indexed.json"

WHEN = "2026-12-07"
BY = "agent-review"

# record_id -> (value, confidence, basis)
#
# dream_id_201077 is deliberately absent: the author confirmed it is 3/5 in
# conversation on 2026-12-07, so it carries a real dreamjournal_metadata.rating
# and rating_provenance instead. Re-adding it would be skipped anyway (this
# script refuses to shadow a real score), but leaving it out keeps the
# shortlist honest.
INFERRED: dict[str, tuple[int, str, str]] = {
    # --- Tier A: the shortlist from reports/worst-dreams-one-star-candidates.md ---
    "dream_id_204136": (
        1, "high",
        "Grandmother becomes a Gandalf-shadow and the dreamer states 'I am so scared I wake up' — "
        "the only unrated entry with both an authority-crush and a wake-in-terror, the 203783 "
        "Granny mechanism.",
    ),
    "dream_id_205583": (
        1, "medium",
        "A hostile double; table turn does nothing, repeats 'futilely' and ends 'giving up'. Table "
        "turn failing without resolution is 1/5 evidence (203783, 200396).",
    ),
    "dream_id_213295": (
        1, "medium",
        "Chased by a bully while slowed by enforced mopping — barely escapes — then Abby fails to "
        "summon at all ('fizzles out'). Ends on failure, like 203914 (DJ powerless).",
    ),
    # --- Tier B: plausible but likely 2/5; recorded at lower confidence ---
    "dream_id_207072": (
        1, "low",
        "Chased through a building by family; grandpa joins the escape ship to keep the dreamer "
        "from leaving. No resolution, but the dreamer keeps agency.",
    ),
    "dream_id_206802": (
        1, "low",
        "'The powerful judge has dominated me and I had lost control' — strong authority defeat, "
        "but ends with the subconscious successfully called for help (a partial win).",
    ),
    "dream_id_209292": (
        1, "low",
        "A sentient vine and a capped-power trainer block every attack; fire and water only delay. "
        "There is a grin and an escape, so the tone is closer to a hard 3/5.",
    ),
    "dream_id_208115": (
        1, "low",
        "Cannot open my eyes; the scene fuzzes into blackness; Jamie vanishes. Body-betrayal motif, "
        "but the dream ends with a victorious song blast.",
    ),
}


def meta(entry: dict) -> dict:
    return entry.get("dreamjournal_metadata") or {}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--report", action="store_true", help="dry run: list changes, write nothing")
    ap.add_argument("--clear", action="store_true", help="remove inferred_rating from every entry")
    args = ap.parse_args(argv)

    dataset = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    entries = dataset["entries"]
    by_id = {e.get("record_id"): e for e in entries}

    changed = 0

    if args.clear:
        for entry in entries:
            if "inferred_rating" in entry:
                del entry["inferred_rating"]
                changed += 1
        print(f"{'would remove' if args.report else 'removed'} inferred_rating from {changed} entries")
        if not args.report and changed:
            DATA_PATH.write_text(
                json.dumps(dataset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        return 0

    missing = sorted(set(INFERRED) - set(by_id))
    if missing:
        print("ERROR: record ids not in the dataset: " + ", ".join(missing), file=sys.stderr)
        return 1

    for rid, (value, confidence, basis) in INFERRED.items():
        entry = by_id[rid]
        existing = meta(entry).get("rating")
        if existing is not None:
            # Never shadow a real score; the author's rating always wins.
            print(f"skip {rid}: already has a real Dream Journal score of {existing}/5")
            continue
        block = {
            "value": value,
            "confidence": confidence,
            "by": BY,
            "date": WHEN,
            "basis": basis,
            "evidence": f"python3 scripts/one_star_profile.py --scan {rid}",
        }
        if entry.get("inferred_rating") != block:
            entry["inferred_rating"] = block
            changed += 1
        print(f"{rid:26s} {value}/5  {confidence:6s}  {basis[:70]}…")

    if not args.report and changed:
        DATA_PATH.write_text(
            json.dumps(dataset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print()
    print(f"{'would update' if args.report else 'updated'} {changed} entries "
          f"({len(INFERRED)} shortlisted, {len(INFERRED) - changed} already current)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
