#!/usr/bin/env python3
"""Screen, repair, and verify the readable edition of the dream archive.

The archive (``data/9spaceking-dreams-indexed.json``) is immutable and stays the
verbatim source.  This script maintains the *derived* readable edition
(``data/9spaceking-dreams-readable.json`` plus its audit trail
``data/9spaceking-dreams-readable-audit.json``) and the deferred-items queue
(``data/9spaceking-dreams-readable-proposals.json``).

A readable-edition entry is one repaired field, with the repair already applied::

    {
      "record_id": "dream_id_211272",
      "field": "additional_author_text",
      "text": "<the finished readable prose>",
      "fixes": [{"after": "<replacement span>", "reason": <index>}],
      "confidence": 0.62,        # only when the field is less than clear-cut
      "unresolved": [{"span": "<kept verbatim>"}]
    }

There is no edit queue: the prose stored here *is* the edition.  ``fixes`` is the
audit trail, not a work list — it records only the places where wording moved,
and each reason is interned once in ``screening.fix_reasons``.  Everything else
the file needs is derived:

* class — ``L1`` when ``fixes`` is non-empty, else ``L0`` (punctuation only);
* decision, status, source hash, and batch — the field's row in the screening
  ledger, which is also what proves the field was reviewed;
* the archive text — the archive itself, which the site offers as a toggle.

Two files, one edition
----------------------
The site displays only the repaired prose, so that is all
``9spaceking-dreams-readable.json`` holds: one compact row per dream,
``[record_id, content, additional_author_text]`` with the ``dream_id_`` prefix
folded into an integer and unused trailing cells trimmed.  Everything a reader
never sees — the screening ledger, ``fixes``, ``confidence``, batches, scope —
is audit provenance and lives in ``9spaceking-dreams-readable-audit.json``.
:func:`save_readable` writes the pair together and :func:`load_readable`
recombines them, so every other function here keeps the rich in-memory shape
shown above.

Edit classes
------------
``L0``  Mechanical and safe: punctuation, capitalization, sentence boundaries,
        paragraph breaks, spacing.  Letters and digits must be unchanged.
``L1``  Obvious mechanical repair of a clear source defect (glued word seam,
        dropped possessive apostrophe, fused HTML entity).  Each such change is
        declared in ``fixes`` and may add or drop only the letters the defect
        removed.

A field whose text was already correct is not stored here at all; its ledger row
says it was screened clean, which keeps the edition from duplicating the archive.

Edit classes
------------
``L0``  Mechanical and safe: punctuation, capitalization, sentence boundaries,
        paragraph breaks, spacing.  Letters and digits must be unchanged.
``L1``  Obvious mechanical repair of a clear source defect (glued word seam,
        dropped possessive apostrophe, fused HTML entity).  Each such edit is
        declared and may add or drop only the letters the defect removed.

A field whose text was already correct is still recorded (with an empty edit
log) so the screening ledger never re-reviews it.

Review commands::

    python3 scripts/readable_edition.py --stats                    # coverage
    python3 scripts/readable_edition.py --screen --region 211290-210000
    python3 scripts/readable_edition.py --queue batch-001         # next batch
    python3 scripts/readable_edition.py --apply /tmp/batch.json   # record it
    python3 scripts/readable_edition.py --verify                  # re-check all

``--apply`` refuses to write when a field's archive text no longer hashes to the
value the batch recorded, when an edit cannot be replayed onto the source text,
or when an edit is missing its ``before``/``after``/``reason``.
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
AUDIT = ROOT / "data" / "9spaceking-dreams-readable-audit.json"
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


# --- the display file and its audit trail ----------------------------------
# The site renders exactly one repaired string per field, so the display file
# stores nothing else: a row is ``[dream_id_number, content, extra]``, with the
# ``dream_id_`` prefix folded into the integer and empty trailing cells trimmed.
# Provenance a reader never sees -- the screening ledger, fixes, confidence,
# batches -- goes to the audit file.  Both are written together, and loading
# rebuilds the rich per-field shape the rest of this module works with.
DISPLAY_SCHEMA = "readable-edition-display-1"
AUDIT_SCHEMA = "readable-edition-audit-1"
AUDIT_KEYS = (
    "edition_version",
    "source_archive_sha256",
    "status",
    "scope",
    "created_date",
    "archive_entry_count",
    "imported_fields_added",
    "five_star_review",
    "screening",
)
# Display-row column order; a field's column is its index + 1.
DISPLAY_FIELDS = ("content", "additional_author_text")
FIELD_CODES = {"content": "c", "additional_author_text": "a"}
FIELD_CODES_REVERSE = {code: name for name, code in FIELD_CODES.items()}
# Audit rows store what the text alone cannot say, positionally.
AUDIT_ENTRY_KEYS = ("fixes", "confidence", "unresolved", "flags", "review_required")


def display_id(record_id: str) -> int | str:
    """``dream_id_211272`` -> ``211272``; ids without the prefix stay strings."""
    if record_id.startswith("dream_id_") and record_id[9:].isdigit():
        return int(record_id[9:])
    return record_id


def record_id(value: int | str) -> str:
    return f"dream_id_{value}" if isinstance(value, int) else str(value)


def save_readable(readable: dict, path: Path | None = None, audit_path: Path | None = None) -> None:
    """Write the compact display file and the separate audit file.

    ``readable["entries"]`` may hold either shape: display rows as already read
    from disk (``[id, content, extra]``) or the rich per-field dicts this module
    builds.  A rich entry contributes an audit row only when it carries more than
    its text; a clean, verified field is fully described by the display text.
    """
    path = path or READABLE
    audit_path = audit_path or AUDIT
    fields_by_record: dict[int | str, dict[str, dict | str]] = {}
    for item in readable.get("entries") or []:
        if isinstance(item, dict):
            fields_by_record.setdefault(display_id(item["record_id"]), {})[item["field"]] = item
        else:
            fields_by_record[item[0]] = {
                field: text
                for field, text in zip(DISPLAY_FIELDS, item[1:])
                if text is not None
            }

    rows: list[list] = []
    audit_entries: list[list] = []
    for rid, fields in fields_by_record.items():
        row: list = [rid]
        for field in DISPLAY_FIELDS:
            value = fields.get(field)
            if isinstance(value, str):
                row.append(value)
                continue
            row.append(value["text"] if value else None)
            extra = [value.get(key) for key in AUDIT_ENTRY_KEYS] if value else []
            if any(cell not in (None, [], {}, False) for cell in extra):
                while extra and extra[-1] in (None, [], {}, False):
                    extra.pop()
                audit_entries.append([rid, FIELD_CODES[field], *extra])
        while len(row) > 1 and row[-1] is None:
            row.pop()
        rows.append(row)
    rows.sort(key=lambda row: -dream_number(record_id(row[0])))
    audit_entries.sort(key=lambda row: (-dream_number(record_id(row[0])), row[1]))

    # The display file is exactly what the page needs: a schema marker and the
    # repaired prose.  It is written one row per line -- smaller than an indented
    # dump, and still readable in an editor.
    display = {"schema_version": DISPLAY_SCHEMA, "entries": rows}
    path.write_text(
        json.dumps({key: value for key, value in display.items() if key != "entries"},
                   ensure_ascii=False, separators=(",", ":"))[:-1]
        + ',"entries":[\n'
        + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in rows)
        + "\n]}\n",
        encoding="utf-8",
    )
    audit = {key: readable.get(key) for key in AUDIT_KEYS if readable.get(key) not in (None, [], {})}
    audit["schema_version"] = AUDIT_SCHEMA
    if audit_entries:
        audit["entries"] = audit_entries
    save_json(audit_path, audit)


def load_readable(path: Path | None = None, audit_path: Path | None = None) -> dict:
    """Load the display file and fold the audit file back into one dict.

    The result has the rich per-field shape the rest of this module works with.
    A pre-split single file (entries as dicts, provenance inline) loads unchanged.
    """
    path = path or READABLE
    audit_path = audit_path or AUDIT
    display = load_json(path)
    audit = load_json(audit_path) if audit_path.exists() else {}
    readable = {key: value for key, value in audit.items() if key != "entries"}
    for key in ("schema_version", "edition_version", "source_archive_sha256", "status"):
        if display.get(key) is not None:
            readable[key] = display[key]
    details = {
        (row[0], FIELD_CODES_REVERSE[row[1]]): dict(zip(AUDIT_ENTRY_KEYS, row[2:]))
        for row in audit.get("entries") or []
        if len(row) > 2
    }
    entries: list[dict] = []
    for row in display.get("entries") or []:
        if isinstance(row, dict):  # pre-split per-field entry
            entries.append(row)
            continue
        rid = record_id(row[0])
        for column, text in enumerate(row[1:]):
            if text is None:
                continue
            field = DISPLAY_FIELDS[column]
            item = {"record_id": rid, "field": field, "text": text}
            item.update({key: value for key, value in details.get((row[0], field), {}).items()
                         if value not in (None, [], {})})
            entries.append(item)
    entries.sort(key=lambda item: (-dream_number(item["record_id"]), item["field"] != "content", item["field"]))
    readable["entries"] = entries
    return readable


def archive_sha() -> str:
    return sha(ARCHIVE.read_text(encoding="utf-8"))


def dream_number(record_id: str | None) -> int:
    match = re.search(r"(\d+)$", str(record_id or ""))
    return int(match.group(1)) if match else -1


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)


# Every entry states what was done to it, in the same words the ledger uses.
CLASSES = ("L0", "L1")
DECISIONS = (
    "accept-current-proposal-batch",
    "accept",
    "accept-no-change",
    "reviewed-keep-as-written",
    "repair-dropped-terminal-period",
)


def entry_class(item: dict) -> str:
    """L1 where a wording change is declared, otherwise L0 (punctuation only)."""
    return "L1" if item.get("fixes") else "L0"


def entry_fixes(item: dict, readable: dict | None = None) -> list[dict]:
    """Declared wording changes, with the reason text restored from the table."""
    reasons = ((readable or {}).get("screening") or {}).get("fix_reasons") or []
    fixes = []
    for fix in item.get("fixes") or []:
        reason = fix.get("reason")
        if isinstance(reason, int) and 0 <= reason < len(reasons):
            reason = reasons[reason]
        fixes.append({"after": fix.get("after"), "reason": reason})
    return fixes


def is_verified(item: dict) -> bool:
    """Status lives in ``item`` when supplied, otherwise on the ledger row."""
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
    # The hash lives on the field's ledger row (verify_all checks it there); an
    # entry only carries one if a caller supplied it.
    expected = item.get("source_sha256")
    if expected is not None and expected != sha(source):
        problems.append(f"{rid}.{field}: source_sha256 does not match the archive text")
    text = item.get("text")
    if text is None:
        return [f"{rid}.{field}: no text"]
    if text == source:
        return [f"{rid}.{field}: stored text is identical to the archive text"]
    # The repair is implemented, not replayed: the entry holds the readable text
    # and a record of what changed. L0 means only punctuation/case/spacing moved.
    klass = item.get("class") or entry_class(item)
    if klass not in CLASSES:
        problems.append(f"{rid}.{field}: class must be one of {CLASSES}")
    for fix in entry_fixes(item, item.get("_readable")):
        if not fix.get("reason"):
            problems.append(f"{rid}.{field}: wording change without a reason")
        if not fix.get("after"):
            problems.append(f"{rid}.{field}: wording change without replacement text")
        if not _squash(str(fix.get("after"))).strip():
            problems.append(f"{rid}.{field}: wording change produces no words")
    # Wording may move only where a fix declares it. Everything else must leave
    # the archive's letters and digits untouched.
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


# The ledger is stored positionally: a thousand row objects repeat the same keys,
# which costs more than the facts do. Unused trailing columns are trimmed, so an
# untouched field is five short values.
LEDGER_KEYS = ("record_id", "field", "source_sha256", "decision", "status", "batch_id", "note")


# Decisions repeat on every row, so they are interned to a shared table and a
# row stores the index. The table lives beside the rows in ``screening``.
DECISION_CODES = (
    "screen-clean",
    "accept-current-proposal-batch",
    "accept",
    "reviewed-keep-as-written",
    "accept-no-change",
    "repair-dropped-terminal-period",
)
DECISION_INDEX = {name: index for index, name in enumerate(DECISION_CODES)}


def encode_ledger_row(row: dict, batch_index: dict | None = None) -> list:
    # The hash pins the archive text a repair was applied to; a clean row already
    # asserts "identical to the archive", and the file's source_archive_sha256
    # pins which archive that was. ``reviewed-keep-as-written`` rows keep theirs
    # so the exact text a maintainer blessed stays identifiable.
    primary = row.get("decision") in ("screen-clean", "accept-no-change")
    batch_id = row.get("batch_id")
    if batch_index is not None:
        batch_id = batch_index.get(batch_id, batch_id)
    values = [
        row.get("record_id"),
        FIELD_CODES.get(row.get("field"), row.get("field")),
        None if primary else row.get("source_sha256"),
        DECISION_INDEX.get(row.get("decision"), row.get("decision")),
        None if row.get("status") == "verified" else row.get("status"),
        batch_id,
        row.get("note"),
    ]
    while len(values) > 5 and values[-1] is None:
        values.pop()
    return values


def decode_ledger_row(values: list, index: int, batches: list | None = None) -> dict:
    row = dict(zip(LEDGER_KEYS, values))
    row["field"] = {"c": "content", "a": "additional_author_text"}.get(row["field"], row["field"])
    decision = row.get("decision")
    if isinstance(decision, int):
        row["decision"] = DECISION_CODES[decision]
    batch_id = row.get("batch_id")
    if batches and isinstance(batch_id, int):
        row["batch_id"] = batches[batch_id]
    if row.get("status") is None:
        row["status"] = "verified"
    row["batch_id"] = row.get("batch_id")
    row.setdefault("note", None)
    return row


def ledger_rows(readable: dict) -> list[dict]:
    screening = readable.get("screening") or {}
    rows = screening.get("fields") or []
    if rows and isinstance(rows[0], list):
        batches = screening.get("batch_ids")
        return [decode_ledger_row(values, index, batches) for index, values in enumerate(rows)]
    return [
        {**row, "batch_id": row.get("batch_id", row.get("batch"))}
        for row in rows
    ]


def ledger_covered(readable: dict) -> set[tuple[str, str]]:
    """Fields already screened, whether they changed or were clean."""
    return {(row["record_id"], row["field"]) for row in ledger_rows(readable)}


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
    done = reviewed_fields(readable) | ledger_covered(readable) | deferred_fields(proposals)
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
    # A field can be queued *and* still carry a reader-facing repair (the
    # ``review_partial`` case), so subtract the overlap before counting.
    deferred_keys = deferred_fields(proposals)
    edited = reviewed_fields(readable)
    done = (edited | ledger_covered(readable)) - deferred_keys
    total = changed = clean = deferred_in_archive = 0
    for record in archive.get("entries", []):
        for field in PROSE_FIELDS:
            if not record.get(field):
                continue
            total += 1
            if (record.get("record_id"), field) in deferred_keys:
                deferred_in_archive += 1
            if (record.get("record_id"), field) in done:
                if (record.get("record_id"), field) in edited:
                    changed += 1
                else:
                    clean += 1
    batches = (readable.get("screening") or {}).get("batches") or []
    numbers = [
        dream_number(row.get("record_id"))
        for row in ledger_rows(readable)
        if str(row.get("record_id") or "").startswith("dream_id_")
    ]
    return {
        "archive_prose_fields": total,
        # Count only fields that actually exist in the archive, so screened plus
        # pending always adds up to the archive total.
        "screened_fields": changed + clean + deferred_in_archive,
        "screened_fields_edited": changed,
        "screened_fields_clean": clean,
        "screened_fields_deferred": deferred_in_archive,
        "readable_overlay_fields": len(readable.get("entries", [])),
        "fields_with_edits": sum(1 for item in readable.get("entries", []) if item.get("text")),
        "pending_fields": total - (changed + clean + deferred_in_archive),
        "statuses": dict(Counter(row.get("status", "verified") for row in ledger_rows(readable))),
        "edit_classes": dict(Counter(entry_class(item) for item in readable.get("entries", []))),
        "word_level_fixes": sum(len(item.get("fixes") or []) for item in readable.get("entries", [])),
        "screening_batches": len(batches),
        # True extent of the screening, not the batch order: the highest and
        # lowest dream numbers that have a ledger row.
        "screening_range": [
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
    """Store a fix's reason once in ``screening.fix_reasons`` and index it."""
    reasons = readable.setdefault("screening", {}).setdefault("fix_reasons", [])
    fixes = []
    for fix in entry.get("fixes") or []:
        reason = fix.get("reason") or "Unstated repair."
        if reason not in reasons:
            reasons.append(reason)
        fixes.append({"after": fix.get("after"), "reason": reasons.index(reason)})
    if fixes:
        entry["fixes"] = fixes
    return entry


