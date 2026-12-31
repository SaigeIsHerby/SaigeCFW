#!/usr/bin/env python3
"""Draws the two boot screen pictures (256x192 PNG) shown by the "title" component.

    python3 make_bootscreen.py --name "My CFW" <source>/title/nitrofiles/graphics

Needs Pillow with Raqm (included in its normal pip install). Rebuild "title" afterwards.
"""
import argparse
import io
from pathlib import Path
from fontTools.ttLib import TTFont
from logo import emblem, shrink
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 256, 192
FEATURES = []
HERE = Path(__file__).resolve().parent

def font(size, weight):
    t = TTFont(HERE / f"nunito/nunito-latin-{800 if weight == 'ExtraBold' else 600}-normal.woff2"); t.flavor = None
    b = io.BytesIO(); t.save(b); b.seek(0)
    return ImageFont.truetype(b, size)

def fit(text, size, weight, width):
    """Largest font up to `size` at which `text` fits in `width` pixels."""
    while size > 10 and font(size, weight).getlength(text, features=FEATURES) > width:
        size -= 1
    f = font(size, weight)
    if f.getlength(text, features=FEATURES) > width:
        raise SystemExit(f'"{text}" is too long for the screen')
    return f

def glow(cx, cy, radius, color):
    """Black screen with a soft round glow."""
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius / 2.5))
    return Image.composite(Image.new("RGB", (W, H), color), Image.new("RGB", (W, H)), mask)

def text(im, y, s, f, color):
    ImageDraw.Draw(im).text((W / 2, y), s, font=f, fill=color, anchor="mm", features=FEATURES)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", type=Path, help="folder for cfw_top.png and cfw_bottom.png")
    p.add_argument("--name", default="SaigeCFW", help="top screen")
    p.add_argument("--credit", default="SaigeIsHerby", help='bottom screen, after "made by"')
    a = p.parse_args()

    # The console icons fly in around the edges, so the emblem and name stay between y=42 and y=120.
    top = glow(W // 2, 78, 62, (20, 50, 200))
    e = shrink(emblem(46, (60, 120, 255), (80, 40, 220)), 46)
    top.paste(e, (105, 42), e)
    text(top, 107, a.name, fit(a.name, 30, "ExtraBold", 236), "white")
    top.save(a.out / "cfw_top.png", optimize=True)

    bottom = glow(W // 2, 90, 50, (12, 30, 120))
    text(bottom, 70, "made by", font(15, "Medium"), (170, 190, 255))
    text(bottom, 97, a.credit, fit(a.credit, 30, "ExtraBold", 236), "white")
    # Upstream shows its copyright line here; keep it (GPL-3.0).
    for y, line in ((162, "Based on TWiLight Menu++"), (176, "2017-2026 Rocket Robz")):
        text(bottom, y, line, font(12, "Medium"), (150, 150, 160))
    bottom.save(a.out / "cfw_bottom.png", optimize=True)

main()
