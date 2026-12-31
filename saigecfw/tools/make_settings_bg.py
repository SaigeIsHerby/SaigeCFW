#!/usr/bin/env python3
"""Draws the SaigeCFW backgrounds of the settings app: make_settings_bg.py [--name SaigeCFW]  <src>/settings/gfx
Colour 16 is the plain background, 17 the selection bar and 18 its edge: settings/arm9/source/graphics/graphics.cpp uses these numbers."""
import argparse, io, math
from pathlib import Path
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
p = argparse.ArgumentParser(); p.add_argument("--name", default="SaigeCFW"); p.add_argument("out")
a = p.parse_args()
def nunito(weight, size):
    t = TTFont(Path(__file__).resolve().parent / f"nunito/nunito-latin-{800 if weight == 'ExtraBold' else 600}-normal.woff2"); t.flavor = None
    b = io.BytesIO(); t.save(b); b.seek(0); return ImageFont.truetype(b, size)
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
FIXED = [(0, 0, 24), (32, 72, 216), (112, 152, 255)]   # background, bar, bar edge
S = 8

def glow(cx, cy, rx, ry, color, base):
    im = Image.new("RGB", (256, 192)); px = im.load()
    for y in range(192):
        for x in range(256):
            t = max(0.0, 1 - math.hypot((x - cx) / rx, (y - cy) / ry)); t = t * t * (3 - 2 * t)
            px[x, y] = tuple(round(b + (c - b) * t) for b, c in zip(base, color))
    return im

def text(im, y, s, size, weight, fill):
    m = Image.new("L", (256 * S, 192 * S))
    ImageDraw.Draw(m).text((128 * S, y * S), s, font=nunito(weight, size * S), fill=255, anchor="mm")
    im.paste(fill, (0, 0), m.resize((256, 192), Image.LANCZOS))

def save(im, name):
    px = im.load()
    for y in range(192):
        for x in range(256):
            px[x, y] = tuple(min(255, int(c + BAYER[y % 4][x % 4] / 2)) & 0xF8 for c in px[x, y])
    if name == "top_bg":
        im = im.quantize(200, dither=Image.Dither.NONE).convert("RGB").point(lambda c: c & 0xF8)
    cols = sorted(set(im.getdata()) - set(FIXED)); assert len(cols) <= 230, len(cols)
    pal = [(255, 0, 255)] * 16 + FIXED + cols
    idx = {c: i for i, c in reversed(list(enumerate(pal)))}
    out = Image.new("P", (256, 192)); out.putpalette([v for c in pal for v in c]); out.putdata([idx[c] for c in im.getdata()])
    out.save(f"{a.out}/{name}.png"); print(name, len(pal), "colours")

top = glow(128, 52, 130, 62, (20, 50, 200), (0, 0, 8))
text(top, 46, a.name, 31, "ExtraBold", (255, 255, 255)); text(top, 73, "Settings", 14, "Medium", (170, 190, 255))
ImageDraw.Draw(top).line((24, 98, 231, 98), fill=(56, 88, 208))
save(top, "top_bg")
sub = Image.new("RGB", (256, 192), FIXED[0]); d = ImageDraw.Draw(sub)
for y in range(0, 22): d.line((0, y, 255, y), fill=(8, 16 + y // 2, 72 + y * 2))
d.line((0, 22, 255, 22), fill=(70, 110, 255))
for y in range(171, 192): d.line((0, y, 255, y), fill=(8, 28 - (y - 171) // 2, 112 - (y - 171) * 2))
d.line((0, 170, 255, 170), fill=(70, 110, 255))
save(sub, "sub_bg")
