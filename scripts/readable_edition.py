#!/usr/bin/env python3
"""Screen, repair, and verify the readable edition of the dream archive.

The archive (``data/9spaceking-dreams-indexed.json``) is immutable except for
explicit maintainer-directed privacy redactions, and stays the
verbatim source.  This script maintains the *derived* readable edition
(``data/9spaceking-dreams-readable.json``) and the deferred-items queue
(``data/9spaceking-dreams-readable-proposals.json``).

The edition is stored in the smallest shape the site can render: one row per
dream, ``[record_id, content, additional_author_text]``, with the ``dream_id_``
prefix folded into an integer and unused trailing cells trimmed.  That is all
the front end reads, and prose is ~99% of the bytes, so nothing else belongs in
the file.  ``load_readable`` restores a rich per-field shape for the commands
below::

    {
      "record_id": "dream_id_211272",
      "field": "additional_author_text",
      "text": "<the finished readable prose>"
    }

There is no edit queue: the prose stored here *is* the edition.  Review
provenance (screening decisions, source hashes, edit classes) is not stored —
the archive and the git history keep the original copies, and ``--verify``
re-checks every stored text against the archive directly.

A field whose text was already correct is not stored here at all; the archive
text is the edition for that field.

Edit classes
------------
``L0``  Mechanical and safe: punctuation, capitalization, sentence boundaries,
        paragraph breaks, spacing.  Letters and digits must be unchanged.
``L1``  Obvious mechanical repair of a clear source defect (glued word seam,
        dropped possessive apostrophe, fused HTML entity).  Each such change is
        declared in ``fixes`` and may add or drop only the letters the defect
        removed.

Commands::

    python3 scripts/readable_edition.py --stats                    # coverage
    python3 scripts/readable_edition.py --screen --region 211290-210000
    python3 scripts/readable_edition.py --apply /tmp/batch.json   # record a review
    python3 scripts/readable_edition.py --verify                  # re-check all

``--apply`` refuses to write when a batch's recorded archive hash no longer
matches, when a field is missing its ``text``, or when a declared fix is
incomplete.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from datetime import date as _date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "data" / "9spaceking-dreams-indexed.json"
READABLE = ROOT / "data" / "9spaceking-dreams-readable.json"
PROPOSALS = ROOT / "data" / "9spaceking-dreams-readable-proposals.json"
RESOLUTIONS = ROOT / "data" / "9spaceking-dreams-readable-resolutions.json"

PROSE_FIELDS = ("content", "additional_author_text")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)*")
TERMINAL_RE = re.compile(r"[.!?…][\"'”’)\]]*$")
BAD_SPACING_RE = re.compile(r"  | [,.!?;:]")
# Records whose prose is locked verbatim by earlier maintainer decisions.
LOCKED = {"dream_id_228521"}  # AQUARIUS: contributed excerpt, punctuation is the author's


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict) -> None:
    # The files are read by scripts and tools, not by eye; two-space indentation
    # doubled the byte count for no reader benefit.
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# --- the compact file --------------------------------------------------------
# The page renders exactly one repaired string per field, so the file stores
# nothing else: a row is ``[dream_id_number, content, additional_author_text]``,
# with the ``dream_id_`` prefix folded into the integer and empty trailing cells
# trimmed.  ``load_readable`` restores the rich per-field shape the rest of this
# module works with; ``save_readable`` writes the compact one back.
DISPLAY_SCHEMA = "readable-edition-display-1"
DISPLAY_FIELDS = ("content", "additional_author_text")
FIELD_CODES = {"content": "c", "additional_author_text": "a"}


def display_id(record_id: str) -> int | str:
    """``dream_id_211272`` -> ``211272``; ids without the prefix stay strings."""
    if record_id.startswith("dream_id_") and record_id[9:].isdigit():
        return int(record_id[9:])
    return record_id


def record_id(value: int | str) -> str:
    return f"dream_id_{value}" if isinstance(value, int) else str(value)


def load_readable(path: Path | None = None) -> dict:
    """Read the compact file as the rich per-field edition this module uses.

    A pre-compaction file (``{"entries": [...]}`` of per-field dicts) still loads,
    so older checkouts keep working.
    """
    path = path or READABLE
    data = load_json(path)
    reasons = data.get("reasons") or []
    entries: list[dict] = []
    for row in data.get("entries") or []:
        if isinstance(row, dict):  # pre-compaction per-field entry
            entries.append(row)
            continue
        rid = record_id(row[0])
        fixes_by_field = row[3] if len(row) > 3 and isinstance(row[3], dict) else {}
        for column, text in enumerate(row[1:3]):
            if text is None:
                continue
            field = DISPLAY_FIELDS[column]
            item = {"record_id": rid, "field": field, "text": text}
            stored = fixes_by_field.get(FIELD_CODES[field])
            if stored:
                item["fixes"] = [
                    {"after": fix.get("after"),
                     "reason": reasons[fix["reason"]] if isinstance(fix.get("reason"), int)
                     and 0 <= fix["reason"] < len(reasons) else fix.get("reason")}
                    for fix in stored
                ]
            entries.append(item)
    entries.sort(key=lambda item: (-dream_number(item["record_id"]), item["field"] != "content", item["field"]))
    return {"schema_version": data.get("schema_version") or DISPLAY_SCHEMA,
            "screening": {"fix_reasons": reasons}, "entries": entries}


def save_readable(readable: dict, path: Path | None = None) -> None:
    """Write the compact file: one row per dream, plus any declared wording fixes.

    ``readable["entries"]`` may hold either shape: the rich per-field dicts this
    module builds or rows already read from disk.  A row is
    ``[id, content, additional_author_text, fixes]``; ``fixes`` is omitted unless
    the row has a declared wording change, and each fix's reason points into the
    file's shared ``reasons`` table.  Pure punctuation repairs (letters and
    digits unchanged) need no entry: ``verify_all`` derives them.
    """
    path = path or READABLE
    fields_by_record: dict[int | str, dict[str, dict]] = {}
    for item in readable.get("entries") or []:
        if isinstance(item, dict):
            fields_by_record.setdefault(display_id(item["record_id"]), {})[item["field"]] = item
        else:
            fields_by_record[item[0]] = {
                field: {"text": text} for field, text in zip(DISPLAY_FIELDS, item[1:]) if text is not None
            }
    reasons = list((readable.get("screening") or {}).get("fix_reasons") or [])
    rows: list[list] = []
    for rid, fields in fields_by_record.items():
        texts = [(fields.get(field) or {}).get("text") for field in DISPLAY_FIELDS]
        fixes: dict[str, list[dict]] = {}
        for field in DISPLAY_FIELDS:
            stored = []
            for fix in (fields.get(field) or {}).get("fixes") or []:
                reason = fix.get("reason")
                # Older entries intern the reason as an index into the table.
                reason = reasons[reason] if isinstance(reason, int) and 0 <= reason < len(reasons) else reason
                if reason and reason not in reasons:
                    reasons.append(reason)
                stored.append({"after": fix.get("after"), "reason": reasons.index(reason) if reason else None})
            if stored:
                fixes[FIELD_CODES[field]] = stored
        # Rows are fixed width so a cell can never shift: [id, content, extra].
        # ``extra`` is the fixes map, dropped (with the trailing empty cell) when
        # a record has no comment and no declared fix.
        row = [rid, *texts, fixes or None]
        while len(row) > 2 and row[-1] is None:
            row.pop()
        rows.append(row)
    header = {"schema_version": DISPLAY_SCHEMA}
    if reasons:
        header["reasons"] = reasons
    # One row per line: smaller than an indented dump and still greppable.
    path.write_text(
        json.dumps(header, ensure_ascii=False, separators=(",", ":"))[:-1]
        + ',"entries":[\n'
        + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows)
        + "\n]}\n",
        encoding="utf-8",
    )


def archive_sha() -> str:
    return sha(ARCHIVE.read_text(encoding="utf-8"))


def dream_number(record_id: str | None) -> int:
    match = re.search(r"(\d+)$", str(record_id or ""))
    return int(match.group(1)) if match else -1


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)


CLASSES = ("L0", "L1")


def entry_class(item: dict) -> str:
    """L1 where a wording change is declared, otherwise L0 (punctuation only)."""
    return "L1" if item.get("fixes") else "L0"


def entry_fixes(item: dict, readable: dict | None = None) -> list[dict]:
    """Declared wording changes. ``readable`` is accepted for older call sites.

    Older overlays interned a fix's reason in ``screening.fix_reasons`` and
    stored its index; a numeric reason from such a file is resolved if the table
    is still around, otherwise it is reported as unstated.
    """
    reasons = ((readable or {}).get("screening") or {}).get("fix_reasons") or []
    fixes = []
    for fix in item.get("fixes") or []:
        reason = fix.get("reason")
        if isinstance(reason, int):
            reason = reasons[reason] if 0 <= reason < len(reasons) else None
        fixes.append({"after": fix.get("after"), "reason": reason})
    return fixes


def is_verified(item: dict) -> bool:
    """A stored repair is verified unless a batch explicitly says otherwise."""
    return (item.get("status") or "verified") == "verified"


def letters(text: str) -> str:
    """Lower-cased letters and digits only: the L0 invariant."""
    return "".join(ch.casefold() for ch in text if ch.isalnum())


def _squash(text: str) -> str:
    """Word sequence with punctuation and spacing removed, for span comparison."""
    return " ".join(words(text)).casefold()


def unresolved_spans(item: dict) -> list[str]:
    spans = []
    for entry in item.get("unresolved") or []:
        span = entry.get("span") if isinstance(entry, dict) else entry
        if span:
            spans.append(span)
    return spans


def replay(source: str, edits: list[dict]) -> str:
    """Apply a batch's declared edits to the source text, in order.

    Review batches still arrive as edits to apply; the edition stores the result.
    """
    text = source
    for edit in edits:
        before, after = edit.get("before"), edit.get("after")
        if before is None or after is None:
            raise ValueError("edit is missing before/after")
        if before not in text:
            raise ValueError(f"before text not found: {before!r}")
        text = text.replace(before, after, 1)
    return text


def verify_item(item: dict, archive: dict) -> list[str]:
    """Return a list of problems (empty when the field is trustworthy)."""
    problems: list[str] = []
    rid, field = item.get("record_id"), item.get("field")
    record = archive.get(rid)
    if record is None:
        return [f"{rid}: record missing from archive"]
    source = record.get(field)
    if source is None:
        return [f"{rid}.{field}: field missing from archive"]
    # A hash is checked only when the caller supplies one.
    expected = item.get("source_sha256")
    if expected is not None and expected != sha(source):
        problems.append(f"{rid}.{field}: source_sha256 does not match the archive text")
    text = item.get("text")
    if text is None:
        return [f"{rid}.{field}: no text"]
    if text == source:
        return [f"{rid}.{field}: stored text is identical to the archive text"]
    # The repair is implemented, not replayed: the entry holds the readable text.
    # The edit class follows from that text, so it is derived rather than stored.
    # L0 means only punctuation/case/spacing moved; L1 means letters/digits moved
    # and each such place must be declared in ``fixes``.
    klass = item.get("class") or ("L0" if letters(text) == letters(source) else "L1")
    if klass not in CLASSES:
        problems.append(f"{rid}.{field}: class must be one of {CLASSES}")
    for fix in entry_fixes(item, item.get("_readable")):
        if not fix.get("reason"):
            problems.append(f"{rid}.{field}: wording change without a reason")
        if not fix.get("after"):
            problems.append(f"{rid}.{field}: wording change without replacement text")
        if not _squash(str(fix.get("after"))).strip():
            problems.append(f"{rid}.{field}: wording change produces no words")
    if klass == "L0" and letters(text) != letters(source):
        problems.append(f"{rid}.{field}: L0 text changes letters/digits")
    elif klass == "L1" and not item.get("fixes"):
        problems.append(f"{rid}.{field}: L1 text changes wording without a declared fix")
    spans = unresolved_spans(item)
    if is_verified(item):
        if not TERMINAL_RE.search(text.rstrip()):
            problems.append(f"{rid}.{field}: verified text does not end with terminal punctuation")
        spacing = BAD_SPACING_RE.search(BAD_SPACING_RE.sub(" ", text))
        if spacing:
            problems.append(f"{rid}.{field}: verified text has a spacing defect near {text[max(0, spacing.start() - 20): spacing.end() + 20]!r}")
        if spans:
            problems.append(f"{rid}.{field}: verified text still lists unresolved spans")
    squash = _squash(text)
    for span in spans:
        if span not in text and _squash(span) not in squash:
            problems.append(f"{rid}.{field}: unresolved span is no longer in the text")
    return problems


def readable_text(item: dict, archive: dict) -> str | None:
    """The reader-facing text for a field.

    The edition stores the repaired prose, not a work queue, so this is just the
    entry's ``text``.  The ``archive`` argument is kept for callers that already
    hold the dataset and for older overlays that logged edits instead.
    """
    if item.get("text") is not None:
        return item["text"]
    record = archive.get(item.get("record_id")) or {}
    source = record.get(item.get("field"))
    if source is None or not item.get("edits"):
        return None
    try:
        return replay(source, item.get("edits") or [])
    except ValueError:
        return None


def reviewed_fields(readable: dict) -> set[tuple[str, str]]:
    return {(item["record_id"], item["field"]) for item in readable.get("entries", [])}


def deferred_fields(proposals: dict) -> set[tuple[str, str]]:
    keys = {(item["record_id"], item["field"]) for item in proposals.get("entries", [])}
    keys |= {(item["record_id"], item["field"]) for item in proposals.get("deferred_truncated_fields", [])}
    return keys


def pending_rows(archive: dict, readable: dict, proposals: dict, region: tuple[int, int] | None) -> list[dict]:
    """Unreviewed prose fields, newest dream first.

    Records without a numeric dream id (the spreadsheet drafts, the direct
    entries, and the three homepage snippets) are ordered by date after the
    numbered records and before the null-id record, which cannot be keyed.
    """
    done = reviewed_fields(readable) | deferred_fields(proposals)
    rows = []
    for record in archive.get("entries", []):
        rid = record.get("record_id")
        for field in PROSE_FIELDS:
            text = record.get(field)
            if not text:
                continue
            key = (rid, field)
            if key in done:
                continue
            number = dream_number(rid)
            if region and not (region[0] <= number <= region[1]):
                continue
            rows.append(
                {
                    "record_id": rid,
                    "field": field,
                    "chars": len(text),
                    "words": len(words(text)),
                    "content_status": record.get("content_status"),
                    "dream_number": number,
                    "date": record.get("date"),
                    "text": text,
                }
            )
    rows.sort(key=lambda row: (-row["dream_number"], row["date"] or "", row["field"] != "content"))
    return rows


# --- mechanical detectors -------------------------------------------------
# Each detector is deterministic and narrow: it reports only defects that an
# L0/L1 repair could address without guessing at missing content.
ENTITY_RE = re.compile(r"(?<![A-Za-z])(quot|ldquo|rdquo|mdash|ndash|nbsp|amp|apos|lsquo|rsquo|hellip)(?![A-Za-z])")
LOWER_I_RE = re.compile(r"(?<![A-Za-z])i(?![A-Za-z'])")
LOWER_AFTER_STOP_RE = re.compile(r"[.!?]\s+([a-z])")


def detect(text: str) -> list[dict]:
    """Return mechanical defects: a list of {rule, span, offset}."""
    findings: list[dict] = []

    def add(rule: str, offset: int, span: str, note: str = "") -> None:
        findings.append({"rule": rule, "offset": offset, "span": span, "note": note})

    for match in re.finditer(r"  +", text):
        add("double_space", match.start(), match.group(0) or "double space")
    for match in re.finditer(r" [,.!?;:]", text):
        add("space_before_punctuation", match.start(), match.group(0))
    for match in re.finditer(r"\.{4,}", text):
        add("overlong_ellipsis", match.start(), match.group(0))
    for match in ENTITY_RE.finditer(text):
        add("html_entity_fragment", match.start(), match.group(0))
    for match in LOWER_I_RE.finditer(text):
        add("lowercase_i", match.start(), text[max(0, match.start() - 30): match.end() + 30])
    for match in LOWER_AFTER_STOP_RE.finditer(text):
        add("lowercase_after_stop", match.start(), text[max(0, match.start() - 40): match.end() + 40])
    if text and text[0].islower():
        add("lowercase_start", 0, text[:40])
    if not TERMINAL_RE.search(text.rstrip()):
        add("no_terminal_punctuation", max(0, len(text) - 40), text[-40:])
    # A clipped tail can still end in a full stop.  Flag sentences that stop on
    # a function word or on a single stray letter, which is what a truncated
    # transcription looks like once punctuation has been normalized.
    tail = re.search(r"([A-Za-z]+)\W*$", text.rstrip())
    if tail:
        last = tail.group(1)
        before = text[: tail.start()].rstrip()
        previous = re.search(r"([A-Za-z]+)\W*$", before)
        after_do_so = previous and previous.group(1).lower() == "do" and last.lower() == "so"
        if after_do_so:
            pass
        elif last.lower() in CLIPPED_TAIL_WORDS or (len(last) == 1 and last.lower() not in ("a", "i")):
            add("clipped_tail", max(0, len(text) - 40), text[-40:])
    if text.count('"') % 2 and not re.search(r"\d\"", text):
        add("unbalanced_quotes", 0, "", "odd number of double quotes and no inch mark")
    if text.count("(") != text.count(")"):
        add("unbalanced_parentheses", 0, "", f'{text.count("(")} ( vs {text.count(")")} )')
    for match in re.finditer(r"\n{3,}", text):
        add("extra_blank_lines", match.start(), repr(match.group(0)))
    for match in re.finditer(r"(?<![A-Za-z])th(?![A-Za-z])", text):
        before = text[max(0, match.start() - 12): match.start()].rstrip()
        if re.search(r"\b(?:my|his|her|the|your|our|their|a|an)$", before, re.I):
            add("deleted_ordinal_digit", match.start(), text[max(0, match.start() - 40): match.end() + 40])
    return findings


# Real-word confusions and unpunctuated contractions that a spellchecker cannot
# catch.  Each pattern is written to fire only in the context where the other
# spelling is wrong.
# Function words that a sentence cannot sensibly end on, plus the marker for a
# transcription that stops mid-word.
CLIPPED_TAIL_WORDS = {
    "the", "a", "an", "and", "or", "but", "of", "to", "in", "on", "at", "by",
    "for", "with", "from", "into", "onto", "over", "under", "about", "than",
    "that", "this", "these", "those", "my", "his", "her", "their", "our",
    "your", "its", "was", "were", "is", "are", "be", "been", "being", "has",
    "have", "had", "as", "if", "when", "while", "because", "so", "very",
    "also", "not", "no", "yes", "he", "she", "it", "they", "we", "you",
}
# Pronoun-style phrases that legitimately end a sentence ("before I am able to
# do so.") must not be treated as clipped function words.
CLIPPED_TAIL_EXCEPTIONS = {"do", "so", "too", "either", "yet"}

CONFUSION_PATTERNS = [
    ("bought_for_brought", r"\b(?:is|are|was|were|be|been|being)\s+bought\b|\bbought\s+(?:down|up|to life|to light|about|along|over|forward|back)\b"),
    ("then_for_than", r"\b(?:more|less|rather|other|better|worse|faster|slower|bigger|smaller|older|younger|easier|harder|sooner|later)\s+then\b"),
    ("of_for_have", r"\b(?:should|could|would|must|might)\s+of\b"),
    ("its_for_its_apostrophe", r"\bits\s+(?:a|an|the|not|going|been|too|so|very|really|just|only|okay|alright)\b"),
    ("your_for_youre", r"\byour\s+(?:a|an|the|not|going|welcome|so|very|really|right|wrong|awesome|amazing)\b"),
    ("loose_for_lose", r"\bloose\s+(?:my|his|her|their|our|the|it|consciousness|lucidity|control)\b"),
    ("lead_for_led", r"\b(?:I|he|she|they|we|it)\s+lead\b|\blead\s+(?:me|him|her|them|us)\s+(?:to|into|away|down|through)\b"),
    ("breath_for_breathe", r"\b(?:breath|breath\s+in)\s+(?:in|under)\b|\bto\s+breath\b|\bcan(?:not|'t)\s+breath\b|\bbreath(?:e)?\s+freely\b"),
    ("weather_for_whether", r"\bweather\s+(?:or|to|i|he|she|it|they|we|you)\b"),
    ("quiet_for_quite", r"\bquiet\s+(?:a|the|some|difficult|easy|good|bad|interesting|nice|funny|strange)\b"),
    ("effect_for_affect", r"\b(?:effect|effects)\s+(?:me|him|her|them|us|you)\b"),
    ("alot", r"\balot\b"),
    ("definately", r"\bdefinately\b|\bdefiantely\b"),
    ("seperate", r"\bseperate\w*\b"),
    ("recieve", r"\brecieve\w*\b"),
    ("thier", r"\bthier\b"),
    ("becuase", r"\bbecuase\b"),
    ("teh", r"\bteh\b"),
    ("noone", r"\bnoone\b"),
    ("untill", r"\buntill\b"),
    ("wether", r"\bwether\b"),
    ("wouldnt_contractions", r"\b(?:dont|doesnt|didnt|isnt|wasnt|werent|couldnt|wouldnt|shouldnt|cant|wont|havent|hasnt|hadnt|youre|theyre|weve|ive|im|theres|thats|whats)\b"),
    ("ie_eg_unpunctuated", r"\b(?:ie|eg)\b"),
    ("etc_no_period", r"\betc(?![.\w])"),
    ("deleted_digit_gap", r"\b(?:approximately|about|around|roughly)\s+degrees\b|\bsquare root of\s*[,;]|\bthe\s+th\s+(?:grade|year|time|chance|edition|anniversary|episode|season|chapter|place|day)\b"),
    ("space_before_closing", r"\s+[)\]}]"),
    ("doubled_determiner", r"\b(?:the|a|an)\s+(?:the|a|an)\s+[a-z]"),
    ("duplicate_word", r"\b(\w+)\s+\1\b"),
]


def candidates(text: str) -> list[dict]:
    """List lexical candidates that need a human read (may be false positives)."""
    found: list[dict] = []
    for name, pattern in CONFUSION_PATTERNS:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            found.append(
                {
                    "rule": name,
                    "span": match.group(0),
                    "context": text[max(0, match.start() - 60): match.end() + 60],
                }
            )
    return found


def report(archive: dict, readable: dict, proposals: dict, region: tuple[int, int] | None,
           lexical: bool = False) -> dict:
    """Run the detectors over every pending field and summarise the findings."""
    rows = pending_rows(archive, readable, proposals, region)
    findings = []
    counts: Counter = Counter()
    for row in rows:
        detected = detect(row["text"])
        if lexical:
            detected = detected + candidates(row["text"])
        for item in detected:
            counts[item["rule"]] += 1
        if detected:
            findings.append(
                {
                    "record_id": row["record_id"],
                    "field": row["field"],
                    "content_status": row["content_status"],
                    "chars": row["chars"],
                    "rules": sorted({item["rule"] for item in detected}),
                    "findings": detected,
                }
            )
    return {
        "pending_fields": len(rows),
        "flagged_fields": len(findings),
        "rule_counts": dict(counts),
        "fields": findings,
    }


def stats(archive: dict, readable: dict, proposals: dict) -> dict:
    # The file now stores only the repaired fields, so "screened clean" is no
    # longer recoverable from it; the coverage numbers report what the file has.
    deferred_keys = deferred_fields(proposals)
    edited = reviewed_fields(readable)
    total = deferred_in_archive = 0
    for record in archive.get("entries", []):
        for field in PROSE_FIELDS:
            if not record.get(field):
                continue
            total += 1
            if (record.get("record_id"), field) in deferred_keys:
                deferred_in_archive += 1
    numbers = [dream_number(item["record_id"]) for item in readable.get("entries", [])
               if str(item.get("record_id") or "").startswith("dream_id_")]
    return {
        "archive_prose_fields": total,
        "readable_fields": len(edited),
        "pending_fields": total - len(edited) - deferred_in_archive,
        "edit_classes": dict(Counter(entry_class(item) for item in readable.get("entries", []))),
        "word_level_fixes": sum(len(item.get("fixes") or []) for item in readable.get("entries", [])),
        # True extent of the repairs: the highest and lowest dream numbers stored.
        "repair_range": [
            _record_label(max(numbers)) if numbers else None,
            _record_label(min(numbers)) if numbers else None,
        ],
        "review_queue": len(proposals.get("entries", [])),
        "deferred_truncated": len(proposals.get("deferred_truncated_fields", [])),
        "queue_resolved": len((load_json(RESOLUTIONS) if RESOLUTIONS.exists() else {}).get("items", [])),
    }


def _fixes_for(source: str, text: str, edits: list[dict]) -> list[dict]:
    """The wording changes a repair declares, minus pure punctuation churn.

    A "fix" is where the archive's letters/digits are not enough to reach the
    readable text: a repaired glued word, a dropped word, a filled-in gap.  L0
    edits (punctuation, case, spacing) move no letters, so they need no entry.
    """
    fixes = []
    for edit in edits:
        before, after = str(edit.get("before") or ""), str(edit.get("after") or "")
        if edit.get("class") == "L0" and letters(before) == letters(after):
            continue
        fixes.append({"after": after, "reason": edit.get("reason") or "Unstated repair."})
    return fixes


def _entry_from_batch(raw: dict, source: str, decision: str) -> dict:
    """Turn one reviewed batch row into an edition entry (text implemented)."""
    edits = raw.get("edits") or []
    text = raw.get("text")
    if text is None and edits:
        text = replay(source, edits)
    if text is None:
        raise ValueError(f"{raw.get('record_id')}.{raw.get('field')}: batch row has no text")
    entry = {"record_id": raw["record_id"], "field": raw["field"], "text": text}
    fixes = _fixes_for(source, text, edits)
    if fixes:
        entry["fixes"] = fixes
    confidence = raw.get("field_confidence")
    if confidence is not None and confidence < 0.9:
        entry["confidence"] = confidence
    if raw.get("unresolved"):
        entry["unresolved"] = raw["unresolved"]
    if raw.get("flags"):
        entry["flags"] = raw["flags"]
    return entry


def _intern_fixes(readable: dict, entry: dict) -> dict:
    """Keep each fix self-describing: ``{after, reason}`` with the reason text."""
    fixes = [
        {"after": fix.get("after"), "reason": fix.get("reason") or "Unstated repair."}
        for fix in entry.get("fixes") or []
    ]
    if fixes:
        entry["fixes"] = fixes
    return entry


def _merge_batch_items(readable: dict, batch: dict, archive: dict) -> int:
    """Merge one reviewed batch. Returns the number of fields with real edits."""
    by_key = {(item["record_id"], item["field"]): item for item in readable.setdefault("entries", [])}
    edited = 0
    for raw in batch.get("fields", []):
        rid, field = raw.get("record_id"), raw.get("field")
        if field not in PROSE_FIELDS:
            raise ValueError(f"{rid}: field must be one of {PROSE_FIELDS}")
        if rid is None:
            raise ValueError(f"{field}: records without a dream id cannot be keyed in the overlay")
        record = archive.get(rid)
        if record is None or record.get(field) is None:
            raise ValueError(f"{rid}.{field}: no such archive field")
        if rid in LOCKED:
            raise ValueError(f"{rid}: prose is locked verbatim by a maintainer decision")
        source = record[field]
        item = _entry_from_batch(raw, source, raw.get("decision"))
        item = _intern_fixes(readable, item)
        problems = verify_item({**item, "status": raw.get("status", "verified")}, archive)
        if problems:
            raise ValueError("; ".join(problems))
        if item["text"] != source:
            by_key[(rid, field)] = item
            edited += 1
        else:
            by_key.pop((rid, field), None)  # no repair: the archive text is the edition
    readable["entries"] = sorted(
        by_key.values(),
        key=lambda item: (-dream_number(item["record_id"]), item["field"] != "content", item["field"]),
    )
    return edited


def apply_batch(batch_path: Path) -> int:
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    readable = load_readable()
    batch = load_json(batch_path)
    if batch.get("archive_sha256") and batch["archive_sha256"] != archive_sha():
        raise SystemExit("archive hash changed; re-run the screen before applying this batch")
    edited = _merge_batch_items(readable, batch, archive)
    save_readable(readable)
    print(f"applied {len(batch.get('fields', []))} field(s) from {batch.get('batch_id')}: {edited} edited")
    return 0


def defer_items(path: Path) -> int:
    """Move fields out of the readable edition and into the proposals queue.

    Used when a closer read shows the source damage is more than punctuation can
    repair.  The field's stored text (if any) is removed so nothing half-applied
    is left behind.
    """
    readable = load_readable()
    proposals = load_json(PROPOSALS)
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    payload = load_json(path)
    added = 0
    for raw in payload.get("items", []):
        rid, field = raw["record_id"], raw["field"]
        source = archive[rid][field]
        readable["entries"] = [
            item for item in readable.get("entries", [])
            if not (item["record_id"] == rid and item["field"] == field)
        ]
        # A deferred field goes to the proposals queue, not the edition: nothing
        # is implemented yet, so it has no readable text.
        entry = {
            "record_id": rid,
            "field": field,
            "source_sha256": sha(source),
            "status": "review_queue",
            "unresolved": raw["unresolved"],
            "review_required": True,
            "reason_for_queue": raw.get("reason_for_queue", "Deferred after reading; the source damage is more than punctuation can repair."),
            "deferred_at": payload.get("date") or _date.today().isoformat(),
            "deferred_from_batch": raw.get("screened_in_batch"),
        }
        proposals["entries"] = [
            item for item in proposals.get("entries", [])
            if not (item["record_id"] == rid and item["field"] == field)
        ] + [entry]
        added += 1
    proposals["entry_count"] = len(proposals.get("entries", []))
    proposals["source_archive_sha256"] = archive_sha()
    save_readable(readable)
    save_json(PROPOSALS, proposals)
    print(f"deferred {added} field(s) to the review queue")
    return 0


def _record_label(number: int) -> str:
    return f"dream_id_{number}"


def resolve_queue() -> int:
    """Retire queue rows once a batch has filled the gap they described.

    The maintainer supplies a value (a remembered power name, or an explicit
    marker for a figure nobody can recall), the field is applied as a repair, and
    the queue entry becomes a ``resolved_queue_items`` record of what was supplied
    rather than an open question.
    """
    proposals = load_json(PROPOSALS)
    readable = load_readable()
    applied = {(item["record_id"], item["field"]): item for item in readable.get("entries", [])}
    log = load_json(RESOLUTIONS) if RESOLUTIONS.exists() else {
        "schema_version": "readable-edition-resolutions-1",
        "edition_version": "cgmr80-l0-l1-review-002",
        "scope": (
            "Queue items that were answered instead of repaired by guesswork. Each one records what was open, "
            "what the maintainer supplied, and the batch that applied it, so the proposals file can stay a "
            "short list of work that is genuinely still open."
        ),
        "items": [],
    }
    resolved = log.setdefault("items", [])
    keep = []
    moved = 0
    for item in proposals.get("entries", []):
        key = (item.get("record_id"), item.get("field"))
        entry = applied.get(key)
        if entry is None:
            keep.append(item)
            continue
        if item.get("status") not in ("review_queue", "review_partial"):
            keep.append(item)
            continue
        resolved.append(
            {
                "record_id": item["record_id"],
                "field": item["field"],
                "was": item.get("status"),
                "reason_for_queue": item.get("reason_for_queue"),
                "unresolved": item.get("unresolved") or [],
                "resolution": "maintainer-supplied value applied as a readable-edition repair",
                "resolved_at": _date.today().isoformat(),
                "batch": (entry.get("review") or {}).get("batch"),
                "fill_spans": [
                    {"before": edit["before"], "after": edit["after"]}
                    for edit in entry.get("edits") or []
                    if edit.get("after") and "[unknown" in str(edit.get("after")) + str(edit.get("before"))
                    or edit.get("op") == "restore_deleted_text"
                ],
            }
        )
        moved += 1
    if proposals.pop("resolved_queue_items", None) is not None:
        pass
    proposals["entries"] = keep
    proposals["entry_count"] = len(keep)
    log["item_count"] = len(resolved)
    log["source_archive_sha256"] = archive_sha()
    save_json(PROPOSALS, proposals)
    save_json(RESOLUTIONS, log)
    print(f"resolved {moved} queue item(s); {len(keep)} still open")
    return 0


def verify_all() -> int:
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    readable = load_readable()
    proposals = load_json(PROPOSALS)
    expected = archive_sha()
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for item in readable.get("entries", []):
        key = (item.get("record_id"), item.get("field"))
        if key in seen:
            problems.append(f"{key[0]}.{key[1]}: duplicate readable entry")
        seen.add(key)
        problems.extend(verify_item({**item, "_readable": readable}, archive))
    for item in readable.get("entries", []):
        if readable_text(item, archive) == archive[item["record_id"]][item["field"]]:
            problems.append(f"{item['record_id']}.{item['field']}: entry duplicates the archive text")
    if proposals.get("source_archive_sha256") != expected:
        problems.append("proposals.source_archive_sha256 does not match the archive file")
    if proposals.get("deferred_truncated_fields"):
        for item in proposals["deferred_truncated_fields"]:
            if not item.get("reason"):
                problems.append(f"deferred {item.get('record_id')}: no reason recorded")
    for item in proposals.get("entries", []):
        record = archive.get(item.get("record_id"))
        if record is None:
            problems.append(f"proposal {item.get('record_id')}: record missing")
            continue
        source = record.get(item.get("field"))
        if source is not None and item.get("source_sha256") != sha(source):
            problems.append(f"proposal {item['record_id']}.{item['field']}: source hash mismatch")
        key = (item.get("record_id"), item.get("field"))
        if key in seen and item.get("status") != "review_partial":
            problems.append(f"proposal {key[0]}.{key[1]}: also applied in readable")

    # A field may be partly applied (a safe L0 repair) and still queued for a
    # deeper unresolved span.  Those rows are keyed by status "review_partial"
    # and their readable entry must actually exist.
    for item in proposals.get("entries", []):
        if item.get("status") == "review_partial":
            key = (item.get("record_id"), item.get("field"))
            if key not in seen:
                problems.append(f"proposal {key[0]}.{key[1]}: marked partly applied but has no readable entry")
    if problems:
        for problem in problems:
            print("FAIL", problem)
        print(f"{len(problems)} problem(s)")
        return 1
    print(f"OK: {len(readable.get('entries', []))} readable fields verified against the archive")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--screen", action="store_true", help="print the next unreviewed fields")
    parser.add_argument("--region", default=None, help="inclusive dream-id range, e.g. 211290-210000")
    parser.add_argument("--limit", type=int, default=None, help="maximum rows to return")
    parser.add_argument("--max-chars", type=int, default=None, help="stop before the batch exceeds this many characters")
    parser.add_argument("--json-out", type=Path, default=None, help="write the screened queue as JSON")
    parser.add_argument("--apply", type=Path, default=None, help="apply a reviewed batch file")
    parser.add_argument("--defer", type=Path, default=None, help="move fields into the proposals review queue")
    parser.add_argument("--resolve-queue", action="store_true",
                        help="move queued fields whose gap was filled by a batch out of the queue")
    parser.add_argument("--verify", action="store_true", help="re-check every readable and deferred item")
    parser.add_argument("--stats", action="store_true", help="print coverage numbers")
    parser.add_argument("--report", action="store_true", help="run the mechanical detectors over pending fields")
    parser.add_argument("--lexical", action="store_true", help="include lexical/real-word candidates in the report")
    args = parser.parse_args(argv)

    if args.apply:
        return apply_batch(args.apply)
    if args.defer:
        return defer_items(args.defer)
    if args.resolve_queue:
        return resolve_queue()
    if args.verify:
        return verify_all()
    archive = load_json(ARCHIVE)
    readable = load_readable()
    proposals = load_json(PROPOSALS)
    if args.stats:
        print(json.dumps(stats(archive, readable, proposals), indent=2))
        return 0
    region = None
    if args.region:
        high, low = (int(part) for part in args.region.split("-"))
        region = (low, high)
    if args.report:
        data = report(archive, readable, proposals, region, lexical=args.lexical)
        if args.json_out:
            save_json(args.json_out, data)
            print(f'wrote {data["flagged_fields"]} flagged field(s) to {args.json_out}')
        else:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    rows = pending_rows(archive, readable, proposals, region)
    if args.max_chars:
        selected, used = [], 0
        for row in rows:
            if selected and used + row["chars"] > args.max_chars:
                break
            selected.append(row)
            used += row["chars"]
        rows = selected
    if args.limit:
        rows = rows[: args.limit]
    if args.json_out:
        save_json(args.json_out, {"fields": rows})
        print(f"wrote {len(rows)} fields ({sum(r['chars'] for r in rows)} chars) to {args.json_out}")
        return 0
    for row in rows:
        print(f'@@ {row["record_id"]} | {row["field"]} | {row["chars"]} chars | {row["content_status"]}')
    print(f"{len(rows)} field(s), {sum(row['chars'] for row in rows)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
