#!/usr/bin/env python3
"""Recolours the parts of the menu that a theme can't reach, to match SaigeCFW's deep blue.

    python3 make_matching.py gfx <src>      DS Classic Menu, manual top bar, picture viewer (run once, on upstream's pictures)
    python3 make_matching.py manual <src>   the manual's pages, after pages.7z is unpacked in manual/nitrofiles

Needs Pillow, numpy and scipy. Upstream's drawings are kept, only their colours change.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

LINE, LIGHT, FACE, MID, INK = (70, 110, 255), (170, 190, 255), (12, 24, 96), (44, 76, 200), (236, 241, 255)
KEY = (255, 0, 255)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 2

def ramp(l, stops):
    xs = [s[0] for s in stops]
    return np.stack([np.interp(l, xs, [s[1][i] for s in stops]) for i in range(3)], -1)

# light paper with dark ink becomes dark blue with light ink
INVERT = [(0, INK), (90, LIGHT), (150, MID), (200, (24, 46, 150)), (255, FACE)]

def grey(a, limit=24):
    a = a.astype(int)
    return a.max(-1) - a.min(-1) <= limit

def invert(rgb, stops=INVERT):
    out = rgb.copy()
    g = grey(rgb)
    out[g] = ramp(rgb.mean(-1)[g], stops).round().astype("uint8")
    return out

def recolour(path, stops=INVERT, box=None, also=None):
    im = Image.open(path)
    alpha = im.convert("RGBA").getchannel("A") if im.mode != "RGB" else None
    a = np.array(im.convert("RGB")); key = (a == KEY).all(-1)
    region = np.zeros(key.shape, bool)
    x0, y0, x1, y1 = box or (0, 0, im.width, im.height)
    region[y0:y1, x0:x1] = True
    b = invert(a, stops)
    if also: b = also(a, b)
    b[key | ~region] = a[key | ~region]
    out = Image.fromarray(b)
    if alpha is not None and alpha.getextrema()[0] < 255: out.putalpha(alpha)
    out.save(path)

def bar(h, w=256):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array((10, 18, 72)) * (1 - t) + np.array((4, 8, 34)) * t
    a = np.repeat(a, w, 1); a[-1] = (40, 70, 190)
    return a

def glow(cy, radius, colour, squash):
    y, x = np.mgrid[0:192, 0:256]
    t = np.clip(1 - np.hypot(x - 128, (y - cy) / squash) / radius, 0, 1); t = t * t * (3 - 2 * t)
    return t[..., None] * np.array(colour)

def to15(a):
    h, w = a.shape[:2]
    d = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w, None]
    return (np.clip(a + d, 0, 255).astype(int) & 0xF8).astype("uint8")

def gfx(src):
    q = src / "quickmenu"
    frame = [(0, LINE)] + INVERT[1:]                      # outline of the boxes
    for n in ("iconbox", "iconbox_pressed"): recolour(q / f"gfx/{n}.png", frame)
    for n in ("pictochat", "pictochat_jp", "dlp_icons", "icon_settings", "icon_settings_away", "icon_dscard", "icon_gbamode"):
        recolour(q / f"gfx/{n}.png")
    # the manual's green button turns blue, the others keep their colours
    recolour(q / "gfx/cornericons.png", box=(0, 96, 32, 128), also=lambda a, b: np.where((a[..., 1:2].astype(int) - a[..., 2:3] > 24), a[..., [0, 0, 1]], a))
    def days(a, b):                                      # weekend columns
        light = a.min(-1) > 110
        b = b.copy()
        b[17:32][(abs(a[17:32].mean(-1) - 105) < 30) & grey(a[17:32])] = MID     # behind the white day names
        b[light & (a[..., 0].astype(int) - a[..., 1] > 24)] = (78, 16, 56)
        b[light & (a[..., 2].astype(int) - a[..., 0] > 24)] = (28, 60, 176)
        return b
    for n in ("calendar", "calendarbig"): recolour(q / f"nitrofiles/graphics/calendar/{n}.png", also=days)
    recolour(q / "nitrofiles/graphics/clock.png")
    m = Image.new("RGB", (13, 13), LIGHT); ImageDraw.Draw(m).rectangle((1, 1, 11, 11), fill=(48, 84, 230)); m.save(q / "nitrofiles/graphics/calendar/marker.png")
    Image.fromarray(to15(bar(16))).save(q / "nitrofiles/graphics/topbar.png")
    # backgrounds: these are used when the chosen theme has none of its own
    base = glow(96, 150, (14, 34, 140), 0.75)
    Image.fromarray(to15(base)).save(q / "nitrofiles/graphics/topbg.png")
    base[:22] = bar(22)
    Image.fromarray(to15(base)).save(q / "nitrofiles/graphics/bottombg.png")

    # manual top bar: same picture, new palette (its size is fixed in the code)
    p = src / "manual/nitrofiles/graphics/topbar.gif"
    d = bytearray(p.read_bytes()); n = 2 << (d[10] & 7)
    lum = [sum(d[13 + 3 * i:16 + 3 * i]) / 3 for i in range(n)]
    for i in range(4): d[13 + 3 * i:16 + 3 * i] = bytes(int(v) for v in ramp(np.array([lum[i]]), [(197, (4, 8, 34)), (247, (10, 18, 72))])[0])
    p.write_bytes(d)

    # picture viewer: glow with a "Back" tab at the bottom left, where it can be tapped
    im = Image.fromarray(to15(glow(84, 130, (14, 34, 140), 0.75))); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((-8, 169, 79, 200), 7, fill=(16, 32, 128), outline=LINE, width=2)
    im.quantize(200, dither=Image.Dither.NONE).save(src / "imageview/nitrofiles/graphics/bg.gif", interlace=False)

def page(path):
    from scipy import ndimage as nd
    a = np.array(Image.open(path).convert("RGB")); lum = a.mean(-1); g = grey(a)
    # the striped page around the panels: large areas of its dark greys
    lab, n = nd.label(g & (lum > 48) & (lum < 72), np.ones((3, 3)))
    size = np.bincount(lab.ravel()); size[0] = 0
    paper = (size > 400)[lab]
    # what is left is panels, and logos that lie on the paper: panels are mostly light grey
    lab, n = nd.label(~paper, np.ones((3, 3)))
    light = np.bincount(lab.ravel(), (g & (lum > 196) & (lum < 216)).ravel()); size = np.bincount(lab.ravel()); 
    ok = (light > 0.5 * size) & (size > 1500); ok[0] = False
    panel = ok[lab]
    f = a.astype(float)
    out = ramp(lum, [(0, (0, 0, 0)), (57, (2, 4, 20)), (64, (4, 8, 30)), (120, (70, 84, 140)), (255, (255, 255, 255))])
    out[~g] = f[~g]
    inv = ramp(lum, [(0, (255, 255, 255)), (110, LIGHT), (165, MID), (205, (14, 28, 108)), (255, (22, 40, 140))])
    # The text has coloured edges (subpixel smoothing) that cancel out over a few pixels. Swap paper
    # and ink for each colour by itself there, and keep the hue only where something really is coloured.
    chroma = np.stack([f[..., 0] - f[..., 1], f[..., 2] - f[..., 1]], -1)
    g = np.abs(nd.uniform_filter(chroma, (3, 5, 1))).max(-1) < 22
    cover = np.clip(1 - f / 205, 0, 1)
    text = np.abs(chroma).max(-1) > 24
    inv = np.where(text[..., None], cover * 255 + (1 - cover) * np.array((14, 28, 108)), inv)
    # links: one blue, made light
    blue = nd.uniform_filter(f[..., 2] - f[..., 0], (3, 9)) > 24
    link = nd.binary_dilation((np.abs(f - (17, 68, 187)).max(-1) < 45) & blue, np.ones((9, 15))) & panel & blue
    red = np.clip(1 - f[..., 0] / 205, 0, 1)[..., None]
    inv = np.where(link[..., None], red * np.array((120, 175, 255)) + (1 - red) * np.array((14, 28, 108)), inv)
    g |= link
    # little pictures (they have white or colour in them) stay as they are
    pic = nd.binary_closing(panel & ~link & ((lum > 228) | ~g), np.ones((9, 9)))
    pic = nd.binary_fill_holes(pic); lab, n = nd.label(pic)
    for i, s in enumerate(nd.find_objects(lab), 1):
        if min(s[0].stop - s[0].start, s[1].stop - s[1].start) < 24: pic[lab == i] = False
    # coloured things in panels: lift the dark ones so that they read on blue
    c = f + np.clip(150 - lum, 0, 150)[..., None] * 0.75
    if path.name == "index.gif":                         # the green book on the cover
        green = ~panel & (f[..., 1] - f[..., 2] > 24) & (f[..., 1] - f[..., 0] > 24)
        out[green] = f[green][:, [0, 2, 1]] * (0.6, 1, 1)
    out[panel] = np.where(g[..., None], inv, np.clip(c, 0, 255))[panel]
    pic &= ~link
    out[pic] = f[pic]
    Image.fromarray(out.round().astype("uint8")).quantize(254, dither=Image.Dither.NONE).save(path, interlace=False)

if __name__ == "__main__":
    src = Path(sys.argv[2])
    if sys.argv[1] == "gfx": gfx(src)
    else:
        from multiprocessing import Pool
        with Pool() as p: p.map(page, sorted((src / "manual/nitrofiles/pages").rglob("*.gif")))
