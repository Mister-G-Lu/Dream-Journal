#!/usr/bin/env python3
"""Apply a conservative, report-first cleanup to normalized dream prose.

Only mechanically clear spacing repairs, sentence-initial / first-person
capitalization, known proper names, final punctuation, and punctuation copied
inside exact matching runs from archived excerpts are applied. No internal
sentence boundaries are inferred when the normalized text has no evidence.

The upstream export stripped punctuation and capitalization, so this intentionally
leaves uncertain sentence breaks unresolved rather than risk changing meaning.

Usage:
    python3 scripts/proofread_entries.py --report
    python3 scripts/proofread_entries.py --report --entry dream_id_203850
    python3 scripts/proofread_entries.py --apply  # write only after reviewing
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "9spaceking-dreams-indexed.json"
SCOPE_STATUS = "machulsky61_full_text_normalized"
PROSE_FIELDS = ("content", "additional_author_text")
TEXT_FIELDS = (*PROSE_FIELDS, "title")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)*")
PUNCTUATION = set(",.!?;:…—–")
SENTENCE_TERMINALS = set(".!?…")

# Restrict case restoration to unambiguous first-person forms and known names.
PROPER_NAMES = (
    ("when the saints go marching in", "When the Saints Go Marching In"),
    ("columbia university library", "Columbia University Library"),
    ("columbia university", "Columbia University"),
    ("empire state building", "Empire State Building"),
    ("my little pony", "My Little Pony"),
    ("gravity falls", "Gravity Falls"),
    ("rainbow dash", "Rainbow Dash"),
    ("princess jasmine", "Princess Jasmine"),
    ("jimmy neutron", "Jimmy Neutron"),
    ("sel diora", "Sel Diora"),
    ("spaceking", "SpaceKing"),
    ("noteflight", "noteFlight"),
    ("facebook", "Facebook"),
    ("google", "Google"),
    ("disney", "Disney"),
    ("tiana", "Tiana"),
    ("january", "January"), ("february", "February"),
    ("april", "April"), ("june", "June"), ("july", "July"),
    ("august", "August"), ("september", "September"),
    ("october", "October"), ("november", "November"), ("december", "December"),
    ("monday", "Monday"), ("tuesday", "Tuesday"), ("wednesday", "Wednesday"),
    ("thursday", "Thursday"), ("friday", "Friday"), ("saturday", "Saturday"),
    ("sunday", "Sunday"),
    ("abby", "Abby"), ("jamie", "Jamie"), ("ellen", "Ellen"),
    ("dana", "Dana"), ("john", "John"), ("aladdin", "Aladdin"),
    ("sherlock", "Sherlock"), ("dipper", "Dipper"), ("selcarim", "Selcarim"),
    ("virsieras", "Virsieras"), ("fhanz", "Fhanz"), ("tatjiana", "Tatjiana"),
    ("mcgonnell", "McGonnell"), ("iulia", "Iulia"), ("shiro", "Shiro"), ("katara", "Katara"),
    ("shiom", "Shiom"), ("lumy", "Lumy"), ("mairita", "Mairita"),
    ("meleoron", "Meleoron"),
    ("irl", "IRL"), ("wbtb", "WBTB"), ("oobe", "OOBE"), ("mlp", "MLP"),
)


def canonical(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.casefold())


REVIEWED_SPACING_FIXES = {
    # Clear joins to a first-person I or another short, obvious word boundary.
    "airi": "air i", "alli": "all i", "badi": "bad i", "dayi": "day i",
    "fori": "for i", "heri": "her i", "himi": "him i", "ihad": "i had",
    "isee": "i see", "iseeiulia": "i see iulia", "isit": "is it", "ithe": "it he", "mindi": "mind i",
    "mutteringi": "muttering i", "noti": "not i", "offi": "off i", "selcarimi": "selcarim i",
    "themi": "them i", "thinki": "think i", "withi": "with i", "whiri": "whir i", "youi": "you i",
    # Other reviewed concatenations with unambiguous word splits in context.
    "allis": "all is", "andwhoomp": "and whoomp", "bethinking": "be thinking",
    "coolin": "cool in", "forthe": "for the", "heras": "her as", "herexcuse": "her excuse",
    "includingthe": "including the", "mcgonnelland": "mcgonnell and", "mcgonnellby": "mcgonnell by",
    "meher": "me her", "metoo": "me too", "mygod": "my god", "mytornadoandhouse": "my tornado and house",
    "aone": "a one", "narrateand": "narrate and", "narratewhen": "narrate when", "ofthe": "of the",
    "ofthis": "of this", "outhey": "out hey", "outof": "out of", "outthere": "out there",
    "outturn": "out turn", "outwith": "out with", "heroh": "her oh", "isthe": "is the",
    "iton": "it on", "itto": "it to", "meas": "me as", "mein": "me in", "nowand": "now and",
    "oneof": "one of", "selcarimthen": "selcarim then", "thebest": "the best", "theworld": "the world",
    "thatthe": "that the", "todo": "to do", "tothe": "to the", "upin": "up in",
    "withthe": "with the", "youthen": "you then",
}


def repair_spacing(text: str, record_id: str) -> tuple[str, int]:
    """Split only reviewed, high-confidence word seams left by HTML stripping."""
    fixes = 0
    for joined, separated in REVIEWED_SPACING_FIXES.items():
        text, count = re.subn(r"\b" + re.escape(joined) + r"\b", separated, text, flags=re.IGNORECASE)
        fixes += count
    if record_id == "dream_id_203850":
        text, count = re.subn(r"\bknowthe\b", "know the", text, flags=re.IGNORECASE)
        fixes += count
        text, count = re.subn(r"\bthenew\b", "the new", text, flags=re.IGNORECASE)
        fixes += count
    return re.sub(r"\s+", " ", text).strip(), fixes


def _paired_delimiters(text: str, word_matches: list[re.Match[str]]) -> dict[int, int]:
    """Pair quotes/brackets only when their mates are present in the excerpt."""
    in_word = bytearray(len(text))
    for match in word_matches:
        in_word[match.start():match.end()] = b"\x01" * (match.end() - match.start())
    pairs: dict[int, int] = {}

    for opening, closing in (("(", ")"), ("[", "]")):
        stack: list[int] = []
        for index, char in enumerate(text):
            if in_word[index]:
                continue
            if char == opening:
                stack.append(index)
            elif char == closing and stack:
                start = stack.pop()
                pairs[start] = index
                pairs[index] = start

    for quote in ('"', "'"):
        positions = [index for index, char in enumerate(text) if char == quote and not in_word[index]]
        if len(positions) % 2 == 0:
            for left, right in zip(positions[::2], positions[1::2]):
                pairs[left] = right
                pairs[right] = left

    for opening, closing in (("“", "”"), ("‘", "’")):
        stack = []
        for index, char in enumerate(text):
            if in_word[index]:
                continue
            if char == opening:
                stack.append(index)
            elif char == closing and stack:
                start = stack.pop()
                pairs[start] = index
                pairs[index] = start
    return pairs


def excerpt_punctuation(
    excerpt: str | None, body_words: list[str]
) -> tuple[dict[int, str], dict[int, str], set[int], bool]:
    """Transfer literal punctuation only between adjacent words in exact runs.

    Runs must contain at least six matching words. Snippet-edge punctuation is
    ignored. Quotes/brackets are copied only if the matching pair is entirely
    inside the same verified run.
    """
    if not excerpt:
        return {}, {}, set(), False
    source_matches = list(WORD_RE.finditer(excerpt))
    source_words = [canonical(match.group()) for match in source_matches]
    body_words_canonical = [canonical(word) for word in body_words]
    if not source_words or not body_words_canonical:
        return {}, {}, set(), False

    suffixes: dict[int, str] = {}
    prefixes: dict[int, str] = {}
    capitalize: set[int] = set()
    used = False
    pairs = _paired_delimiters(excerpt, source_matches)
    blocks = SequenceMatcher(None, source_words, body_words_canonical, autojunk=False).get_matching_blocks()
    for block in blocks:
        if block.size < 6:
            continue
        gaps: list[tuple[int, int, int]] = []
        internal_positions: set[int] = set()
        for offset in range(block.size - 1):
            current = source_matches[block.a + offset]
            following = source_matches[block.a + offset + 1]
            start, end = current.end(), following.start()
            gaps.append((offset, start, end))
            internal_positions.update(range(start, end))
        paired_inside = {
            position for position, partner in pairs.items()
            if position in internal_positions and partner in internal_positions
        }

        for offset, start, end in gaps:
            body_index = block.b + offset
            gap = excerpt[start:end]
            for relative, char in enumerate(gap):
                source_position = start + relative
                if char in PUNCTUATION:
                    suffixes[body_index] = suffixes.get(body_index, "") + char
                    used = True
                    following = source_matches[block.a + offset + 1].group()
                    if following[:1].isupper():
                        capitalize.add(body_index + 1)
                elif source_position in paired_inside:
                    partner = pairs[source_position]
                    following = source_matches[block.a + offset + 1].group()
                    if source_position < partner:
                        prefixes[body_index + 1] = prefixes.get(body_index + 1, "") + char
                    else:
                        suffixes[body_index] = suffixes.get(body_index, "") + char
                    if following[:1].isupper():
                        capitalize.add(body_index + 1)
                    used = True
    return suffixes, prefixes, capitalize, used


def apply_known_names(text: str) -> str:
    for original, preferred in PROPER_NAMES:
        text = re.sub(r"\b" + re.escape(original) + r"\b", preferred, text, flags=re.IGNORECASE)
    return text


def capitalize_token(token: str) -> str:
    if re.fullmatch(r"i(?:['’](?:m|d|ll|ve))?", token, flags=re.IGNORECASE):
        return "I" + token[1:]
    for index, char in enumerate(token):
        if char.isalpha():
            return token[:index] + char.upper() + token[index + 1:]
    return token


def _format_text(
    text: str,
    *,
    excerpt: str | None = None,
    record_id: str = "",
    field: str = "content",
) -> tuple[str, dict[str, int]]:
    stats = {"spacing_repairs": 0, "source_punctuation_marks": 0, "initial_caps": 0, "terminal_periods": 0}
    if field in PROSE_FIELDS:
        text, stats["spacing_repairs"] = repair_spacing(text, record_id)
    else:
        text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return text, stats

    matches = list(WORD_RE.finditer(text))
    words = [match.group() for match in matches]
    suffixes, prefixes, source_caps, source_used = excerpt_punctuation(excerpt, words)
    if source_used:
        stats["source_punctuation_marks"] = sum(len(marks) for marks in suffixes.values()) + sum(len(marks) for marks in prefixes.values())

    pieces: list[str] = []
    cursor = 0
    for index, match in enumerate(matches):
        pieces.append(text[cursor:match.start()])
        token = match.group()
        between_previous = text[matches[index - 1].end():match.start()] if index else ""
        prefix = prefixes.get(index, "")
        if prefix and not any(char in between_previous for char in prefix):
            pieces.append(prefix)
        should_capitalize = index == 0 or index in source_caps
        if should_capitalize:
            capitalized = capitalize_token(token)
            if capitalized != token:
                stats["initial_caps"] += 1
            token = capitalized
        elif re.fullmatch(r"i(?:['’](?:m|d|ll|ve))?", token, flags=re.IGNORECASE):
            capitalized = capitalize_token(token)
            if capitalized != token:
                stats["initial_caps"] += 1
            token = capitalized
        pieces.append(token)

        following_start = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        existing_gap = text[match.end():following_start]
        marks = suffixes.get(index, "")
        if marks and marks not in existing_gap:
            pieces.append(marks)
        cursor = match.end()
    pieces.append(text[cursor:])
    result = apply_known_names("".join(pieces))

    truncated = record_id == "dream_id_205388" and field == "additional_author_text"
    if field in PROSE_FIELDS and not truncated and not re.search(r"[.!?…](?:[\"”’'’)]*)\s*$", result):
        result = result.rstrip() + "."
        stats["terminal_periods"] = 1
    return result, stats


def format_prose(text: str, excerpt: str | None, record_id: str, field: str) -> tuple[str, dict[str, int]]:
    return _format_text(text, excerpt=excerpt if field == "content" else None, record_id=record_id, field=field)


def format_title(text: str, record_id: str) -> tuple[str, dict[str, int]]:
    # Preserve intentionally all-uppercase source titles (for example, OZ&SHIOM).
    # Other titles get only the conservative first-word/known-name formatting below;
    # no terminal mark is added.
    if text.isupper():
        return text, {
            "spacing_repairs": 0,
            "source_punctuation_marks": 0,
            "initial_caps": 0,
            "terminal_periods": 0,
        }
    return _format_text(text, record_id=record_id, field="title")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--report", action="store_true", help="preview changes without writing (default)")
    parser.add_argument("--apply", action="store_true", help="write the reviewed conservative edits")
    parser.add_argument("--entry", action="append", default=[], help="limit preview to this record ID (repeatable)")
    parser.add_argument("--limit", type=int, default=25, help="maximum field changes printed in report mode")
    args = parser.parse_args()
    if args.report and args.apply:
        parser.error("choose either --report or --apply, not both")
    if args.entry and not (args.report or not args.apply):
        parser.error("--entry is only available in report mode")

    report_only = args.report or not args.apply
    data: dict = json.loads(args.dataset.read_text(encoding="utf-8"))
    if data.get("punctuation_restoration") and not report_only:
        print("Punctuation restoration is already recorded in the dataset; no changes made.")
        return 0

    changes: list[tuple[str, str, str, str]] = []
    excerpt_records: set[str] = set()
    totals: Counter[str] = Counter()
    titles_checked = 0
    for entry in data.get("entries", []):
        if entry.get("content_status") != SCOPE_STATUS:
            continue
        record_id = entry.get("record_id", "")
        if args.entry and record_id not in args.entry:
            continue
        for field in TEXT_FIELDS:
            before = entry.get(field)
            if not isinstance(before, str) or not before.strip():
                continue
            if field == "title":
                titles_checked += 1
                after, stats = format_title(before, record_id)
            else:
                excerpt = entry.get("original_excerpt") if field == "content" else None
                after, stats = format_prose(before, excerpt, record_id, field)
                if stats["source_punctuation_marks"]:
                    excerpt_records.add(record_id)
            totals.update(stats)
            if after != before:
                changes.append((record_id, field, before, after))
                entry[field] = after

    if report_only:
        if changes:
            print(f"Would edit {len({row[0] for row in changes})} entries across {len(changes)} fields; {len(excerpt_records)} archived excerpts provide internal punctuation.")
            print(f"Titles checked: {titles_checked}; spacing repairs: {totals['spacing_repairs']}; source punctuation marks: {totals['source_punctuation_marks']}; terminal periods: {totals['terminal_periods']}.")
            for record_id, field, before, after in changes[:max(0, args.limit)]:
                print(f"\n{record_id} · {field}\n- {before}\n+ {after}")
            if len(changes) > max(0, args.limit):
                print(f"\n… {len(changes) - max(0, args.limit)} more field changes; use --entry ID to inspect one record")
        else:
            print(f"No changes for the selected records. Titles checked: {titles_checked}.")
        return 0

    if not changes:
        print("No normalized prose needed the conservative cleanup.")
        return 0

    data["punctuation_restoration"] = {
        "applied_at": date.today().isoformat(),
        "script": "scripts/proofread_entries.py",
        "scope": list(TEXT_FIELDS),
        "status_filter": SCOPE_STATUS,
        "entries_changed": len({row[0] for row in changes}),
        "fields_changed": len(changes),
        "fields": dict(Counter(row[1] for row in changes)),
        "titles_checked": titles_checked,
        "archived_excerpt_records_with_internal_punctuation": len(excerpt_records),
        "spacing_repairs": totals["spacing_repairs"],
        "source_punctuation_marks": totals["source_punctuation_marks"],
        "terminal_periods_added": totals["terminal_periods"],
        "approach": "Conservative cleanup: split only reviewed mechanically joined words; capitalize field starts, first-person I, and a short known-name list; add final periods to complete prose fields; transfer literal punctuation only between adjacent words in exact matching runs of six or more words in saved excerpts. No internal sentence boundaries are otherwise inferred.",
        "limitations": [
            "Most upstream punctuation and capitalization was irretrievably stripped; uncertain internal sentence breaks, commas, and dialogue formatting remain unrestored.",
            "Archived excerpts can be partial. Punctuation at excerpt edges and capitalization inferred from snippet position are ignored; only literal marks inside verified matching runs are copied.",
            "Spacing repairs come from a manually reviewed allowlist of fused words (including 'youi', 'fori', 'isee(iulia)', 'withthe', and 'mutteringi') plus the source-confirmed 'knowthe'/'thenew' seams in dream_id_203850; other ambiguous joins are left alone.",
            "dream_id_205388 additional_author_text was truncated upstream and receives no inferred terminal period.",
            "Titles are preserved from intact indexed sources; only clear first-word/known-name capitalization is eligible, and no terminal punctuation is added.",
        ],
    }
    args.dataset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Applied conservative cleanup to {len({row[0] for row in changes})} entries across {len(changes)} fields; {len(excerpt_records)} used internal excerpt punctuation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