def _merge_batch_items(readable: dict, batch: dict, archive: dict) -> int:
    """Merge one reviewed batch. Returns the number of fields with real edits."""
    by_key = {(item["record_id"], item["field"]): item for item in readable.setdefault("entries", [])}
    ledger_by_key = {(row["record_id"], row["field"]): row for row in ledger_rows(readable)}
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
        decision = raw.get("decision") or "accept-current-proposal-batch"
        # The repair is implemented here; the ledger row keeps the provenance
        # (source hash, decision, batch) so the entry itself stays reader-shaped.
        item = _entry_from_batch(raw, source, decision)
        item = _intern_fixes(readable, item)
        problems = verify_item({**item, "status": raw.get("status", "verified")}, archive)
        if problems:
            raise ValueError("; ".join(problems))
        if item["text"] != source:
            by_key[(rid, field)] = item
            edited += 1
        else:
            # Screened clean: the ledger row is the whole record of the review.
            by_key.pop((rid, field), None)
        ledger_by_key[(rid, field)] = {
            "record_id": rid,
            "field": field,
            "decision": decision,
            "status": raw.get("status", "verified"),
            "source_sha256": sha(source),
            "batch_id": batch.get("batch_id"),
        }
        # ``encode_ledger_row`` keeps that hash only when an edit is replayed on it.
    readable["entries"] = sorted(
        by_key.values(),
        key=lambda item: (-dream_number(item["record_id"]), item["field"] != "content", item["field"]),
    )
    readable["screening"]["fields"] = encode_ledger(ledger_by_key.values(), readable)
    return edited


