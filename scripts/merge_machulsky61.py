#!/usr/bin/env python3
"""Merge 9spaceking dreams from machulsky61/Dream-Journal into the local backup.

Upstream source:
  https://github.com/machulsky61/Dream-Journal
  Commit: a5dd0046fad57cced825eb368424ca0a33c28b17 (2024-05-05)
  Files:  Data/limp1.pickle, Data/limp2.pickle (the only two of limp1..13 with 9spaceking)

Usage:
  # From already-extracted rows (standard library only):
  python3 scripts/merge_machulsky61.py --rows-json /path/to/9spaceking_rows.json

  # From local upstream pickles (requires pandas==1.5.3 and numpy<2):
  python3 scripts/merge_machulsky61.py --pickle-dir /path/to/pickles

  # Download pinned blobs from the GitHub API and extract (requires pandas==1.5.3, numpy<2):
  python3 -m venv /tmp/dj-venv
  /tmp/dj-venv/bin/pip install "pandas==1.5.3" "numpy<2"
  /tmp/dj-venv/bin/python scripts/merge_machulsky61.py --download

The script is idempotent: re-running it against an already-merged JSON produces
byte-identical output and never overwrites a previously saved ``original_excerpt``.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import pickle
import re
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

REPO = "machulsky61/Dream-Journal"
REPO_URL = f"https://github.com/{REPO}"
COMMIT = "a5dd0046fad57cced825eb368424ca0a33c28b17"
COMMIT_DATE = "2024-05-05"
RETRIEVED_AT = "2026-12-06"

# Pinned upstream Git blob SHAs and sizes for the two pickles containing 9spaceking.
# (All other Data/limp3..13.pickle files were checked and contain zero 9spaceking rows.)
UPSTREAM_PICKLES = {
    "Data/limp1.pickle": {
        "blob_sha": "405702a70527d6ae2254709e3b86f35c8ddfd577",
        "size": 42615502,
    },
    "Data/limp2.pickle": {
        "blob_sha": "7e429ea850a64bf17109b05dc18bcf385a106530",
        "size": 45567407,
    },
}

CATEGORY_COLUMNS = ("themes", "settings", "characters", "emotions", "activities")

# Upstream's HTML cleaner split post text on bare category words ("themes",
# "characters", "activities", ...) even when they appeared inside the author's
# prose, stranding the remainder of the sentence in that category column.
# Each entry below was manually verified to read continuously when the literal
# column keyword is re-inserted between the two fragments, in the listed order.
DREAM_SPLITS: dict[str, list[str]] = {
    "201270": ["characters"],
    "202005": ["characters"],
    "202479": ["activities"],
    "202554": ["characters"],
    "202633": ["characters"],
    "202834": ["characters"],
    "203977": ["activities"],
    "204135": ["themes"],
    "204587": ["characters"],
    "204599": ["themes"],
    "204653": ["characters"],
    "204690": ["characters"],
    "204915": ["characters"],
    "205118": ["activities"],
    "205388": ["characters"],  # additional_comments also cut at a second "characters" (unrecoverable)
    "207094": ["characters", "activities"],
    "207813": ["characters"],
    "208014": ["characters"],
    "208048": ["characters"],
    "208142": ["activities"],
    "209441": ["characters"],
    "211109": ["activities"],
    "211290": ["characters"],
    "211781": ["characters"],
    "212214": ["activities"],
    "212523": ["themes"],
}

COMMENT_SPLITS: dict[str, list[str]] = {
    "203247": ["characters"],
    "210680": ["characters"],
    "211120": ["themes"],
}

UPSTREAM_COMMENT_TRUNCATED = {"205388"}

# Function words that never appear as standalone DreamJournal category tags in
# legitimate tag-only cells here; used as a post-repair assertion against leaks.
PROSE_FUNCTION_WORDS = {
    "i", "the", "and", "to", "who", "which", "was", "were", "my", "in", "of",
    "with", "on", "from", "are", "we", "you", "may", "around", "such", "within",
    "guys", "had", "would", "there", "so", "as", "it", "is", "but", "then",
}

NORMALIZATION_NOTE = (
    "Upstream machulsky61 NLP preprocessing lowercased all text, stripped all "
    "punctuation (sometimes joining words across inline HTML tags or leaving "
    "entity fragments such as 'quot'), and removed all digits."
)

ALLOWED_UNPICKLE_EXACT = {
    "builtins.slice", "builtins.range", "builtins.list", "builtins.dict",
    "builtins.set", "builtins.tuple", "builtins.str", "builtins.int",
    "builtins.float", "builtins.bool", "builtins.complex", "builtins.object",
    "collections.OrderedDict", "_codecs.encode", "copyreg._reconstructor",
    "functools.partial",
}


class SafeUnpickler(pickle.Unpickler):
    """Allow only pandas/numpy containers and plain builtins when reading pickles."""

    def find_class(self, module: str, name: str) -> Any:
        full = f"{module}.{name}"
        if full in ALLOWED_UNPICKLE_EXACT or module.startswith(("pandas", "numpy")):
            if name in {
                "eval", "exec", "system", "popen", "loads", "load",
                "run", "call", "__import__",
            }:
                raise pickle.UnpicklingError(f"Blocked global {full}")
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"Blocked global {full}")


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def download_pickle(path: str, dest_dir: Path) -> Path:
    info = UPSTREAM_PICKLES[path]
    dest = dest_dir / os.path.basename(path)
    if dest.exists() and dest.stat().st_size == info["size"]:
        if git_blob_sha1(dest.read_bytes()) == info["blob_sha"]:
            return dest
    url = f"https://api.github.com/repos/{REPO}/git/blobs/{info['blob_sha']}"
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/vnd.github.raw", "User-Agent": "dream-journal-merge"},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    if len(data) != info["size"] or git_blob_sha1(data) != info["blob_sha"]:
        raise ValueError(f"Integrity check failed for {path}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    return dest


def extract_rows_from_pickles(pickle_dir: Path, download: bool = False) -> list[dict[str, Any]]:
    try:
        import pandas as pd  # noqa: F401  (tested with pandas==1.5.3, numpy<2)
    except ImportError as exc:
        raise SystemExit(
            "Reading .pickle files requires pandas==1.5.3 and numpy<2 "
            "(or pass --rows-json with pre-extracted rows)."
        ) from exc

    rows: list[dict[str, Any]] = []
    for path, info in UPSTREAM_PICKLES.items():
        local_file = (
            download_pickle(path, pickle_dir)
            if download
            else pickle_dir / os.path.basename(path)
        )
        raw = local_file.read_bytes()
        if len(raw) != info["size"] or git_blob_sha1(raw) != info["blob_sha"]:
            raise ValueError(f"Unexpected size or hash for {local_file}")
        with local_file.open("rb") as fh:
            df = SafeUnpickler(fh).load()
        sub = df[df["user"].astype(str).str.lower() == "9spaceking"]
        for _, r in sub.iterrows():
            rec: dict[str, Any] = {}
            for col in df.columns:
                if col == "raicesl":
                    continue
                val = r[col]
                if hasattr(val, "item"):
                    val = val.item()
                rec[col] = val
            match = re.search(r"dream_id/(\d+)", str(rec["url"]))
            if not match:
                raise ValueError(f"Could not parse dream_id from {rec['url']}")
            rec["dream_id"] = match.group(1)
            rec["source_pickle"] = path
            rows.append(rec)
    return rows


def clean_ws(value: Any) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def norm_number(value: Any) -> int | float | None:
    """Map upstream -1 sentinel to None and simplify whole floats."""
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if num < 0:
        return None
    return int(num) if num.is_integer() else round(num, 2)


def norm_code(value: Any) -> str | None:
    text = clean_ws(value)
    return None if text in ("", "-1") else text


def separate_tag_soup(fields: dict[str, str]) -> list[str]:
    """Move 'activities ... add l' captured inside another field back to activities.

    Upstream's slicer let earlier fields run into the Activities tag list and stop
    partway through 'Additional' ('add l') when the emotions/activities split failed.
    """
    moved: list[str] = []
    for key in ("themes", "settings", "characters", "emotions", "additional_comments"):
        val = fields[key]
        match = re.search(r"\s+activities\s+(.+?)(?:\s+add l)?$", val)
        if match and not fields["activities"]:
            fields[key] = val[: match.start()].strip()
            fields["activities"] = match.group(1).strip()
            moved.append(key)
            val = fields[key]
        if val.endswith(" add l"):
            fields[key] = val[: -len(" add l")].strip()
    if fields["activities"].endswith(" add l"):
        fields["activities"] = fields["activities"][: -len(" add l")].strip()
    return moved


def repair_row(raw: dict[str, Any]) -> dict[str, Any]:
    did = str(raw["dream_id"])
    fields = {col: clean_ws(raw.get(col)) for col in CATEGORY_COLUMNS}
    fields["dream"] = clean_ws(raw.get("dream"))
    fields["additional_comments"] = clean_ws(raw.get("additional_comments"))
    for col in CATEGORY_COLUMNS:
        if fields[col] == "-1":
            fields[col] = ""

    rejoined: list[str] = []
    for col in DREAM_SPLITS.get(did, []):
        if not fields[col]:
            raise ValueError(f"Expected split content in {col} for dream {did}")
        fields["dream"] = clean_ws(f"{fields['dream']} {col} {fields[col]}")
        rejoined.append(f"{col}->dream")
        fields[col] = ""
    for col in COMMENT_SPLITS.get(did, []):
        if not fields[col]:
            raise ValueError(f"Expected split comment content in {col} for dream {did}")
        fields["additional_comments"] = clean_ws(
            f"{fields['additional_comments']} {col} {fields[col]}"
        )
        rejoined.append(f"{col}->additional_comments")
        fields[col] = ""

    for src in separate_tag_soup(fields):
        rejoined.append(f"activities_tags_from_{src}")

    # Guard against any unhandled prose leak in category columns.
    for col in CATEGORY_COLUMNS:
        val = fields[col]
        if val and any(w in PROSE_FUNCTION_WORDS for w in val.split()):
            raise ValueError(f"Unhandled prose leak in dream {did} column {col}: {val!r}")

    metadata = {
        "rating": norm_number(raw.get("rating")),
        "cohesion": norm_number(raw.get("cohesion")),
        "lucidity": norm_number(raw.get("lucidity")),
        "intent": norm_code(raw.get("intent")),
        "technique": norm_code(raw.get("technique")),
    }
    for col in CATEGORY_COLUMNS:
        metadata[col] = fields[col] or None

    return {
        "dream_id": did,
        "dream_url": clean_ws(raw.get("url")),
        "content": fields["dream"],
        "additional_author_text": fields["additional_comments"] or None,
        "comment_truncated_upstream": did in UPSTREAM_COMMENT_TRUNCATED,
        "metadata": metadata,
        "source": {
            "file": raw["source_pickle"],
            **({"rejoined_columns": rejoined} if rejoined else {}),
            **(
                {"additional_comments_truncated_upstream": True}
                if did in UPSTREAM_COMMENT_TRUNCATED
                else {}
            ),
        },
    }


def extract_local_dream_id(entry: dict[str, Any]) -> str | None:
    for field in ("record_id", "source_url"):
        match = re.search(r"dream_id[_/](\d+)", str(entry.get(field) or ""))
        if match:
            return match.group(1)
    return None


def words_without_digits(text: str | None) -> list[str]:
    return re.sub(r"\W+", " ", re.sub(r"\d+", "", (text or "").lower())).split()


def append_note(entry: dict[str, Any], note: str) -> None:
    existing = clean_ws(entry.get("notes"))
    if note not in existing:
        entry["notes"] = f"{existing} {note}".strip() if existing else note


MACHULSKY_SOURCE_TYPE = "machulsky61/Dream-Journal scrape of public Dream Journal page"


def merge_dataset(
    dataset: dict[str, Any], upstream_rows: list[dict[str, Any]]
) -> tuple[dict[str, Any], dict[str, int]]:
    out = copy.deepcopy(dataset)
    entries = out["entries"]
    all_ids: set[str] = set()
    local_by_id: dict[str, dict[str, Any]] = {}
    for entry in entries:
        did = extract_local_dream_id(entry)
        if did:
            all_ids.add(did)
            if entry.get("source_type") != MACHULSKY_SOURCE_TYPE:
                local_by_id[did] = entry

    repaired = [repair_row(r) for r in upstream_rows]
    if len({r["dream_id"] for r in repaired}) != len(repaired):
        raise ValueError("Duplicate dream_id values in upstream rows")

    replaced = 0
    replaced_this_run = 0
    kept_original = 0
    overlaps_with_comments = 0
    added_new = 0

    for rec in sorted(repaired, key=lambda r: int(r["dream_id"])):
        did = rec["dream_id"]
        if did in local_by_id:
            entry = local_by_id[did]
            already_replaced = entry.get("content_status") == "machulsky61_full_text_normalized"
            if not already_replaced:
                local_words = len(words_without_digits(entry.get("content")))
                upstream_words = len(words_without_digits(rec["content"]))
                if upstream_words > local_words:
                    entry["original_excerpt"] = entry.get("content")
                    entry["original_content_status"] = entry.get("content_status")
                    if "excerpt_truncated" in entry:
                        entry["original_excerpt_truncated"] = entry["excerpt_truncated"]
                    entry["content"] = rec["content"]
                    entry["content_status"] = "machulsky61_full_text_normalized"
                    entry["excerpt_truncated"] = False
                    replaced += 1
                    replaced_this_run += 1
                    append_note(
                        entry,
                        "Content replaced with complete-length text from machulsky61/Dream-Journal; "
                        "pre-replacement text is preserved in original_excerpt. " + NORMALIZATION_NOTE,
                    )
                else:
                    kept_original += 1
                    append_note(
                        entry,
                        "machulsky61/Dream-Journal has the same dream text in normalized form; "
                        "original punctuated/capitalized text retained because upstream added no words.",
                    )
            elif "original_excerpt" in entry:
                replaced += 1
            else:
                kept_original += 1

            if rec["additional_author_text"]:
                overlaps_with_comments += 1
                existing_comment = clean_ws(entry.get("original_additional_author_text") or entry.get("additional_author_text"))
                if existing_comment and existing_comment != rec["additional_author_text"]:
                    entry["original_additional_author_text"] = entry["additional_author_text"]
                    entry["additional_author_text"] = rec["additional_author_text"]
                elif not existing_comment:
                    entry["additional_author_text"] = rec["additional_author_text"]
                append_note(
                    entry,
                    "additional_author_text from machulsky61 is normalized (lowercased, punctuation and digits stripped).",
                )
            if rec["comment_truncated_upstream"]:
                append_note(
                    entry,
                    "Upstream scraper truncated additional_author_text at a second occurrence of 'characters'; remainder unavailable upstream.",
                )
            entry["dreamjournal_metadata"] = rec["metadata"]
            entry["machulsky61_source"] = rec["source"]
        elif did not in all_ids:
            new_entry: dict[str, Any] = {
                "record_id": f"dream_id_{did}",
                "title": None,
                "author": "9spaceking",
                "date": None,
                "date_text": None,
                "date_confidence": "not captured in machulsky61 scrape",
                "source_url": rec["dream_url"],
                "source_type": MACHULSKY_SOURCE_TYPE,
                "content_status": "machulsky61_full_text_normalized",
                "excerpt_truncated": False,
                "content": rec["content"],
            }
            if rec["additional_author_text"]:
                new_entry["additional_author_text"] = rec["additional_author_text"]
            notes = (
                "Title and date were not captured by the upstream scraper; dream_id order does not "
                "reliably indicate dream date. " + NORMALIZATION_NOTE
            )
            if rec["comment_truncated_upstream"]:
                notes += (
                    " Upstream scraper truncated additional_author_text at a second occurrence of "
                    "'characters'; remainder unavailable upstream."
                )
            new_entry["notes"] = notes
            new_entry["dreamjournal_metadata"] = rec["metadata"]
            new_entry["machulsky61_source"] = rec["source"]
            new_entry["source_observed_at"] = RETRIEVED_AT
            entries.append(new_entry)
            all_ids.add(did)
            added_new += 1

    out["dataset_version"] = 2
    out["title"] = (
        "Publicly indexed, Wayback-archived, and machulsky61-scraped Dream Journal data for 9spaceking"
    )
    out["retrieval_method"] = (
        "Search-engine index snippets, Internet Archive captures, and machulsky61/Dream-Journal "
        "public scrape DataFrames (Data/limp1.pickle and Data/limp2.pickle)"
    )
    out["scope"] = (
        "Best-effort partial backup combining search-indexed text, archived profile excerpts, "
        "archived dream-list metadata, and 801 scraped entries (dream_id 197621-213404) from "
        "machulsky61/Dream-Journal (41 merged into existing records, 760 appended)."
    )

    new_limitations = [
        (
            "Records sourced from machulsky61/Dream-Journal (content_status='machulsky61_full_text_normalized') "
            "were preprocessed by the upstream NLP pipeline: all text is lowercased, all punctuation was "
            "stripped (occasionally joining words across inline HTML tags, e.g. 'thenew laneincredibly', "
            "or leaving HTML entity fragments like 'quot'), and all digits were deleted (years, numbers, scores)."
        ),
        (
            "The machulsky61 scrape captured neither dream titles nor dream dates; the 760 appended records "
            "therefore have null title/date. dream_id order does not reliably indicate date on dreamjournal.net."
        ),
        (
            "Upstream's HTML parser split 29 of the 801 rows mid-sentence on the bare words 'themes', "
            "'characters', or 'activities'. Those fragments were rejoined with the literal split word "
            "(recorded in machulsky61_source.rejoined_columns). In dream_id 205388, additional_author_text "
            "was also cut at a second 'characters' whose remainder is absent upstream. Misrouted "
            "'activities ... add l' tag soup was separated back into activities."
        ),
        (
            "In upstream metadata, -1 sentinels were normalized to null. Upstream 'cohesion' is 1 on "
            "724 of 801 rows (likely an upstream scraping artifact) and should be treated cautiously."
        ),
    ]
    for lim in new_limitations:
        if lim not in out["limitations"]:
            out["limitations"].append(lim)

    sources = out.setdefault("sources", {})
    sources["machulsky61"] = {
        "repo": REPO_URL,
        "commit": COMMIT,
        "commit_date": COMMIT_DATE,
        "files": UPSTREAM_PICKLES,
        "retrieved_at": RETRIEVED_AT,
        "license": "MIT (Copyright (c) 2024 Joaquin Machulsky; upstream repository LICENSE)",
        "upstream_9spaceking_rows": len(repaired),
        "upstream_dream_id_min": min(int(r["dream_id"]) for r in repaired),
        "upstream_dream_id_max": max(int(r["dream_id"]) for r in repaired),
        "overlapping_local_entries": replaced + kept_original,
        "overlaps_content_replaced": replaced,
        "overlaps_original_content_kept": kept_original,
        "overlaps_with_additional_comments": overlaps_with_comments,
        "new_entries_appended": len(repaired) - (replaced + kept_original),
        "upstream_split_rows_repaired": len(set(DREAM_SPLITS) | set(COMMENT_SPLITS)),
    }
    run_stats = {
        "replaced_this_run": replaced_this_run,
        "appended_this_run": added_new,
    }
    return out, run_stats


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--rows-json", type=Path, help="Pre-extracted upstream 9spaceking rows JSON")
    src.add_argument("--pickle-dir", type=Path, help="Directory containing limp1.pickle and limp2.pickle")
    src.add_argument("--download", action="store_true", help="Download pinned pickles via GitHub API")
    parser.add_argument("--cache-dir", type=Path, default=Path("/tmp/machulsky-dj"))
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "9spaceking-dreams-indexed.json",
    )
    parser.add_argument("--output", type=Path, help="Output path (defaults to in-place update of --dataset)")
    args = parser.parse_args()

    if args.rows_json:
        upstream_rows = json.loads(args.rows_json.read_text(encoding="utf-8"))
        for row in upstream_rows:
            row["dream_id"] = str(int(float(row["dream_id"])))
            sp = str(row.get("source_pickle") or "limp1.pickle")
            row["source_pickle"] = sp if sp.startswith("Data/") else f"Data/{os.path.basename(sp)}"
    else:
        pickle_dir = args.pickle_dir or args.cache_dir
        upstream_rows = extract_rows_from_pickles(pickle_dir, download=args.download)

    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    merged, run_stats = merge_dataset(dataset, upstream_rows)
    print(json.dumps({**merged["sources"]["machulsky61"], "run_summary": run_stats}, indent=2))

    output = args.output or args.dataset
    output.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(merged['entries'])} entries to {output}")


if __name__ == "__main__":
    main()
