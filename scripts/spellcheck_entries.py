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
}

# Exact phrase-level grammar fixes (case-sensitive) for the small number of
# readable (non-normalized) entries with obvious grammatical slips.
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


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--output", type=Path, help="Write elsewhere instead of in place")
    parser.add_argument("--report", action="store_true", help="Dry run: print changes only")
    args = parser.parse_args()

    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    stats: dict[str, int] = {}
    changed_entries = 0
    changes: list[str] = []

    for entry in dataset["entries"]:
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
