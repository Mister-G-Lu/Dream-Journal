#!/usr/bin/env python3
"""Build the navigable L2–L4 review from its compact, lossless batch archive.

The original reports, including full per-record inventories, live in the ZIP.
This report keeps discussions and decisions while omitting bulky inventories
and tables of already-applied L2 edits; see the ZIP for complete, byte-for-byte
source documents.
"""
import argparse
import re
import sys
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'reports' / 'archive' / 'l2-l4-review-history.zip'
OUTPUT = ROOT / 'reports' / 'l2-l4-review.md'
BATCHES = (
    ('five-star-higher-level-review.md', 'initial-proposals', 'Initial proposals and decisions'),
    ('five-star-l2-l4-review.md', 'five-star-review', 'All five-star records'),
    ('draft-reconstructions-l2-l4-review.md', 'draft-reconstructions-follow-up', '52 spreadsheet-draft reconstructions'),
    ('author-follow-up-unknown-values-l2-l4.md', 'author-unknown-values', 'Author follow-up: unknown values and readings'),
    ('recent-100-l2-l4-review.md', 'newest-100', 'Newest 100 records'),
    ('next-100-text-l2-l4-review.md', 'next-100-text', '100 additional text-bearing records'),
    ('undated-156-l2-l4-review.md', 'undated-156', '156 undated text-bearing records'),
    ('undated-next-200-l2-l4-review.md', 'undated-200', '200 additional text-bearing records'),
    ('remaining-310-text-l2-l4-review.md', 'remaining-310', 'Remaining 310 text-bearing records'),
)


def build_review():
    intro = '''# L2–L4 editorial review

This is the consolidated, navigable review. Each batch is a historical snapshot;
read later batches and author follow-ups before acting on earlier proposals.
It retains the batch discussions, author decisions, open questions, source
limitations and coverage caveats. Applied L2 edit tables and per-record
inventories are in the original documents. For these complete originals,
download the [lossless review history](archive/l2-l4-review-history.zip); its
Markdown files are unchanged snapshots from before consolidation. Extract it to
browse the original files; links to other repository files retain their original
relative paths. Dream content and the reader-facing site have not been changed
by this consolidation.

**Editorial rules:** L2 grammar fixes at confidence ≥0.80 may be published; L3
recasts require human review; L4 factual restorations require human review and
cited evidence. Missing values are not inferred, and `<unknown>` markers do not
claim a recovered fact. The [L0/L1 queue](readable-edition-review.md) remains
separate. Its active question queue is now closed (**0 fields / 0 questions**);
see the current [readable-edition review](readable-edition-review.md) and the
[resolutions log](../data/9spaceking-dreams-readable-resolutions.json). The 884
text-bearing records have coverage across these passes. The follow-up also reads
all 52 local spreadsheet-draft reconstructions line by line;
no nonempty prose fields remain outside the review passes in the current archive.
This coverage does not mean source originals were all recovered or the spreadsheet
drafts were verified against originals. The 153 records without prose still need
source recovery before a text review is possible. Undated records are in display order, not proven chronology.

## Batches

'''
    intro += ''.join(f'- [{label}](#{anchor}) (`{name}` in the history ZIP)\n'
                     for name, anchor, label in BATCHES)
    intro += '\n---\n\n'
    replacements = {name: '#' + anchor for name, anchor, _ in BATCHES}
    with ZipFile(ARCHIVE) as history:
        if set(history.namelist()) != {name for name, _, _ in BATCHES}:
            raise ValueError('History ZIP has unexpected or missing files')
        for name, anchor, label in BATCHES:
            text = history.read(name).decode('utf-8')
            # The full inventory remains available in the compressed original.
            text = text.split('\n## Per-record inventory\n', 1)[0].rstrip()
            # Already-applied edit tables are preserved verbatim in the ZIP;
            # keep the surrounding summaries and human-review tables here.
            parts = re.split(r'(?=^## )', text, flags=re.M)
            for index, part in enumerate(parts):
                if re.match(r'^## (?:L2\b|Applied L2\b)', part):
                    parts[index] = re.sub(
                        r'(?m)^\|[^\n]*\|\n(?:\|[^\n]*\|\n)+',
                        '*The table of applied edits is preserved in the original* '
                        f'`{name}` *in the history ZIP.*\n', part)
            text = ''.join(parts)
            text = re.sub(r'^# .+\n', '', text, count=1)
            text = re.sub(r'^(#{2,3}) ', lambda match: '#' + match.group(0), text, flags=re.M)
            text = text.replace('five-star-l2-l4-review.md#l4-archived-decisions', '#l4-archived-decisions')
            for old, new in replacements.items():
                text = text.replace('](' + old + ')', '](' + new + ')')
            text = text.replace('The inventory below accounts', 'The archived per-record inventory accounts')
            if name == 'five-star-l2-l4-review.md':
                text = text.replace('### L4: archived decisions', '<a id="l4-archived-decisions"></a>\n### L4: archived decisions')
            if name == 'author-follow-up-unknown-values-l2-l4.md':
                text = text.replace(
                    'The queue now contains **46 fields / 51 questions**.',
                    'At that historical checkpoint, the queue contained **46 fields / 51 questions**; '
                    'later author follow-ups have closed it to **0 fields / 0 questions**.'
                )
            intro += f'<a id="{anchor}"></a>\n## {label}\n\n{text}\n\n'
            intro += f'*Complete original: `{name}` in the [history ZIP](archive/l2-l4-review-history.zip).*\n\n---\n\n'
    return intro.rstrip() + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    text = build_review()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding='utf-8') != text:
            print('L2–L4 review is out of date', file=sys.stderr)
            return 1
        print('L2–L4 review is up to date')
        return 0
    OUTPUT.write_text(text, encoding='utf-8')
    print(f'Wrote {OUTPUT.relative_to(ROOT)} ({len(text.encode("utf-8"))} bytes)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
