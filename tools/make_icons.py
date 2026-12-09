#!/usr/bin/env python3
"""Regenerate the site icons. One-off tool: the outputs are committed.

    pip install pillow
    python3 tools/make_icons.py

Writes ``web/assets/favicon.svg`` (text, no dependency), plus
``web/assets/apple-touch-icon.png`` and ``web/assets/og-default.png``.
``build_static_site.py`` copies ``web/assets/`` into ``docs/assets/``; the
build itself needs only the standard library.
"""
from __future__ import annotations

from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / 'web' / 'assets'

INK = (36, 33, 51)        # near-black plum
NIGHT = (24, 22, 38)
PLUM = (108, 84, 168)
GOLD = (214, 168, 74)
CREAM = (247, 243, 232)

FAVICON_SVG = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" role="img" aria-label="9spaceking's Dream Journal">
  <rect width="64" height="64" rx="14" fill="#{NIGHT[0]:02x}{NIGHT[1]:02x}{NIGHT[2]:02x}"/>
  <path d="M42 20a14 14 0 1 0 0 24 16 16 0 1 1 0-24z" fill="#{CREAM[0]:02x}{CREAM[1]:02x}{CREAM[2]:02x}"/>
  <circle cx="20" cy="18" r="2.2" fill="#{GOLD[0]:02x}{GOLD[1]:02x}{GOLD[2]:02x}"/>
  <circle cx="48" cy="46" r="1.7" fill="#{GOLD[0]:02x}{GOLD[1]:02x}{GOLD[2]:02x}"/>
  <circle cx="14" cy="40" r="1.3" fill="#{PLUM[0]:02x}{PLUM[1]:02x}{PLUM[2]:02x}"/>
</svg>
'''


def draw_mark(size: int) -> 'Image':
    """Crescent + sparkles, drawn from scratch (no font, no external file)."""
    from PIL import Image, ImageDraw

    # Draw large, then downscale: cheap antialiasing.
    k = 4
    s = size * k
    img = Image.new('RGB', (s, s), NIGHT)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s // 5, fill=NIGHT)
    pad = s * 0.16
    # Crescent: cream disc minus an offset night disc.
    d.ellipse([pad, pad, s - pad, s - pad], fill=CREAM)
    ox = s * 0.30
    d.ellipse([pad + ox, pad - s * 0.05, s - pad + ox, s - pad - s * 0.05], fill=NIGHT)
    # Sparkles.
    r = s * 0.035
    for cx, cy, col in ((0.30, 0.27, GOLD), (0.76, 0.72, GOLD), (0.22, 0.63, PLUM)):
        d.ellipse([s * cx - r, s * cy - r, s * cx + r, s * cy + r], fill=col)
    return img.resize((size, size), Image.LANCZOS)


def _fit_font(path: str, text: str, max_width: int, sizes=(66, 62, 58, 54, 50, 46, 44, 40)) -> 'ImageFont':
    from PIL import ImageFont
    for size in sizes:
        try:
            font = ImageFont.truetype(path, size)
        except OSError:
            raise
        if font.getbbox(text)[2] - font.getbbox(text)[0] <= max_width:
            return font
    return ImageFont.truetype(path, sizes[-1])


def draw_og() -> 'Image':
    """1200x630 social card: night sky, crescent, starfield, gold rules, title.

    Uses a system serif when one exists (DejaVu ships on most Linux images) and
    measures the headline so it can never overflow; falls back to an icon-only
    card when no font is available, so the committed PNG stays reproducible.
    """
    from PIL import Image, ImageDraw

    W, H = 1200, 630
    img = Image.new('RGB', (W, H), NIGHT)
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / H
        d.line([(0, y), (W, y)], fill=(
            int(NIGHT[0] + (PLUM[0] - NIGHT[0]) * 0.20 * k),
            int(NIGHT[1] + (PLUM[1] - NIGHT[1]) * 0.20 * k),
            int(NIGHT[2] + (PLUM[2] - NIGHT[2]) * 0.20 * k)))

    # Deterministic starfield (no RNG, so rebuilds are byte-identical).
    for i in range(120):
        x = (i * 487) % W
        y = (i * 233 + i * i * 7) % H
        if 430 < x < 1160 and 200 < y < 460:
            continue
        rr = 1 + (i % 3)
        d.ellipse([x, y, x + rr, y + rr], fill=GOLD if i % 7 == 0 else CREAM)

    # Crescent: a small night disc carves the shape but never matches the
    # gradient exactly, so it is covered afterwards. Done by drawing the moon
    # from an explicit mask instead.
    from PIL import Image as _Image
    ccx, ccy, R = 250, 330, 150
    disc = _Image.new('L', (2 * R, 2 * R), 0)
    ImageDraw.Draw(disc).ellipse([0, 0, 2 * R - 1, 2 * R - 1], fill=255)
    cut = _Image.new('L', (2 * R, 2 * R), 0)
    ImageDraw.Draw(cut).ellipse([82, -22, 2 * R + 82, 2 * R - 22], fill=255)
    crescent = _Image.eval(disc, lambda v: v)
    crescent.paste(0, (0, 0), cut)
    layer = _Image.new('RGB', (2 * R, 2 * R), CREAM)
    img.paste(layer, (ccx - R, ccy - R), crescent)
    for cx, cy, rr, col in ((250, 128, 5, GOLD), (104, 505, 4, PLUM), (408, 492, 6, GOLD)):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=col)

    d.line([(470, 214), (1128, 214)], fill=GOLD, width=3)
    d.line([(470, 438), (1128, 438)], fill=GOLD, width=3)

    serif = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
    sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    try:
        head = _fit_font(serif, "9spaceking's Dream Journal", 640)
        sub = _fit_font(sans, 'A public backup \u00b7 1,037 dreams \u00b7 searchable full text', 640, (30, 28, 26, 24))
        head_box, sub_box = head.getbbox("9spaceking's Dream Journal"), sub.getbbox('A public backup \u00b7 1,037 dreams \u00b7 searchable full text')
        head_h = head_box[3] - head_box[1]
        d.text((478, 300 - head_h // 2), "9spaceking's Dream Journal", font=head, fill=CREAM)
        d.text((482, 372), 'A public backup \u00b7 1,037 dreams \u00b7 searchable full text', font=sub, fill=GOLD)
    except OSError:
        pass  # icon-only card on images without fonts
    return img


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / 'favicon.svg').write_text(FAVICON_SVG, encoding='utf-8')
    draw_mark(180).save(ASSETS / 'apple-touch-icon.png', optimize=True)
    draw_og().save(ASSETS / 'og-default.png', optimize=True)
    for name in ('favicon.svg', 'apple-touch-icon.png', 'og-default.png'):
        print(f'{name}: {(ASSETS / name).stat().st_size:,} bytes')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
