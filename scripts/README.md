# `scripts/`

Standard-library Python 3.11+ only. Run everything from the repository root
(`python3 scripts/<name>.py`) — the scripts resolve `data/`, `web/` and `docs/`
relative to the repo, not to where you call them from.

The pipeline has three kinds of script. Keep that distinction in mind before
running anything, because the editorial stages rewrite the archive in place.

## 1. Build and guard (safe to run any time)

| Script | What it does |
| --- | --- |
| `build_static_site.py` | Emits `docs/` from `web/` + the dataset. `--check` exits 1 when `docs/` is stale. |
| `build_sync_manifest.py` | Regenerates the derived `data/9spaceking-dreams-sync-manifest.json`. `--check` guards it. |
| `readable_edition.py --verify` | Re-verifies all 1,071 prose fields against the immutable archive. |

These are the CI guards, run by `.github/workflows/checks.yml`:

```bash
python3 scripts/build_static_site.py --check
python3 scripts/build_sync_manifest.py --check
python3 scripts/name_untitled_dreams.py --check
python3 scripts/readable_edition.py --verify
```

## 2. Import and one-time provenance

| Script | What it does |
| --- | --- |
| `merge_machulsky61.py` | Merges the upstream pickle dump into the archive. Idempotent. Needs `pandas`/`numpy` with `--download`; `--rows-json` needs only the standard library. |
| `import_jimdo_and_timeline.py` | Enriches entries from `data/dream-timeline.json` + `data/jimdo-lore.json`. Never touches prose. Idempotent. |
| `label_five_star_dreams.py` | Applies the five-star spreadsheet labels and draft entries. Dry run by default; `--apply` writes, `--check` guards. |
| `import_entry.py` | Imports one **Add Entry** JSON download and rebuilds `docs/`. |

## 3. Editorial passes on prose (each rewrites `data/9spaceking-dreams-indexed.json`)

Run these **in this order**; each one assumes the previous stage already ran.
They are report-first: run without `--apply` to see the proposed diff.

| Order | Script | Scope |
| --- | --- | --- |
| 1 | `fix_normalization.py` | Reverses the upstream glued-word and stripped-apostrophe artefacts. |
| 2 | `spellcheck_entries.py` | Clear misspellings only. |
| 3 | `proofread_entries.py` | Mechanical spacing, capitalization, proper names, final punctuation. |
| 4 | `punctuate_entries.py` | Editorial sentence boundaries and punctuation, applied from a reviewed batch. |
| 5 | `readable_edition.py` | Maintains the derived readable edition overlay (`--apply`, `--verify`). |

`readable_edition.py` writes `data/9spaceking-dreams-readable.json` rather than
the archive, so it can be re-run without redoing the earlier stages.

## Analysis and one-off reports

| Script | What it does |
| --- | --- |
| `one_star_profile.py` | Profiles the 1/5 tier and scans unrated entries for its motifs. Writes nothing. |
| `tag_inferred_ratings.py` | Records the agent's inferred 1/5 shortlist in `inferred_rating`. `--clear` removes them. |
| `name_untitled_dreams.py` | Applies `data/9spaceking-dreams-agent-titles.json`. `--apply` to write, `--check` to guard. |

After any script that changes the archive or `web/`, rerun
`build_static_site.py` and commit the regenerated `docs/` in the same commit.
