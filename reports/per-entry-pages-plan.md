# Plan: static per-entry pages for the dream archive

**Status:** implemented on `arena/e5cc6f2d-dream-journal` (2026-12-09). Decisions taken: one site-wide OG image; the optional 404 page is included; `SITE_URL` stays `https://mister-g-lu.github.io/Dream-Journal`; the viewer gained a "Permalink" link and a "Browse all" tab. Measured after implementation: build 0.27 s, `--check` 0.44 s, `docs/` 8.2 MB apparent (4.1 MB in git), 96 Python tests and both jsdom suites green.
**Branch:** `arena/e5cc6f2d-dream-journal`
**Date:** 2026-12-09

## Goal

Give every dream a real, stable, shareable URL that a crawler, link preview,
archive bot, or reader without JavaScript can reach — without changing how the
interactive viewer works.

Today `docs/` is one `index.html` that renders all 1,037 entries client-side from
a 2 MB `entries.js`. Every dream therefore shares one URL (`index.html#dream=…`),
nothing unfurls when shared, and there is no crawl surface.

## Verdict: viable

Measured on the current data, not estimated:

| Question | Measurement | Consequence |
| --- | --- | --- |
| Do all entries have a unique, stable key? | **1,037 / 1,037 unique** in the built payload. The 3 homepage records without a `dream_id` already get stable slugs (`homepage_lolita`, `homepage_much-ado-about-something`, `homepage_more-kissy`); 3 direct entries use `local_<hash>`. | Permalinks are safe with **zero** data changes. |
| How big is the output? | Rendered prototype: **1.51 MB total**, median page **1.3 KB**, largest **6.3 KB**. | `docs/` grows ~2.7 MB → ~4.2 MB. Trivial for Pages. |
| Does the build stay fast? | Current build **0.14 s**; full `--check` **0.13 s** (it rebuilds to a temp dir and byte-compares). | Even at ~100 ms/1,000 pages, `--check` stays ≈ 0.2 s. No CI risk. |
| Is the build deterministic? | Two builds to different temp dirs are **byte-identical** (8/8 files). | `is_stale()`'s file-set + byte comparison keeps working unchanged. |
| Does the app break under `/dreams/<id>/`? | All internal links are hash-based; CSS has **no `url()` assets**; only 2 script tags, both relative. | Pages can live in a subdirectory and link back with `../../#dream=…`. |
| Is escaping a real risk? | The prose contains literal `<unknown>`, `<my full name>`, `<my first name>` markers. Prototype escapes them: **0 raw, 1 escaped**, no stray tags. | `html.escape` is mandatory, and there is a test to prove it. |

## Non-goals

- No framework, no build tooling, no new dependencies (Python stdlib only).
- No change to the viewer's routing, filters, search, or `file://` support.
- No sitemap entries for states that are not real pages.
- No touching the archive or readable-edition data.

## Design

### URL scheme

```
docs/dreams/dream_id_215117/index.html      → /Dream-Journal/dreams/dream_id_215117/
docs/dreams/homepage_lolita/index.html      → /Dream-Journal/dreams/homepage_lolita/
docs/dreams/index.html                      → /Dream-Journal/dreams/  (browse-by-year index)
docs/sitemap.xml
docs/robots.txt
docs/404.html
docs/favicon.svg
docs/apple-touch-icon.png
docs/og-default.png
```

Directory-per-entry keeps the existing `--check` model unchanged (a flat file
`dreams/<id>.html` also works identically; choose directory form so future
assets like per-entry images can sit beside the page).

**Deliberately unchanged:** the viewer keeps `#dream=<record_id>` hashes. Hash
URLs are never sent to a server, so there is no duplicate-content risk, and
changing the router — and everything the jsdom/Playwright suites pin — would be
the risky part. A `<link rel="canonical">` on the viewer plus a "Permalink" link
on each detail page makes the static page the canonical target.

### What each page contains

Server-rendered from the same payload the app uses (so the readable edition is
the default text, never the raw archive):

1. `<title>` — `{title} – 9spaceking's Dream Journal`
2. `<meta name="description">` — first ~155 chars of the entry's text, stripped
   of the `<unknown>` markers; falls back to a provenance sentence for the 153
   entries with no text.
3. Canonical, OG, and Twitter tags (see below).
4. `<article>`: `<h1>` title, date or `Undated`, dream ID, badges (5/5, score,
   content status), the dream body as escaped paragraphs, author comments,
   and a short **provenance block** reusing the existing status notes (e.g.
   "Reconstruction from the spreadsheet — not the original text").
5. A prominent **"Open in the interactive archive →"** link to
   `../../#dream=<record_id>`, which is also the only navigation the page needs.
6. A small footer line: source link, and "part of a 1,037-entry public backup".

Entries with no prose (153) still get a page — title, date, status, and an
explicit "no dream text was recovered" note. They are real entries and deserve
real URLs, and they are the ones a reader is most likely to search for.

The 3 format-break entries (SCP log, pseudo-code, lipogram) need their line
structure preserved. Their stored text has no newlines, so v1 renders paragraphs
only; adding `<pre>` handling is a follow-up once the original line breaks are
recovered (they are not in the data).

### Metadata

Per page: `og:type=article`, `og:title`, `og:description`, `og:url`,
`og:site_name`, `og:image` (default image), `twitter:card=summary`.
Per site: `theme-color`, `favicon.svg`, `apple-touch-icon.png`,
`application/ld+json` on the index only (`Dataset`, with name/description/
license/url — not `CreativeWork` per entry, to avoid implying we own the text).