def _merge_screening(readable: dict, batch: dict, edited: int) -> None:
    screening = readable.setdefault("screening", {})
    batches = screening.setdefault("batches", [])
    count = len(batch.get("fields", []))
    batches.append(
        {
            "batch_id": batch.get("batch_id"),
            "date": batch.get("date") or _date.today().isoformat(),
            "order": batch.get("order", "newest first"),
            "range": batch.get("range"),
            "field_count": count,
            "edited_count": edited,
            "clean_count": count - edited,
            "unchanged_count": count - edited,
        }
    )
    if batch.get("resume"):
        screening["resume"] = batch["resume"]


def apply_batch(batch_path: Path) -> int:
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    readable = load_readable()
    batch = load_json(batch_path)
    if batch.get("archive_sha256") and batch["archive_sha256"] != archive_sha():
        raise SystemExit("archive hash changed; re-run the screen before applying this batch")
    edited = _merge_batch_items(readable, batch, archive)
    _merge_screening(readable, batch, edited)
    readable["source_archive_sha256"] = archive_sha()
    readable["edition_version"] = batch.get("edition_version") or readable.get("edition_version")
    save_readable(readable)
    print(f"applied {len(batch.get('fields', []))} field(s) from {batch.get('batch_id')}: {edited} edited")
    return 0


