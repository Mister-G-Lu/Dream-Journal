#!/usr/bin/env python3
"""Queue and apply the LLM punctuation review of normalized dream prose.

The machulsky61 export removed every punctuation mark and all capitalization, so
the stored prose runs together.  ``proofread_entries.py`` deliberately restores
only mechanical artefacts (final period, ``I``, known names).  This script
carries the *editorial* pass: an LLM (reviewing agent) reads each field and adds
sentence boundaries, commas, quotation marks, apostrophes and capitalization.

Two steps:

    python3 scripts/punctuate_entries.py --queue batch-001 --tier highlights \
        --max-chars 6000 > /tmp/batch-001.txt

prints the pending fields in a simple line format.  The review is written back
in the same format and applied with:

    python3 scripts/punctuate_entries.py --apply /tmp/batch-001.txt

Work-file format (one block per field)::

    @@ dream_id_212166 | content
    !fix: andbseems => and it seems | glued word seam
    I am taking an SAT-style test, and there are C's in a row ...

A block starts with ``@@``.  Optional ``!fix:`` lines declare any word-level
correction made inside that block; without a declaration the only permitted
change is punctuation/capitalization (word tokens must match case-insensitively,
in order).  Everything after the header line is the new text.

Safety checks on apply: the stored text must still hash to the value shown in
the queue (so a stale work file cannot overwrite a later edit), undeclared token
differences are rejected, texts must end with terminal punctuation, and no
double spaces or space-before-punctuation are allowed.  Applied batches are
recorded in ``manual_punctuation_review.batches`` with token-level provenance.

Tiers follow the reader-facing importance order:

    highlights  five-star tracker entries first, then landmarks/milestones
    all         every normalized field that is still unpunctuated

Nothing outside ``machulsky61_full_text_normalized`` prose is touched.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data" / "9spaceking-dreams-indexed.json"
SCOPE_STATUS = "machulsky61_full_text_normalized"
PROSE_FIELDS = ("content", "additional_author_text")
WORD_RE = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)*")
ENTITY_RE = re.compile(r"(?<![A-Za-z])(hellip|ldquo|rdquo|quot|mdash|ndash|nbsp|amp|apos|lsquo|rsquo)(?![A-Za-z])")
TERMINAL_RE = re.compile(r"[.!?…][\"'”’)\]]*$")
BAD_SPACING_RE = re.compile(r"  | [,.!?;:]")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def tier(entry: dict) -> tuple[int, int]:
    """Sort key: (reader-facing tier, source order)."""
    tags = entry.get("lore_tags") or {}
    if entry.get("rating") == "5/5":
        rank = 0
    elif tags.get("landmark") or tags.get("milestone") is not None:
        rank = 1
    elif tags.get("arcs"):
        rank = 2
    elif entry.get("timeline_source"):
        rank = 3
    elif tags.get("format_break"):
        rank = 4
    else:
        rank = 5
    return rank, 0


def reviewed_fields(data: dict) -> set[tuple[str, str]]:
    review = data.get("manual_punctuation_review") or {}
    done: set[tuple[str, str]] = set()
    for record_id, fields in (review.get("edited_fields") or {}).items():
        for field in fields:
            done.add((record_id, field))
    for batch in review.get("batches") or []:
        for key in ("fields", "unchanged", "unresolved"):
            for item in batch.get(key) or []:
                if isinstance(item, dict) and item.get("record_id"):
                    done.add((item["record_id"], item["field"]))
    return done


def dream_number(entry: dict) -> int:
    """Numeric dream_id, used to order the backlog newest first.

    ``dream_id`` order is the only age signal the appended machulsky61 records
    carry (their dates were not captured), and the ids grow over time, so the
    highest id is the newest dream.  Records without a numeric id sort last.
    """
    match = re.search(r"(\d+)$", str(entry.get("record_id") or ""))
    return int(match.group(1)) if match else -1


def pending(data: dict, tier_filter: str, order: str = "size") -> list[tuple[dict, str, str]]:
    done = reviewed_fields(data)
    rows: list[tuple[tuple, dict, str, str]] = []
    for index, entry in enumerate(data.get("entries", [])):
        if entry.get("content_status") != SCOPE_STATUS:
            continue
        rank, _ = tier(entry)
        if tier_filter == "highlights" and rank > 1:
            continue
        for field in PROSE_FIELDS:
            text = entry.get(field)
            if not isinstance(text, str) or not text.strip():
                continue
            if (entry.get("record_id"), field) in done:
                continue
            if order == "newest":
                # newest dream first, then the record's own fields in scope order
                key = (rank, -dream_number(entry), -index, PROSE_FIELDS.index(field))
            else:
                key = (rank, len(text), index)
            rows.append((key, entry, field, text))
    rows.sort(key=lambda row: row[0])
    return [(entry, field, text) for _, entry, field, text in rows]


def cmd_queue(args: argparse.Namespace) -> int:
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    rows = pending(data, args.tier, args.order)
    total = 0
    shown = 0
    for entry, field, text in rows:
        if args.max_chars and total + len(text) > args.max_chars and shown:
            break
        total += len(text)
        shown += 1
        print(f"@@ {entry['record_id']} | {field}")
        print(f"!sha: {sha(text)}")
        print(f"!len: {len(text)}")
        print(text)
        print()
    print(
        f"# queued {shown} field(s), {total} chars; {len(rows)} pending in tier "
        f"{args.tier}, order {args.order}",
        file=sys.stderr,
    )
    return 0


def parse_workfile(path: Path) -> list[dict]:
    blocks: list[dict] = []
    current: dict | None = None
    body: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("@@ "):
            if current:
                current["after"] = "\n".join(body).strip("\n")
                blocks.append(current)
            header = line[3:]
            record_id, _, field = header.partition("|")
            current = {"record_id": record_id.strip(), "field": field.strip(), "fixes": [], "sha": None, "note": ""}
            body = []
        elif current is None:
            continue
        elif line.startswith("!fix:"):
            payload, _, reason = line[5:].partition("|")
            before, _, after = payload.partition("=>")
            current["fixes"].append(
                {"from": before.strip(), "to": after.strip(), "reason": reason.strip()}
            )
        elif line.startswith("!sha:"):
            current["sha"] = line[5:].strip()
        elif line.startswith("!len:"):
            continue
        elif line.startswith("!note:"):
            current["note"] = line[6:].strip()
        else:
            body.append(line)
    if current:
        current["after"] = "\n".join(body).strip("\n")
        blocks.append(current)
    return blocks


def token_diffs(before: str, after: str) -> list[tuple[str, str]]:
    a = WORD_RE.findall(before)
    b = WORD_RE.findall(after)
    diffs: list[tuple[str, str]] = []
    i = j = 0
    while i < len(a) and j < len(b):
        if a[i].casefold() == b[j].casefold():
            i += 1
            j += 1
            continue
        diffs.append((a[i], b[j]))
        i += 1
        j += 1
    for token in a[i:]:
        diffs.append((token, ""))
    for token in b[j:]:
        diffs.append(("", token))
    return diffs


def normalize_for_compare(text: str) -> str:
    """Reduce text to its letters and digits, casefolded.

    Punctuation, capitalization and word joins vanish, so an editorial pass
    passes this check unless it added or removed actual letters or digits —
    and such changes must be declared with a ``!fix`` line.
    """
    return re.sub(r"[^a-z0-9]", "", text.replace("’", "").casefold())


def cmd_apply(args: argparse.Namespace) -> int:
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    blocks = parse_workfile(args.apply)
    if not blocks:
        print("No blocks found in the work file.")
        return 1
    by_id = {entry.get("record_id"): entry for entry in data.get("entries", [])}
    problems: list[str] = []
    applied: list[dict] = []
    unchanged: list[dict] = []
    unresolved: list[dict] = []
    for block in blocks:
        entry = by_id.get(block["record_id"])
        if entry is None:
            problems.append(f"{block['record_id']}: no such record")
            continue
        if entry.get("content_status") != SCOPE_STATUS:
            problems.append(f"{block['record_id']}: not normalized prose")
            continue
        field = block["field"]
        before = entry.get(field)
        if not isinstance(before, str) or not before.strip():
            problems.append(f"{block['record_id']}.{field}: empty in dataset")
            continue
        if block["sha"] and sha(before) != block["sha"]:
            problems.append(f"{block['record_id']}.{field}: stored text changed since queueing")
            continue
        after = block["after"]
        if not after.strip():
            if block.get("note") and not block["fixes"]:
                # Reviewer kept the stored text on purpose (recorded, not re-queued).
                unchanged.append({"record_id": block["record_id"], "field": field})
                continue
            if block["fixes"]:
                problems.append(f"{block['record_id']}.{field}: empty replacement")
                continue
            unchanged.append({"record_id": block["record_id"], "field": field})
            continue
        expected = before
        for fix in block["fixes"]:
            pattern = re.compile(re.escape(fix["from"]), re.IGNORECASE)
            expected, count = pattern.subn(fix["to"], expected)
            if count == 0:
                problems.append(
                    f"{block['record_id']}.{field}: declared fix {fix['from']!r} not found"
                )
                continue
        if normalize_for_compare(expected) != normalize_for_compare(after):
            problems.append(
                f"{block['record_id']}.{field}: word content differs beyond declared fixes; "
                f"first diffs {token_diffs(before, after)[:5]}"
            )
            continue
        if BAD_SPACING_RE.search(after):
            problems.append(f"{block['record_id']}.{field}: bad spacing {BAD_SPACING_RE.search(after).group()!r}")
            continue
        if not TERMINAL_RE.search(after):
            problems.append(f"{block['record_id']}.{field}: no terminal punctuation")
            continue
        if after == before:
            # Reviewer re-submitted the stored text unchanged: file it so the
            # field is not queued again on the next pass.
            unchanged.append({"record_id": block["record_id"], "field": field})
            continue
        entry[field] = after
        applied.append(
            {
                "record_id": block["record_id"],
                "field": field,
                "chars_before": len(before),
                "chars_after": len(after),
                "fixes": block["fixes"],
            }
        )
    for block in blocks:
        if block.get("note"):
            unresolved.append(
                {"record_id": block["record_id"], "field": block["field"], "note": block["note"]}
            )
    if problems:
        print("Refused to write; fix these first:")
        for problem in problems:
            print(" -", problem)
        return 1
    if not applied and not unchanged and not unresolved:
        print("Nothing to apply.")
        return 0

    review = data.setdefault("manual_punctuation_review", {})
    batches = review.setdefault("batches", [])
    batches.append(
        {
            "batch": args.batch,
            "reviewed_at": date.today().isoformat(),
            "method": "llm_editorial_pass",
            "approach": (
                "Sentence boundaries, commas, quotation marks, apostrophes and capitalization "
                "inferred from local syntax, scene transitions and explicit speech cues. "
                "Word tokens are unchanged except where a !fix entry records a repaired glued "
                "word or dropped word; no new content was composed."
            ),
            "fields": applied,
            "unchanged": unchanged,
            "unresolved": unresolved,
        }
    )
    args.dataset.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Applied batch {args.batch}: {len(applied)} field(s).")
    for item in applied:
        fixes = f" ({len(item['fixes'])} fix)" if item["fixes"] else ""
        print(f"  {item['record_id']}.{item['field']}: {item['chars_before']} → {item['chars_after']} chars{fixes}")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    """Re-check every edited field stored under manual_punctuation_review.batches."""
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    review = data.get("manual_punctuation_review") or {}
    by_id = {entry.get("record_id"): entry for entry in data.get("entries", [])}
    problems: list[str] = []
    checked = 0
    total_fixes = 0
    for batch in review.get("batches") or []:
        for item in batch.get("fields") or []:
            checked += 1
            total_fixes += len(item.get("fixes") or [])
            entry = by_id.get(item["record_id"])
            if entry is None:
                problems.append(f"{item['record_id']}: missing entry")
                continue
            text = entry.get(item["field"]) or ""
            if not TERMINAL_RE.search(text):
                problems.append(f"{item['record_id']}.{item['field']}: no terminal punctuation")
            if BAD_SPACING_RE.search(text):
                problems.append(f"{item['record_id']}.{item['field']}: bad spacing")
            if text != text.strip():
                problems.append(f"{item['record_id']}.{item['field']}: leading/trailing space")
            if text[:1].islower():
                problems.append(f"{item['record_id']}.{item['field']}: starts lowercase")
    print(f"verified {checked} punctuated field(s), {total_fixes} declared word fix(es)")
    if problems:
        for problem in problems:
            print(" -", problem)
        return 1
    print("all punctuated fields pass")
    return 0


def batch_names(review: dict) -> list[str]:
    return [b.get("batch", "") for b in (review.get("batches") or [])]


def checkpoint(data: dict) -> dict:
    """Fingerprint the review state so the next agent can detect drift.

    The hash covers the identity and current text of every edited field, so any
    edit to an already-applied field changes it. Counts travel alongside so a
    human can read the state without recomputing anything.
    """
    review = data.get("manual_punctuation_review") or {}
    batches = review.get("batches") or []
    by_id = {entry.get("record_id"): entry for entry in data.get("entries", [])}
    digest = hashlib.sha256()
    edited = unchanged = unresolved = fixes = 0
    for batch in batches:
        fields = batch.get("fields") or []
        edited += len(fields)
        unchanged += len(batch.get("unchanged") or [])
        unresolved += len(batch.get("unresolved") or [])
        fixes += sum(len(item.get("fixes") or []) for item in fields)
        for item in fields:
            entry = by_id.get(item["record_id"]) or {}
            text = entry.get(item["field"]) or ""
            digest.update(f"{item['record_id']}|{item['field']}|{sha(text)}\n".encode())

    newest = [b for b in batches if str(b.get("batch", "")).startswith("batch-newest-")]
    cleared = sorted(
        dream_number(by_id[item["record_id"]])
        for batch in newest
        for item in (batch.get("fields") or [])
        if item["record_id"] in by_id
    )
    rows = pending(data, "all", "newest")
    return {
        "reviewed_fields": len(reviewed_fields(data)),
        "edited_fields": edited,
        "filed_unchanged": unchanged,
        "filed_unresolved": unresolved,
        "declared_word_fixes": fixes,
        "batches": len(batches),
        "newest_first_batches": len(newest),
        "last_batch": batches[-1].get("batch", "") if batches else "",
        "newest_cleared_high": f"dream_id_{cleared[-1]}" if cleared else "",
        "newest_cleared_low": f"dream_id_{cleared[0]}" if cleared else "",
        "next_queue_id": rows[0][0].get("record_id") if rows else "",
        "oldest_pending_id": rows[-1][0].get("record_id") if rows else "",
        "pending_fields": len(rows),
        "pending_chars": sum(len(text) for _, _, text in rows),
        "next_batch": f"batch-newest-{len(newest) + 1:03d}",
        "reviewed_sha256": digest.hexdigest(),
    }


def cmd_hash(args: argparse.Namespace) -> int:
    text = args.dataset.read_text(encoding="utf-8")
    data = json.loads(text)
    state = checkpoint(data)
    if args.write_hash:
        review = data.setdefault("manual_punctuation_review", {})
        review["checkpoint"] = state
        args.dataset.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote checkpoint to {args.dataset}")
    width = max(len(k) for k in state)
    for key, value in state.items():
        print(f"{key.ljust(width)}  {value}")
    return 0


def cmd_check_hash(args: argparse.Namespace) -> int:
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    stored = (data.get("manual_punctuation_review") or {}).get("checkpoint")
    if not stored:
        print("no checkpoint stored; run --hash --write-hash first")
        return 1
    state = checkpoint(data)
    drift = [k for k in state if stored.get(k) != state[k]]
    if drift:
        print("checkpoint is stale for: " + ", ".join(drift))
        for key in drift:
            print(f"  {key}: stored {stored.get(key)!r} -> now {state[key]!r}")
        print("Re-run --hash --write-hash after confirming the change is intended.")
        return 1
    print(f"checkpoint matches ({state['reviewed_fields']} reviewed, {state['pending_fields']} pending)")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    data = json.loads(args.dataset.read_text(encoding="utf-8"))
    rows = pending(data, "all")
    done = reviewed_fields(data)
    print(f"reviewed fields (manual_punctuation_review): {len(done)}")
    print(f"pending normalized prose fields: {len(rows)}, {sum(len(t) for _, _, t in rows)} chars")
    counts: dict[int, int] = {}
    chars: dict[int, int] = {}
    for entry, _field, text in rows:
        rank, _ = tier(entry)
        counts[rank] = counts.get(rank, 0) + 1
        chars[rank] = chars.get(rank, 0) + len(text)
    names = {0: "five-star", 1: "landmark/milestone", 2: "in an arc", 3: "timeline-linked", 4: "format break", 5: "other"}
    for rank in sorted(counts):
        print(f"  tier {rank} ({names[rank]}): {counts[rank]} fields, {chars[rank]} chars")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--queue", metavar="NAME", help="print pending fields for a review batch")
    parser.add_argument("--tier", choices=("highlights", "all"), default="highlights")
    parser.add_argument(
        "--order",
        choices=("size", "newest"),
        default="size",
        help="size: smallest fields first (default); newest: highest dream_id first, i.e. newest dreams to oldest",
    )
    parser.add_argument("--max-chars", type=int, default=6000)
    parser.add_argument("--apply", type=Path, metavar="WORKFILE", help="apply a completed review file")
    parser.add_argument("--batch", default="", help="batch name recorded with --apply")
    parser.add_argument("--verify", action="store_true", help="re-check every applied batch")
    parser.add_argument("--hash", action="store_true", help="print the review checkpoint (progress fingerprint)")
    parser.add_argument("--write-hash", action="store_true", help="store the checkpoint in the dataset (use with --hash)")
    parser.add_argument("--check-hash", action="store_true", help="fail if the stored checkpoint is stale")
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()
    if args.check_hash:
        return cmd_check_hash(args)
    if args.hash:
        return cmd_hash(args)
    if args.verify:
        return cmd_verify(args)
    if args.stats:
        return cmd_stats(args)
    if args.apply:
        if not args.batch:
            parser.error("--batch NAME is required with --apply")
        return cmd_apply(args)
    if args.queue:
        return cmd_queue(args)
    parser.error("choose --queue, --apply, --verify, --stats, --hash or --check-hash")


if __name__ == "__main__":
    raise SystemExit(main())