**Decision needed:** per-entry `og:image`. Generating 1,037 images would add
~2–4 MB and require a generator. v1 uses one site-wide image showing the name,
entry count, and "public backup"; per-entry images are explicitly out of scope.

### Sitemap, robots, 404

- `sitemap.xml`: `/`, `/dreams/`, and one `<url>` per entry with
  `<lastmod>` from the build date. 1,039 URLs, ~90 KB uncompressed.
- `robots.txt`: `Allow: /` plus `Sitemap: https://mister-g-lu.github.io/Dream-Journal/sitemap.xml`.
- `404.html`: friendly "this dream ID isn't in the backup", with a search box
  that redirects into the app (`/#q=<term>`). Pages already serves it for
  `custom_404` (currently `false`).

**Base URL:** `https://mister-g-lu.github.io/Dream-Journal` is hard-coded as a
`SITE_URL` constant in the build script (with a `--site-url` override for local
preview). Moving to a custom domain later is a one-line change plus rebuild.

### Code shape

All additions stay inside `scripts/build_static_site.py` — no new script, so
`--check` keeps guarding everything:

```
KEEP/get payload  ──►  build()  ──►  index.html, app.js, style.css, data/<digest>/entries.js   (today)
                                   └► dreams/<id>/index.html × 1,037     (new)
                                   └► dreams/index.html                   (new)
                                   └► sitemap.xml, robots.txt, 404.html   (new)
                                   └► favicon.svg, apple-touch-icon.png, og-default.png (new)
```

New functions: `entry_slug()`, `render_entry_page()`, `render_dreams_index()`,
`render_404()`, `render_sitemap()`, `page_description()`. Reuse `build_payload`
so there is exactly one definition of "the text a reader sees".

`is_stale()` already compares the full file set and every byte, so per-entry
pages, the sitemap and the icons are guarded automatically with **no change** to
the check logic.

### Template duplication

The page shell is new HTML, so it needs its own CSS. To avoid a second
stylesheet drifting from `style.css`, pages load `../../style.css` and add one
`<style>` block (or a `dream-page.css`) for the few print/reading rules. Reuse
the existing palette tokens (`:root` variables) so light/dark mode and `<meta
name="color-scheme">` work without new code.

## Risks and mitigations

| Risk | Likelihood | Mitigation |
| --- | --- | --- |
| Rot: pages silently go stale | Medium | `is_stale()` already covers them; add an explicit test asserting page count = entry count and that `sitemap.xml` has 1,039 `<loc>`s. |
| Escaping bug leaks `<unknown>` markers or worse | Low | `html.escape` on every interpolated string; dedicated test against `dream_id_199996` (carries `<my full name>`). |
| Name-redaction regression | Low | Existing `test_name_redaction_in_published_inputs` scans `docs/**/*.js` only; **extend it to `*.html` and `*.xml`** so pages and the sitemap are covered. |
| Existing tests break on new files | Low | `test_build_and_check` and `test_check_detects_any_changed_or_missing_output` use specific filenames, not exhaustive lists; `test_rebuild_drops_old_digests` asserts `len(data/)=1`, unaffected. Only `test_payload_defers_without_losing_execution_order` pins **exactly 2** script tags on `index.html` — the home page must not gain scripts. |
| Duplicate content dilutes search | Low | Canonical on the viewer; pages carry the canonical URL for the entry; 404 is `noindex`. |
| Build time creeps | Low | 0.14 s today; measure after; fail if `--check` exceeds ~2 s. |

## Work breakdown

| # | Step | Output | Verify |
| --- | --- | --- | --- |
| 1 | Add `SITE_URL`, `entry_slug()`, `page_description()` | helpers | unit tests for slug shape and description truncation |
| 2 | Add `render_entry_page()` + `dream-page.css` | one page | render `dream_id_215117`, `homepage_lolita`, a no-text stub, and `dream_id_199996` by hand and diff |
| 3 | Wire into `build()`; also emit `dreams/index.html` | 1,037 pages | page count == entry count |
| 4 | Add `sitemap.xml`, `robots.txt`, `404.html` | crawl surface | 1,039 `<loc>`; valid XML |
| 5 | Add `favicon.svg`, `apple-touch-icon.png`, `og-default.png` + head tags | sharing | tags present in every page; images render |
| 6 | Extend the redaction test to `*.html`/`*.xml`; add page tests | tests | full suite green |
| 7 | Rebuild `docs/`, run all guards, run jsdom suites | commit | `--check`, `--verify`, 88+ tests |
| 8 | Update README (layout table, "Viewing the journal", next steps) | docs | README matches behaviour |

Estimated diff: ~350–450 lines of Python + ~80 lines CSS + ~40 lines tests; no
data changes; ~1,040 new files under `docs/`.

## Decisions I need from you

1. **Per-entry OG images** — site-wide default (my recommendation, v1) or
   generated per entry?
2. **"Permalink" in the app** — add a small link on each detail view that
   points to its static page (recommended), or leave the app untouched?
3. **Base URL** — confirm `https://mister-g-lu.github.io/Dream-Journal`, or
   point `SITE_URL` at a custom domain now?
4. **Optional `404.html` on Pages** — Pages already serves it for `/docs`; no
   repo setting change is needed, so this is free.

## What this does *not* fix

It does not recover the 153 missing texts, the 763 unverified titles, or the 736
missing dates; every page states its own provenance instead. It does not speed
up first load — the 2 MB payload is unchanged and is the separate priority-2
item.