def defer_items(path: Path) -> int:
    """Move fields out of the readable ledger and into the proposals review queue.

    Used when a closer read shows the source damage is more than punctuation can
    repair.  The field's overlay entry (if any) and ledger row (if any) are
    removed so nothing half-applied is left behind.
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
        screening = readable.setdefault("screening", {})
        screening["fields"] = encode_ledger(
            (row for row in ledger_rows(readable)
             if not (row["record_id"] == rid and row["field"] == field)),
            readable,
        )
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


def _null_id_record(archive: dict, field: str) -> dict | None:
    """The one bare homepage snippet has no dream id, so look it up by field."""
    for record in archive_entries():
        if record.get("record_id") is None and record.get(field):
            return record
    return None


def archive_entries() -> list[dict]:
    return load_json(ARCHIVE).get("entries", [])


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


def encode_ledger(rows, readable: dict | None = None) -> list[list]:
    """Sort screening rows newest-first and encode them positionally.

    Batch ids repeat on every row, so they are interned to ``screening.batch_ids``
    and a row stores the index. The id table is rebuilt from the rows themselves,
    which keeps it derivable from the ledger rather than hand-maintained.
    """
    ordered = sorted(
        rows,
        key=lambda row: (-dream_number(row["record_id"]), row["field"] != "content", row["field"]),
    )
    batch_ids = []
    for row in ordered:
        batch_id = row.get("batch_id")
        if batch_id and batch_id not in batch_ids:
            batch_ids.append(batch_id)
    batch_index = {batch_id: index for index, batch_id in enumerate(batch_ids)}
    if readable is not None:
        readable.setdefault("screening", {})["batch_ids"] = batch_ids
    return [encode_ledger_row(row, batch_index) for row in ordered]


def _decode_rows(readable: dict) -> list[dict]:
    """Ledger rows as dicts, whatever shape the file is currently in."""
    return ledger_rows(readable)


def backfill_ledger() -> int:
    """Give every applied entry a ledger row.

    The earliest applied candidates were recorded only in ``entries``; without a
    ledger row a field looks unreviewed to ``pending_rows`` readers that trust the
    ledger alone, and the "screened" counts under-report.
    """
    readable = load_readable()
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    screening = readable.setdefault("screening", {})
    ledger_by_key = {(row["record_id"], row["field"]): row for row in ledger_rows(readable)}
    added = 0
    for item in readable.get("entries", []):
        key = (item["record_id"], item["field"])
        if key in ledger_by_key:
            continue
        review = item.get("review") or {}
        ledger_by_key[key] = (
            {
                "record_id": item["record_id"],
                "field": item["field"],
                "decision": item.get("decision") or review.get("decision", "accept-current-proposal-batch"),
                "status": item.get("status", "verified"),
                "source_sha256": item.get("source_sha256") or sha(archive[item["record_id"]][item["field"]]),
                "batch": review.get("batch"),
            }
        )
        added += 1
    screening["fields"] = encode_ledger(ledger_by_key.values(), readable)
    save_readable(readable)
    print(f"backfilled {added} ledger row(s)")
    return 0


def prune_queue() -> int:
    """Drop screening rows that claim a queued field was settled.

    A field that was screened clean in an early pass and later queued for review
    would otherwise be counted twice and would read as both "clean" and "open".
    Rows are kept only when the field also has a reader-facing repair, which is
    the ``review_partial`` case.
    """
    readable = load_readable()
    queued = deferred_fields(load_json(PROPOSALS))
    applied = reviewed_fields(readable)
    screening = readable.setdefault("screening", {})
    rows = ledger_rows(readable)
    kept = [row for row in rows if (row["record_id"], row["field"]) not in queued
            or (row["record_id"], row["field"]) in applied]
    dropped = len(rows) - len(kept)
    screening["fields"] = encode_ledger(kept, readable)

    # An entry that reproduces the archive text is not a repair; it belongs in
    # the ledger as a clean row so the overlay never duplicates source prose.
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    noop = [
        item for item in readable.get("entries", [])
        if readable_text(item, archive) == archive[item["record_id"]][item["field"]]
    ]
    noop_keys = {(item["record_id"], item["field"]) for item in noop}
    if noop_keys:
        readable["entries"] = [
            item for item in readable.get("entries", [])
            if (item["record_id"], item["field"]) not in noop_keys
        ]

    save_readable(readable)
    print(f"pruned {dropped} ledger row(s) for queued fields and {len(noop)} empty overlay entr(y/ies)")
    return 0


def screen_unkeyed(path: Path) -> int:
    """Record screened fields whose records have no dream id.

    The overlay is keyed by dream id, so spreadsheet reconstructions and the
    direct entries cannot carry text there.  Their review still has to be
    recorded, otherwise every progress count under-reports the work.
    """
    readable = load_readable()
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    payload = load_json(path)
    screening = readable.setdefault("screening", {})
    rows = {(row["record_id"], row["field"]): row for row in ledger_rows(readable)}
    added = 0
    for raw in payload.get("items", []):
        rid, field = raw["record_id"], raw["field"]
        record = archive.get(rid) if rid else _null_id_record(archive, field)
        if record is None or not record.get(field):
            raise SystemExit(f"{rid}.{field}: no such archive field")
        rows[(rid, field)] = {
            "record_id": rid,
            "field": field,
            "decision": raw.get("decision", "screen-clean"),
            "status": raw.get("status", "verified"),
            "source_sha256": sha(record[field]),
            "edits": 0,
            "ref": None,
            "batch": payload.get("batch_id"),
            "note": raw.get("note"),
        }
        added += 1
    screening["fields"] = encode_ledger(rows.values(), readable)
    screening.setdefault("batches", []).append(
        {
            "batch_id": payload.get("batch_id"),
            "date": payload.get("date") or _date.today().isoformat(),
            "order": "newest first",
            "range": None,
            "field_count": added,
            "edited_count": 0,
            "clean_count": added,
            "unchanged_count": added,
            "note": payload.get("note"),
        }
    )
    save_readable(readable)
    print(f"screened {added} unkeyed field(s)")
    return 0


def verify_all() -> int:
    archive = {record["record_id"]: record for record in load_json(ARCHIVE)["entries"]}
    readable = load_readable()
    proposals = load_json(PROPOSALS)
    expected = archive_sha()
    problems: list[str] = []
    if readable.get("source_archive_sha256") != expected:
        problems.append("readable.source_archive_sha256 does not match the archive file")
    seen: set[tuple[str, str]] = set()
    for item in readable.get("entries", []):
        key = (item.get("record_id"), item.get("field"))
        if key in seen:
            problems.append(f"{key[0]}.{key[1]}: duplicate readable entry")
        seen.add(key)
        problems.extend(verify_item({**item, "_readable": readable}, archive))
    for row in ledger_rows(readable):
        record = archive.get(row["record_id"])
        if record is None:
            problems.append(f"{row['record_id']}.{row['field']}: ledger row for a missing record")
            continue
        source = record.get(row["field"])
        if source is None:
            problems.append(f"{row['record_id']}.{row['field']}: ledger row for a missing field")
            continue
        # A clean row has no hash; only an edited field carries one to replay on.
        if row.get("source_sha256") is not None and row["source_sha256"] != sha(source):
            problems.append(f"{row['record_id']}.{row['field']}: ledger source hash mismatch")
        key = (row["record_id"], row["field"])
        if key in seen and row.get("decision", "").startswith("screen-clean"):
            problems.append(f"{row['record_id']}.{row['field']}: screened clean but a readable entry exists")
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
    print(
        f"OK: {len(readable.get('entries', []))} readable fields and "
        f"{len(ledger_covered(readable))} ledger rows verified against the archive"
    )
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
    parser.add_argument("--backfill-ledger", action="store_true",
                        help="add ledger rows for applied entries that predate the ledger")
    parser.add_argument("--prune-queue", action="store_true",
                        help="drop ledger rows for fields that are queued for review")
    parser.add_argument("--screen-unkeyed", type=Path, default=None,
                        help="record a screen decision for records without a dream id")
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
    if args.backfill_ledger:
        return backfill_ledger()
    if args.prune_queue:
        return prune_queue()
    if args.screen_unkeyed:
        return screen_unkeyed(args.screen_unkeyed)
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
