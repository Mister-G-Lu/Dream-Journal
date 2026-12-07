#!/usr/bin/env python3
"""Basic spell check / proofreading pass over the 9spaceking dream entries.

Scope
-----
This is a *conservative* proofreading pass over the human-readable text fields
of each entry (``content``, ``additional_author_text`` and ``title``).  It fixes
clear misspellings and a handful of obvious grammar slips.  It deliberately does
NOT undo the documented machulsky61 normalization artefacts (lowercasing,
stripped punctuation/apostrophes, removed digits, and words glued together by
upstream inline-HTML removal such as "thenew laneincredibly").  Those are
recorded upstream limitations, not author typos; see ``limitations`` and
``sources.machulsky61`` in the dataset and the README.

Proper nouns, fandom terms, character/person names (e.g. "Virsieras", "Fhanz",
"Tatjiana", "McGonnell", "Shiro", "Katara", ...) and real-world names whose
spelling is a stylistic choice are left untouched.

Usage
-----
    python3 scripts/spellcheck_entries.py            # apply in place
    python3 scripts/spellcheck_entries.py --report  # dry run, print changes
    python3 scripts/spellcheck_entries.py --output /path/to/out.json
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

DATASET = Path(__file__).resolve().parents[1] / "data" / "9spaceking-dreams-indexed.json"

# Fields that hold the entry's own prose.  ``notes`` and ``original_excerpt`` are
# provenance/meta fields and are intentionally not rewritten.
TEXT_FIELDS = ("content", "additional_author_text", "title")

# Whole-word misspellings -> correction (compared case-insensitively, the
# original capitalisation pattern is preserved).  Only unambiguous typos are
# listed; anything that is also a valid word, a name, or a documented upstream
# normalisation artefact is excluded.
WORD_FIXES: dict[str, str] = {
    # -ei- / -ie- and other vowel slips
    "recieve": "receive",
    "recieves": "receives",
    "recieved": "received",
    "recievable": "receivable",
    "seperate": "separate",
    "seperated": "separated",
    "seperately": "separately",
    "seperates": "separates",
    "decieve": "deceive",
    "receieved": "received",
    "beleive": "believe",
    "acheive": "achieve",
    "concievable": "conceivable",
    # transposed / missing / doubled letters
    "availible": "available",
    "unavailible": "unavailable",
    "musuem": "museum",
    "dinosuar": "dinosaur",
    "dinosuaris": "dinosaurs",
    "prescence": "presence",
    "presense": "presence",
    "buildling": "building",
    "occuring": "occurring",
    "occured": "occurred",
    "occurences": "occurrences",
    "oppurtunity": "opportunity",
    "oppurtune": "opportune",
    "pheonix": "phoenix",
    "pheonixes": "phoenixes",
    "suspence": "suspense",
    "suspenceful": "suspenseful",
    "adreneline": "adrenaline",
    "asain": "asian",
    "asains": "asians",
    "assitant": "assistant",
    "assitants": "assistants",
    "demolision": "demolition",
    "exhilirating": "exhilarating",
    "exhiliration": "exhilaration",
    "exhilirated": "exhilarated",
    "acopalypse": "apocalypse",
    "congradulates": "congratulates",
    "manifistation": "manifestation",
    "monacle": "monocle",
    "physcology": "psychology",
    "phsycology": "psychology",
    "psycology": "psychology",
    "synathesia": "synesthesia",
    "relevation": "revelation",
    "incoherency": "incoherence",
    "chocolatt": "chocolate",
    "subtlely": "subtly",
    "suess": "seuss",
    "abilitie": "abilities",
    "accomodate": "accommodate",
    "acordingly": "accordingly",
    "actualy": "actually",
    "aggresively": "aggressively",
    "althoug": "although",
    "amazzing": "amazing",
    "anarctica": "antarctica",
    "anomolies": "anomalies",
    "anouncing": "announcing",
    "antrhopology": "anthropology",
    "apporximately": "approximately",
    "asterik": "asterisk",
    "atonished": "astonished",
    "audiable": "audible",
    "avanlanche": "avalanche",
    "awawkening": "awakening",
    "backgorund": "background",
    "balck": "black",
    "baterries": "batteries",
    "behidn": "behind",
    "bonarparte": "bonaparte",
    "breif": "brief",
    "cardiods": "cardioids",
    "causually": "casually",
    "cautiuos": "cautious",
    "chastizing": "chastising",
    "chiense": "chinese",
    "coffe": "coffee",
    "comprehind": "comprehend",
    "convinction": "conviction",
    "couds": "clouds",
    "dampiness": "dampness",
    "determation": "determination",
    "devasted": "devastated",
    "dimentional": "dimensional",
    "dissappating": "dissipating",
    "drream": "dream",
    "eheven": "eleven",
    "electricty": "electricity",
    "eletric": "electric",
    "embarrasing": "embarrassing",
    "embarrssed": "embarrassed",
    "embelleshes": "embellishes",
    "endrenched": "entrenched",
    "enouraged": "encouraged",
    "enviroment": "environment",
    "eveywhere": "everywhere",
    "excellenet": "excellent",
    "excercise": "exercise",
    "extroadinarily": "extraordinarily",
    "extroardinary": "extraordinary",
    "fanstastical": "fantastical",
    "fense": "fence",
    "finaly": "finally",
    "finanaces": "finances",
    "geniunely": "genuinely",
    "gernerally": "generally",
    "glancy": "glance",
    "graps": "grasps",
    "griefing": "grieving",
    "guarden": "garden",
    "haitus": "hiatus",
    "hesistantly": "hesitantly",
    "hwoever": "however",
    "impolitie": "impolite",
    "impsosibly": "impossibly",
    "inferrence": "inference",
    "infomation": "information",
    "inspiriations": "inspirations",
    "intsead": "instead",
    "invisilibility": "invisibility",
    "kistening": "listening",
    "konwn": "known",
    "leprochaun": "leprechaun",
    "lifes": "lives",
    "liscence": "license",
    "longetivity": "longevity",
    "lurther": "luther",
    "manuever": "maneuver",
    "meduim": "medium",
    "menancingly": "menacingly",
    "merey": "merely",
    "metalic": "metallic",
    "minature": "miniature",
    "mischievious": "mischievous",
    "momento": "memento",
    "mosnter": "monster",
    "mself": "myself",
    "mysel": "myself",
    "mysticical": "mystical",
    "neeeded": "needed",
    "noticably": "noticeably",
    "noticible": "noticeable",
    "obssessed": "obsessed",
    "obtacle": "obstacle",
    "obtacles": "obstacles",
    "ommitted": "omitted",
    "othes": "others",
    "oympian": "olympian",
    "paralyis": "paralysis",
    "particualr": "particular",
    "particualrly": "particularly",
    "peacful": "peaceful",
    "peopel": "people",
    "persumed": "presumed",
    "plaigarizing": "plagiarizing",
    "plausable": "plausible",
    "pocahantas": "pocahontas",
    "portriats": "portraits",
    "portruding": "protruding",
    "postion": "position",
    "presumablly": "presumably",
    "problaby": "probably",
    "pullls": "pulls",
    "purposefuly": "purposefully",
    "rasberry": "raspberry",
    "recllaing": "recalling",
    "refering": "referring",
    "reminense": "reminisce",
    "remininscing": "reminiscing",
    "reocurring": "recurring",
    "repeatededly": "repeatedly",
    "repeteatedly": "repeatedly",
    "resembes": "resembles",
    "satifactory": "satisfactory",
    "screaching": "screeching",
    "scuplted": "sculpted",
    "scupture": "sculpture",
    "searche": "search",
    "shakesperean": "shakespearean",
    "shooted": "shot",
    "siginficance": "significance",
    "simialr": "similar",
    "similiar": "similar",
    "sisscors": "scissors",
    "slieght": "sleight",
    "slippering": "slippery",
    "soemthing": "something",
    "soliders": "soldiers",
    "soons": "soon",
    "studing": "studying",
    "subconsious": "subconscious",
    "subsconsious": "subconscious",
    "succeded": "succeeded",
    "succuumb": "succumb",
    "suprised": "surprised",
    "swipped": "swiped",
    "tazers": "tasers",
    "telekenisis": "telekinesis",
    "thinnking": "thinking",
    "thsi": "this",
    "tranferring": "transferring",
    "transtitions": "transitions",
    "transversing": "traversing",
    "transverssed": "traversed",
    "trhough": "through",
    "twidling": "twiddling",
    "uncertanties": "uncertainties",
    "undos": "undoes",
    "unforunately": "unfortunately",
    "uninhabilitable": "uninhabitable",
    "vehemetly": "vehemently",
    "vitrual": "virtual",
    "volitile": "volatile",
    "williing": "willing",
    "wrties": "writes",
    "zues": "zeus",
    # one-off contextual fixes
    "coun": "coin",
    "countness": "countless",
    "accousted": "escorted",
    "micky": "mickey",
    "chiptotle": "chipotle",
    "oher": "other",
    # Second pass verified via harper-py offline grammar/spelling audit
    "amont": "amount",
    "anticlimatic": "anticlimactic",
    "aready": "already",
    "catstrophy": "catastrophe",
    "compatition": "competition",
    "discresion": "discretion",
    "erronous": "erroneous",
    "essense": "essence",
    "eventualy": "eventually",
    "everthing": "everything",
    "expain": "explain",
    "extraordiarily": "extraordinarily",
    "felices": "felicis",
    "forgoed": "forwent",
    "frolicks": "frolics",
    "goggly": "googly",
    "granfather": "grandfather",
    "hankerchief": "handkerchief",
    "hermoine": "hermione",
    "horay": "hooray",
    "incformation": "information",
    "insteads": "instead",
    "linsey": "lindsey",
    "masterbating": "masturbating",
    "mellon": "melon",
    "mckallister": "mccallister",
    "nighmare": "nightmare",
    "omnious": "ominous",
    "persumably": "presumably",
    "potrayal": "portrayal",
    "rewinded": "rewound",
    "scultures": "sculptures",
    "snarkly": "snarkily",
    "striked": "struck",
    "subsconscious": "subconscious",
    "supermarker": "supermarket",
    "suppporting": "supporting",
    "suprises": "surprises",
    "tanatalizing": "tantalizing",
    "thorugh": "through",
    "vegatable": "vegetable",
    "villian": "villain",
    "wiiling": "willing",
    "yellling": "yelling",
}

# Never modify locked verbatim records (e.g. AQUARIUS user-supplied excerpt).
LOCKED_RECORDS: set[str] = {"dream_id_228521"}

# Exact phrase-level grammar fixes (case-sensitive) verified in context.
PHRASE_FIXES: list[tuple[str, str]] = [
    (
        "As the get dangerously close to the base",
        "As they get dangerously close to the base",
    ),
    ("she smile and states", "she smiles and states"),
    (
        "I and Jamie are in a very similar position",
        "Jamie and I are in a very similar position",
    ),
    ("seemingly sang by Monika", "seemingly sung by Monika"),
    (
        "unclear whether is an actual offspring",
        "unclear whether he is an actual offspring",
    ),
    (
        "an efficient machine, He explains",
        "an efficient machine, he explains",
    ),
    (
        "the two enemies power over me and some other allies",
        "the two enemies overpower me and some other allies",
    ),
    # Second pass (curated from harper-py audit; excludes AQUARIUS & reversed text)
    (
        "ignoring everyone else talking at the talking (although to be fair",
        "ignoring everyone else talking at the party (although to be fair",
    ),
    ("swipe my 10$ gift card", "swipe my $10 gift card"),
    ('"That\'ll be 20$."', '"That\'ll be $20."'),
    ("some time afte rthat i then", "some time after that i then"),
    ("thus it wouldn tlook cool in any case", "thus it wouldn't look cool in any case"),
    ("who in turned tricked her back i comments he tricked", "who in turn tricked her back i comment he tricked"),
    ("although they others won't really let me", "although the others won't really let me"),
    ("which i explains were the times", "which i explain were the times"),
    ("so that they friends may sneak past", "so that the friends may sneak past"),
    ("too intense and he ignore my question", "too intense and he ignores my question"),
    ("about my troubles and he tell me that somedays", "about my troubles and he tells me that some days"),
    ("states that she did went away", "states that she did go away"),
    ("she explained that she had saw new sides", "she explained that she had seen new sides"),
    ("against a monarch whom has a big army", "against a monarch who has a big army"),
    ("hans betrayer her afterwards", "hans betrayed her afterwards"),
    ("as if i had strank and i am in a party room", "as if i had shrunk and i am in a party room"),
    ("second degree in tae kwon doe i nod", "second degree in tae kwon do i nod"),
    ("of three vegetable as the same time", "of three vegetables at the same time"),
    ("one of the female is already baring her bras", "one of the females is already baring her bras"),
    ("looking like bruce wills and a kid", "looking like bruce willis and a kid"),
    ("everything the was fake fades into darkness", "everything that was fake fades into darkness"),
    ("there is a electronic resource", "there is an electronic resource"),
    ("fire out of a incredibly dangerous flamethrower", "fire out of an incredibly dangerous flamethrower"),
    ("while having a emotionless indeterminable face", "while having an emotionless indeterminable face"),
    ("since a out loud speaking voice gives me", "since an out loud speaking voice gives me"),
    ("wait it out in a iron enforced house", "wait it out in an iron enforced house"),
    # Accidental repeated words (verified NOT sentence boundaries)
    ("what i can deduce from the the store has it provided", "what i can deduce from the store has it provided"),
    ("views that are are quite beautiful including see weeds", "views that are quite beautiful including seaweeds"),
    ("everything around is is dark and murky", "everything around is dark and murky"),
    ("in the end he let us us switch trees", "in the end he let us switch trees"),
    ("so he let us us through and then we continue", "so he let us through and then we continue"),
    ("in the end it is revealed the the cat was destined", "in the end it is revealed the cat was destined"),
    ("who my dream guide is as she she was a girl in this dream", "who my dream guide is as she was a girl in this dream"),
    ("which confirmed that that she really is my dream guide", "which confirmed that she really is my dream guide"),
    ("what did you mean by it is is impossible", "what did you mean by it is impossible"),
    ("staircases per second then then freefall speed", "staircases per second then freefall speed"),
    ("green passenger ship with one one floor", "green passenger ship with one floor"),
]


def _match_case(source: str, replacement: str) -> str:
    """Return ``replacement`` capitalised like ``source``."""
    if source.isupper() and len(source) > 1:
        return replacement.upper()
    if source[:1].isupper():
        return replacement[:1].upper() + replacement[1:]
    return replacement.lower()


def fix_text(text: str, stats: dict[str, int]) -> str:
    def sub_word(match: re.Match[str]) -> str:
        word = match.group(0)
        key = word.lower()
        if key in WORD_FIXES:
            stats[key] = stats.get(key, 0) + 1
            return _match_case(word, WORD_FIXES[key])
        return word

    # Whole alphabetic words only (apostrophes are left alone on purpose).
    text = re.sub(r"[A-Za-z]+", sub_word, text)
    for old, new in PHRASE_FIXES:
        if old in text:
            stats[f"phrase:{old}"] = stats.get(f"phrase:{old}", 0) + text.count(old)
            text = text.replace(old, new)
    return text


def run_harper_audit(dataset: dict[str, Any]) -> None:
    """Optional offline grammar/spelling audit using harper-py (pip install harper-py).

    Normalised machulsky61 entries have punctuation stripped, so Harper's default
    long-sentence lint suppresses inner rules unless scanned in overlapping word windows.
    """
    try:
        from collections import Counter
        from harper import Linter
    except ImportError as exc:
        raise SystemExit("harper-py is not installed. Install with: pip install harper-py") from exc

    linter = Linter()
    cfg = linter.get_default_lint_config()
    for key in list(cfg):
        if any(w in key for w in ("Capitaliz", "LongSentence", "SentenceCapital", "ProperNoun", "OxfordComma", "Quotes", "Ellipsis", "Dash", "Space")):
            cfg[key] = False
    linter.set_lint_config(cfg)

    counts: Counter[str] = Counter()
    samples: list[str] = []
    for entry in dataset["entries"]:
        rid = entry.get("record_id")
        if rid in LOCKED_RECORDS or rid == "dream_id_203803":
            continue
        if entry.get("content_status") == "spreadsheet_events_draft":
            continue
        is_norm = entry.get("content_status") == "machulsky61_full_text_normalized"
        for field in TEXT_FIELDS:
            txt = entry.get(field)
            if not isinstance(txt, str) or not txt.strip():
                continue
            windows: list[tuple[int, str, bool, bool]] = []
            if is_norm:
                words = list(re.finditer(r"\S+", txt))
                for i in range(0, len(words), 20):
                    cw = words[i : i + 28]
                    if not cw:
                        break
                    windows.append((cw[0].start(), txt[cw[0].start() : cw[-1].end()], i > 0, i + 28 < len(words)))
                    if i + 28 >= len(words):
                        break
            else:
                windows.append((0, txt, False, False))
            seen: set[tuple[int, int, str]] = set()
            for offset, sub, trim_left, trim_right in windows:
                for lint in linter.lint(sub):
                    if trim_left and lint.span.start == 0:
                        continue
                    if trim_right and lint.span.end == len(sub):
                        continue
                    key = (offset + lint.span.start, offset + lint.span.end, lint.lint_kind)
                    if key in seen:
                        continue
                    seen.add(key)
                    counts[lint.lint_kind] += 1
                    if lint.lint_kind in ("Grammar", "Agreement", "Repetition") and len(samples) < 30:
                        sugg = [s.replacement_text for s in lint.suggestions[:2]]
                        samples.append(f"  [{lint.lint_kind}] {rid}.{field}: {lint.problem_text!r} -> {sugg} ({lint.message})")

    print("Harper offline audit summary by lint kind:")
    for kind, count in counts.most_common():
        print(f"  {kind}: {count}")
    if samples:
        print("\nSample Grammar / Agreement / Repetition items:")
        print("\n".join(samples))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--output", type=Path, help="Write elsewhere instead of in place")
    parser.add_argument("--report", action="store_true", help="Dry run: print changes only")
    parser.add_argument("--harper-audit", action="store_true", help="Run optional harper-py windowed audit and exit")
    args = parser.parse_args()

    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    if args.harper_audit:
        run_harper_audit(dataset)
        return

    stats: dict[str, int] = {}
    changed_entries = 0
    changes: list[str] = []

    for entry in dataset["entries"]:
        if entry.get("record_id") in LOCKED_RECORDS:
            continue
        entry_changed = False
        for field in TEXT_FIELDS:
            value = entry.get(field)
            if not isinstance(value, str):
                continue
            new_value = fix_text(value, stats)
            if new_value != value:
                entry_changed = True
                changes.append(f"{entry.get('record_id')} [{field}]")
                changes.append(f"  - {value}")
                changes.append(f"  + {new_value}")
                if not args.report:
                    entry[field] = new_value
        if entry_changed:
            changed_entries += 1

    print(f"entries changed: {changed_entries}")
    print(f"corrections applied: {sum(v for k, v in stats.items() if not k.startswith('phrase:'))}")
    print(f"phrase fixes applied: {sum(v for k, v in stats.items() if k.startswith('phrase:'))}")
    print("breakdown:")
    for key, count in sorted(stats.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {key}: {count}")

    if args.report:
        print("\n".join(changes))
        return

    out = args.output or args.dataset
    out.write_text(json.dumps(dataset, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
