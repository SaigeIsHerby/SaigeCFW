#!/usr/bin/env python3
"""Draws the SaigeCFW themes for the DSi-style games menu. Everything is drawn here, nothing is copied.

    python3 make_themes.py <theme name> <new folder> <source>/settings/gfx

build_themes.sh runs this for every theme and turns the pictures into the menu's formats.
Colours are in THEMES below. Needs Pillow with Raqm, numpy, and the Nunito font (npm @fontsource/nunito).
"""
import argparse, math
from pathlib import Path
import io
import numpy as np
from fontTools.ttLib import TTFont
from logo import emblem, shrink
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

WHITE = (255, 255, 255)

def h(s): return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))

# bg: screen gradient from top to bottom. blobs: soft lights (x, y, radius, colour) on the top screen.
# btn: buttons and game boxes. sel: the box around the chosen game. ink: text. dim: small text.
# tiles: Favourites, DS, GBA, ROM hacks, Other, Tools, Continue, File transfer
THEMES = {
    "Aurora": dict(bg=("0b1026", "10203a"), blobs=((40, 40, 150, "1fd1a5"), (215, 130, 150, "7a3ff2")), btn=("7a5cf5", "4a34b8"), sel=("4ff0c8", "17b99a"), selink="06231f",
        ink="ffffff", dim="9fb4d8", panel="141d3a", leaf="7ff5b8", tiles=("e0a030", "3d7bf0", "8a55ee", "e0527a", "6b7690", "22b07d", "12a5b0", "3a4870")),
    "Sage": dict(bg=("0e1a14", "16291f"), blobs=((60, 30, 150, "3f8f63"), (210, 150, 130, "8fae5a")), btn=("4f9d73", "2c6547"), sel=("c8f0a0", "8fc765"), selink="15301f",
        ink="f6fbf2", dim="a9c4ae", panel="16281e", leaf="d6f59a", tiles=("b98a34", "4a7f8f", "77699f", "b0604e", "6b7a70", "5c9a4a", "3c8a68", "33503f")),
    "Sunset": dict(bg=("2a1036", "4a1a3c"), blobs=((200, 150, 170, "ff7a3d"), (40, 40, 150, "8c2fd0")), btn=("f0683f", "b03060"), sel=("ffd76a", "ff9a3d"), selink="4a1a10",
        ink="fff8f0", dim="e0b0b8", panel="35143c", leaf="ffd76a", tiles=("e89a2c", "7a55d8", "b545b8", "e04848", "8a6478", "c96a38", "e0586a", "5a2c58")),
    "Sakura": dict(light=1, bg=("fff0f5", "ffdce8"), blobs=((40, 30, 150, "ffb3cd"), (220, 150, 150, "d9c2ff")), btn=("f58cb0", "d95f8c"), sel=("ff7aa8", "e0487f"), selink="ffffff",
        ink="5a2440", dim="a0607e", panel="fff6f9", leaf="b8f0c0", tiles=("e09a45", "7a8fe8", "a87ae0", "e8607f", "a08a98", "5fb58a", "ee7aa4", "c08aa8")),
    "Daylight": dict(light=1, bg=("f7f9fc", "e3e9f3"), blobs=((40, 30, 150, "bcd8ff"), (220, 150, 140, "cfe9f5")), btn=("4a90f0", "2f6cd8"), sel=("3f8cff", "1f5fe0"), selink="ffffff",
        ink="1c2738", dim="5c6a80", panel="ffffff", leaf="8ff0b0", tiles=("f0a020", "3b7ff0", "8a5cf0", "ee5a55", "8490a4", "26b070", "14a8c0", "66758f")),
    "Carbon": dict(bg=("0a0a0c", "121215"), blobs=((128, 96, 150, "2a2a32"),), btn=("4a4a55", "2c2c34"), sel=("ffffff", "d4d4de"), selink="101014",
        ink="ffffff", dim="9a9aa6", panel="18181d", leaf="ff5a5a", tiles=("33333b", "33333b", "33333b", "33333b", "33333b", "33333b", "c83c44", "24242a")),
}
T = None

def setup(name):
    """Colours that the drawings below share"""
    global T
    T = {k: h(v) if isinstance(v, str) else v for k, v in THEMES[name].items()}
    g = globals()
    T["bg"] = [h(c) for c in T["bg"]]; T["blobs"] = [(x, y, r, h(c)) for x, y, r, c in T["blobs"]]; T["tiles"] = [h(c) for c in T["tiles"]]
    light = T["light"] = T.get("light", 0)
    away = (0, 0, 0) if not light else (255, 255, 255)
    g["BTN_HI"], g["BTN_LO"] = map(h, T["btn"]); g["SEL_HI"], g["SEL_LO"] = map(h, T["sel"]); g["SEL_INK"] = T["selink"]
    g["BTN_MID"] = g["BLUE"] = mix(BTN_HI, BTN_LO, 0.7)
    g["LINE"] = mix(BTN_HI, WHITE, 0.15) if not light else mix(BTN_HI, WHITE, 0.1)
    g["LIGHT"] = mix(BTN_HI, WHITE, 0.7)
    g["PANEL"], g["INK"], g["DIMINK"] = T["panel"], T["ink"], T["dim"]
    g["BAR"] = mix(T["bg"][0], away, 0.28 if not light else 0.55)
    g["BARDIM"] = mix(BAR, INK, 0.25); g["DIM"] = mix(T["bg"][1], INK, 0.35); g["DIMLINE"] = mix(T["bg"][1], BTN_LO, 0.45)
    g["SUNK_A"], g["SUNK_B"] = mix(T["bg"][1], BTN_LO, 0.12), mix(T["bg"][1], BTN_LO, 0.28)
    g["SIDE"] = mix(T["bg"][1], (0, 0, 0), 0.45 if not light else 0.14)

KEY = (255, 0, 255)       # transparent
S = 8                     # drawn this many times larger, then scaled down
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
FEATURES = []

args = None

def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))

FONTS = {}
def font(size, weight="ExtraBold"):
    w = 800 if weight == "ExtraBold" else 600
    if w not in FONTS:
        t = TTFont(args.fonts / f"nunito-latin-{w}-normal.woff2"); t.flavor = None; b = io.BytesIO(); t.save(b); FONTS[w] = b.getvalue()
    return ImageFont.truetype(io.BytesIO(FONTS[w]), size)

def to15(im, dither=True):
    """Reduce to the DS's 5 bits per colour, dithered so that the glow has no bands."""
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            d = BAYER[y % 4][x % 4] / 2 if dither else 4
            px[x, y] = tuple(min(255, int(c + d)) & 0xF8 for c in px[x, y][:3])
    return im

def screen(blobs=1.0, shift=0):
    """The theme's soft gradient"""
    y, x = np.mgrid[0:192, 0:256].astype(float)
    a, b = np.array(T["bg"][0], float), np.array(T["bg"][1], float)
    im = a + (b - a) * (y / 191)[..., None]
    for cx, cy, r, c in T["blobs"]:
        t = np.clip(1 - np.hypot(x - cx, y - cy - shift) / r, 0, 1); t = (t * t * (3 - 2 * t) * 0.62 * blobs)[..., None]
        im = im * (1 - t) + np.array(c, float) * t
    return Image.fromarray(np.clip(im, 0, 255).astype("uint8"))

class Sprite:
    """A shape drawn large, then scaled down to a picture with a hard see-through edge."""
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))

    def layer(self, draw, fill, bottom=None, y0=0, y1=None):
        """Fill the shape made by draw(d); from `fill` at y0 to `bottom` at y1."""
        m = Image.new("L", self.im.size, 0)
        draw(ImageDraw.Draw(m))
        if bottom is None:
            col = Image.new("RGBA", self.im.size, fill + (255,))
        else:
            y1 = self.h if y1 is None else y1
            strip = Image.new("RGBA", (1, self.im.height))
            for y in range(self.im.height):
                t = min(1, max(0, (y / S - y0) / (y1 - y0)))
                strip.putpixel((0, y), mix(fill, bottom, t) + (255,))
            col = strip.resize(self.im.size)
        self.im.paste(col, (0, 0), m)
        return self

    def rrect(self, x0, y0, x1, y1, r, fill, bottom=None):
        return self.layer(lambda d: d.rounded_rectangle((x0 * S, y0 * S, x1 * S - 1, y1 * S - 1), r * S, fill=255), fill, bottom, y0, y1)

    def poly(self, pts, fill, bottom=None, y0=0, y1=None):
        return self.layer(lambda d: d.polygon([(x * S, y * S) for x, y in pts], fill=255), fill, bottom, y0, y1)

    def disc(self, cx, cy, r, fill, bottom=None):
        return self.layer(lambda d: d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S - 1, (cy + r) * S - 1), fill=255), fill, bottom, cy - r, cy + r)

    def cut(self, draw):
        m = Image.new("L", self.im.size, 0)
        draw(ImageDraw.Draw(m))
        self.im.putalpha(ImageChops.subtract(self.im.getchannel("A"), m))
        return self

    def cut_rrect(self, x0, y0, x1, y1, r):
        return self.cut(lambda d: d.rounded_rectangle((x0 * S, y0 * S, x1 * S - 1, y1 * S - 1), r * S, fill=255))

    def text(self, xy, s, f, color):
        big = f.font_variant(size=f.size * S)
        ImageDraw.Draw(self.im).text((xy[0] * S, xy[1] * S), s, font=big, fill=color + (255,), anchor="mm", features=FEATURES)
        return self

    def done(self):
        """RGBA, each pixel either solid or see-through."""
        # premultiplied, so see-through black does not darken the edges
        small = self.im.convert("RGBa").resize((self.w, self.h), Image.BOX).convert("RGBA")
        r, g, b, a = small.split()
        return Image.merge("RGBA", (r, g, b, a.point(lambda v: 255 if v >= 128 else 0)))

def sheet(w, h, *sprites):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for (x, y), s in sprites:
        im.paste(s, (x, y))
    return im

def save_grit(name, im, bits=4):
    """Paletted picture with magenta (see-through) as colour 0, for grit."""
    a = im.getchannel("A")
    rgb = to15(im.convert("RGB"), dither=False)
    solid = Image.new("RGB", im.size)
    solid.paste(rgb, (0, 0), a)
    q = solid.quantize(15, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = (q.getpalette() or [])[:45]
    pal = [min(248, c + 4) & 0xF8 for c in pal] + [0] * (45 - len(pal))
    out = Image.new("P", im.size, 0)
    out.putpalette(list(KEY) + pal)
    out.paste(q.point(lambda v: v + 1), (0, 0), a)
    out.save(args.out / "grit" / f"{name}.png", bits=8)

def save_bg(name, im):
    im.convert("RGB").save(args.out / "background_grit" / f"{name}.png")

def fit(text, size, width):
    while size > 10 and font(size).getlength(text, features=FEATURES) > width:
        size -= 1
    return font(size)

# ---------------------------------------------------------------- backgrounds

def stamp(bg, sprite_rgba):
    bg.paste(sprite_rgba, (0, 0), sprite_rgba)
    return bg

def smooth(bg, sp):
    """Put a Sprite on a background with soft edges."""
    small = sp.im.convert("RGBa").resize((sp.w, sp.h), Image.BOX).convert("RGBA")
    bg.paste(small, (0, 0), small)
    return bg

def veil(im, y0, y1, color, alpha):
    im.paste(Image.blend(im.crop((0, y0, 256, y1)), Image.new("RGB", (256, y1 - y0), color), alpha), (0, y0))

def status_bar(im):
    veil(im, 0, 21, BAR, 0.72)

def top():
    im = screen()
    status_bar(im)
    # emblem and name, no wider or higher than a game's cover picture, so that a cover hides them
    e = shrink(emblem(48, mix(BTN_HI, WHITE, 0.08), BTN_LO, T["leaf"]), 48)
    sh = Image.new("RGBA", (256, 192)); sh.paste((0, 0, 0, 90 if not T["light"] else 40), (104, 54), e)
    im.paste(Image.new("RGB", im.size), (0, 0), sh.getchannel("A").filter(ImageFilter.GaussianBlur(3)))
    im.paste(e, (104, 51), e)
    ImageDraw.Draw(im).text((128, 120), args.brand, font=fit(args.brand, 27, 122), fill=INK, anchor="mm", features=FEATURES)
    return to15(im)

def bottom_base():
    im = screen(0.45, 60)
    veil(im, 171, 192, BAR, 0.72)
    return im

def bottom():
    im = bottom_base()
    ImageDraw.Draw(im).text((128, 46), args.brand, font=fit(args.brand, 26, 220), fill=mix(T["bg"][1], INK, 0.35), anchor="mm", features=FEATURES)
    return to15(im)

def bubble(x0, y0, x1, y1):
    im = bottom_base()
    sp = Sprite(256, 192)
    sp.rrect(x0, y0, x1, y1, 10, LINE if not T["light"] else mix(BTN_HI, WHITE, 0.45))
    sp.rrect(x0 + 1.5, y0 + 1.5, x1 - 1.5, y1 - 1.5, 8.5, mix(PANEL, BTN_LO, 0.10), PANEL)
    smooth(im, sp)
    return to15(im)

def moving():
    im = bottom_base()
    sp = Sprite(256, 192)
    sp.rrect(106, 20, 150, 64, 9, LINE).rrect(108, 22, 148, 62, 5, SUNK_B)
    sp.disc(128, 42, 4, LIGHT)
    for x in (52, 128, 204):
        sp.rrect(x - 6, 108, x + 6, 120, 3, LINE).rrect(x - 4.5, 109.5, x + 4.5, 118.5, 2, SUNK_B).disc(x, 114, 1.6, LIGHT)
    return to15(smooth(im, sp))

# ---------------------------------------------------------------- sprites

def tile(pressed=False):
    """The 50x59 box that a game's icon sits in, at x 7-57 of a 64x64 cell."""
    sp = Sprite(64, 64)
    sp.rrect(7, 6, 57, 60, 11, SIDE)
    if pressed:
        sp.rrect(7, 3, 57, 57, 11, DIMLINE).rrect(8.5, 4.5, 55.5, 55.5, 9.5, SUNK_A, SUNK_B)
    else:
        sp.rrect(7, 3, 57, 57, 11, LINE, BTN_LO).rrect(8.5, 4.5, 55.5, 55.5, 9.5, BTN_HI, BTN_LO)
    return sp

def box():
    return sheet(64, 128, ((0, 0), tile().done()), ((0, 64), tile(True).done()))

def folder():
    sp = tile()
    sp.rrect(17, 17, 32, 26, 2.5, WHITE)
    sp.rrect(17, 20, 47, 43, 2.5, LIGHT)
    sp.poly([(21, 27), (50, 27), (46, 43), (17, 43)], WHITE, LIGHT, 27, 43)
    return sp.done()

def gear(sp, cx, cy, r, color, hole):
    pts = []
    for i in range(8):
        a = i * math.pi / 4
        for da, rr in ((-0.27, 0.74), (-0.17, 1), (0.17, 1), (0.27, 0.74)):
            pts.append((cx + math.cos(a + da) * r * rr, cy + math.sin(a + da) * r * rr))
    sp.poly(pts, color)
    sp.disc(cx, cy, r * 0.76, color)
    sp.disc(cx, cy, r * 0.34, hole)
    return sp

def settings():
    # cell 0 is an empty tile that upstream keeps but does not show, cell 1 is the settings icon
    return sheet(64, 128, ((0, 0), tile(True).done()), ((0, 64), gear(tile(), 32, 30, 16, WHITE, BTN_MID).done()))

def small_button():
    return Sprite(32, 32).rrect(0, 0, 24, 24, 6, LINE).rrect(1.5, 1.5, 22.5, 22.5, 4.5, BTN_HI, BTN_LO)

def cornerbutton():
    g = gear(small_button(), 12, 12, 8, WHITE, BTN_MID).done()
    h = small_button()
    h.poly([(12, 4), (20.5, 12), (3.5, 12)], WHITE).rrect(6, 11, 18, 19.5, 1, WHITE).rrect(10.2, 14, 13.8, 19.5, 0.5, BTN_MID)
    return sheet(32, 64, ((0, 0), g), ((0, 32), h.done()))

def start_border():
    cells = []
    for k in range(3):                       # the frame shrinks by a pixel per step when a game is chosen
        sp = Sprite(64, 80)
        sp.rrect(k, k, 64 - k, 79 - k, 13, SEL_HI, SEL_LO)
        
        sp.cut_rrect(5 + k, 5 + k, 59 - k, 61 - k, 9)
        cells.append(((0, 80 * k), sp.done().crop((0, 0, 32, 80))))
    return sheet(32, 256, *cells)

def start_text():
    im = Image.new("RGBA", (64, 128), (0, 0, 0, 0))
    # order: Japanese, English, French, German, Italian, Spanish, Chinese, Korean
    for i, s in enumerate(("START", "START", "OK", "START", "AVVIA", "INICIO", "START", "START")):
        # drawn on the frame's blue, so its soft edges match
        t = Image.new("L", (64, 16), 0)
        ImageDraw.Draw(t).text((32, 8), s, font=font(12), fill=255, anchor="mm", features=FEATURES)
        px, o = t.load(), im.load()
        for y in range(16):
            for x in range(64):
                if px[x, y] > 60:
                    o[x, y + 16 * i] = mix(SEL_LO, SEL_INK, min(1, px[x, y] / 230)) + (255,)
    return im

def bubble_tip():
    sp = Sprite(16, 8)
    sp.poly([(0, 0), (11, 0), (5.5, 8)], LINE if not T["light"] else mix(BTN_HI, WHITE, 0.45))
    sp.poly([(2.4, 0), (8.6, 0), (5.5, 4.8)], PANEL)
    return sp.done()

def button_arrow():
    def arrow(top_c, bot_c, tri):
        sp = Sprite(32, 32)
        sp.poly([(0, 0), (19, 0), (19, 21), (0, 21)], LINE)
        sp.poly([(0, 1), (18, 1), (18, 20), (0, 20)], top_c, bot_c, 0, 21)
        sp.poly([(4, 10.5), (13, 5), (13, 16)], tri)
        return sp.done()
    def window(c):
        sp = Sprite(32, 32).rrect(0, 0, 29, 21, 4, c)
        return sp.cut_rrect(2, 2, 27, 19, 2.5).done()
    return sheet(32, 128, ((0, 0), arrow(BTN_HI, BTN_LO, WHITE)), ((0, 32), arrow(SEL_HI, SEL_LO, SEL_INK)),
                 ((0, 64), window(LINE)), ((0, 96), window(INK)))

def scroll_window():
    return Sprite(32, 32).rrect(0, 0, 29, 21, 4, BTN_HI, BTN_LO).done()

def bips():
    cells = []
    for i, (r, c) in enumerate(((2, INK), (1, DIM), (2, DIMINK), (2, LINE))):
        cells.append(((0, 8 * i), Sprite(8, 8).disc(2, 4, r, c).done()))
    return sheet(8, 32, *cells)

def brace():
    sp = Sprite(16, 128).rrect(1, 0, 30, 79, 7, LINE)
    sp.cut_rrect(4, 3, 30, 76, 4.5)
    sp.cut(lambda d: d.rectangle((13 * S, 0, 16 * S, 128 * S), fill=255))
    return sp.done()

def launch_dot():
    cells = [((0, 16 * i), Sprite(16, 16).disc(8, 8, r, SEL_HI, SEL_LO).done()) for i, r in enumerate((0.1, 1.5, 2.5, 3.5, 4.5, 5.5))]
    return sheet(16, 96, *cells)

def moving_arrow():
    sp = Sprite(32, 32).poly([(0, 0), (25, 0), (12.5, 25)], LIGHT)
    return sp.poly([(3.2, 2), (21.8, 2), (12.5, 20.6)], SEL_HI, SEL_LO, 2, 21).done()

def progress():
    cells = []
    for f in range(8):
        sp = Sprite(16, 16)
        for i in range(8):
            a = -math.pi / 2 + i * math.pi / 4
            sp.disc(8 + 5.6 * math.cos(a), 8 + 5.6 * math.sin(a), 1.8, mix(INK, SUNK_B, ((f - i) % 8) / 7))
        cells.append(((0, 16 * f), sp.done()))
    return sheet(16, 128, *cells)

def dialogbox():
    sp = Sprite(256, 192).rrect(8, 8, 248, 184, 12, LINE if not T["light"] else mix(BTN_HI, WHITE, 0.45)).rrect(9.5, 9.5, 246.5, 182.5, 10.5, PANEL)
    return sp.done()

# ---------------------------------------------------------------- menu symbols (the consoles' own pictures come from upstream)

# BLUE: details on the white symbols

def on_button(draw):
    return draw(small_button()).done()

def card(sp):             # game card
    sp.rrect(5, 4, 19, 20, 1.5, WHITE)
    return sp.rrect(7.5, 6.5, 16.5, 14, 0.8, BLUE).rrect(10, 16, 14, 18, 0.5, BLUE)

def sd(sp):
    sp.poly([(6, 4), (15, 4), (18.5, 7.5), (18.5, 20), (6, 20)], WHITE)
    for x in (8, 10.8, 13.6): sp.rrect(x, 5.5, x + 1.6, 9.5, 0.3, BLUE)
    return sp

def gamepak(sp):
    sp.rrect(3.5, 6, 20.5, 11, 1.5, WHITE).rrect(5, 9, 19, 19, 1, WHITE)
    return sp.rrect(7.5, 11.5, 16.5, 16.5, 0.6, BLUE)

def book(sp):
    sp.rrect(5.5, 3.5, 18.5, 20.5, 1.5, WHITE).rrect(5.5, 17, 18.5, 18.2, 0, BLUE)
    return sp.text((12, 10.3), "?", font(13), BLUE)

def bubble_icon(sp):
    sp.rrect(3.5, 5, 20.5, 15.5, 3, WHITE).poly([(7, 14), (12, 14), (7, 20)], WHITE)
    for x in (8, 12, 16): sp.disc(x, 10.2, 1.2, BLUE)
    return sp

def classic(sp):          # DS Classic Menu (this place is only PictoChat in the 3DS style)
    sp.rrect(5, 3.5, 19, 11.3, 1.2, WHITE).rrect(5, 12.7, 19, 20.5, 1.2, WHITE)
    return sp.rrect(8.5, 5.2, 15.5, 9.6, 0.4, BLUE).rrect(8.5, 14.4, 15.5, 18.8, 0.4, BLUE)

def download(sp):
    sp.rrect(10.4, 4, 13.6, 11, 0.5, WHITE).poly([(6.5, 10), (17.5, 10), (12, 16)], WHITE)
    return sp.rrect(5, 17.5, 19, 20, 0.8, WHITE)

def globe(sp):
    sp.disc(12, 12, 8.3, WHITE)
    for r in (3.4,):
        sp.layer(lambda d: d.ellipse(((12 - r) * S, 4 * S, (12 + r) * S, 20 * S), outline=255, width=int(1.2 * S)), BLUE)
    return sp.rrect(3.7, 11.3, 20.3, 12.6, 0, BLUE)

def small_cart():
    # Slot-1 card, Slot-1 card missing, SD card, GBA, manual, DS Classic Menu, Download Play, browser
    dim = card(Sprite(32, 32).rrect(0, 0, 24, 24, 6, DIMLINE).rrect(1.5, 1.5, 22.5, 22.5, 4.5, SUNK_B))
    dim.im = Image.blend(dim.im, Image.merge("RGBA", [Image.new("L", dim.im.size, c) for c in SUNK_B] + [dim.im.getchannel("A")]), 0.45)
    cells = [on_button(card), dim.done()] + [on_button(f) for f in (sd, gamepak, book, classic, download, globe)]
    return sheet(32, 256, *(((0, 32 * i), c) for i, c in enumerate(cells)))

def icon_manual():
    return on_button(book)

def icon(draw):           # 32x32, sits on a game's tile
    sp = Sprite(32, 32).rrect(0, 0, 32, 32, 5, LINE).rrect(1.5, 1.5, 30.5, 30.5, 3.5, BTN_HI, BTN_LO)
    return draw(sp).done()

def icon_unk():
    return icon(lambda sp: sp.text((16, 16), "?", font(23), WHITE))

def icon_img():
    return icon(lambda sp: sp.rrect(5, 7, 27, 25, 2, WHITE).rrect(7, 9, 25, 23, 1, BLUE).disc(20.5, 13, 2.2, WHITE)
                .poly([(7, 23), (13, 14.5), (17, 19.5), (19.5, 17), (25, 23)], WHITE))

def icon_vid():
    def film(sp):
        sp.rrect(5, 6, 27, 26, 2, WHITE).poly([(12.5, 10.5), (12.5, 21.5), (21.5, 16)], BLUE)
        for y in (8, 12.3, 16.6, 20.9):
            for x in (6.5, 23.2): sp.rrect(x, y, x + 2.3, y + 2.5, 0.4, BLUE)
        return sp
    return icon(film)

def icon_plg():
    return icon(lambda sp: sp.rrect(7, 11, 22, 26, 2, WHITE).disc(14.5, 9, 3.6, WHITE).disc(24, 18.5, 3.6, WHITE).disc(7.5, 18.5, 2.8, BLUE).disc(14.5, 25.5, 2.8, BLUE))

# ---------------------------------------------------------------- status icons (drawn on the bar's blue)

def shoulder(letter, word, active):
    left = letter == "L"
    im = Image.new("RGB", (78, 20))
    sp = Sprite(78, 20)
    edge, face = ((LINE, (BTN_HI, BTN_LO)) if active else (BAR, (BAR, BAR)))
    ink = WHITE if active else mix(BAR, INK, 0.45)
    x0, x1 = (-10, 78) if left else (0, 88)
    sp.rrect(x0, 0, x1, 30, 8, edge).rrect(x0 + 1.5, 1.5, x1 - 1.5, 30, 6.5, *face)
    cx = 11 if left else 67
    sp.rrect(cx - 7, 4, cx + 7, 17, 4, ink).text((cx, 10.5), letter, font(10), face[1])
    sp.text((46 if left else 32, 10.5), word, font(11), ink)
    # the corners show the top screen's bottom edge
    im.paste(TOP[0].crop((0 if left else 178, 172, 78 if left else 256, 192)), (0, 0))
    return to15(smooth(im, sp), dither=False)

def bar_icon(w, h, sp):
    # the menu keeps only fully solid pixels
    return sp.done()

def battery(level, color, bolt=False):
    sp = Sprite(18, 11)
    sp.rrect(0, 3.2, 3, 7.8, 0.6, INK).rrect(2, 0, 18, 11, 2, INK).rrect(3.2, 1.2, 16.8, 9.8, 1, BAR)
    n = 3                                      # px per bar
    for i in range(level):
        sp.poly([(16 - 3 * i - 2.2 + 0.2, 2), (16 - 3 * i + 0.2, 2), (16 - 3 * i + 0.2, 9), (16 - 3 * i - 2.2 + 0.2, 9)], color)
    if bolt:
        sp.poly([(11, 1.4), (6.2, 6), (9.4, 6), (8.4, 9.6), (13.4, 4.8), (10.2, 4.8)], INK)
    return sp.done()

def volume(level):
    sp = Sprite(18, 12)
    ink = INK if level else DIMINK
    sp.poly([(0, 4), (3, 4), (7, 0.5), (7, 11.5), (3, 8), (0, 8)], ink)
    for i in range(3):
        on = level > i + (1 if level == 1 else 0) if level != 1 else i < 0
        on = i < level - 1
        c = INK if on else BARDIM
        r = 3.2 + 3.1 * i
        def arc(d, r=r):
            d.arc(((7.5 - r) * S, (6 - r) * S, (7.5 + r) * S, (6 + r) * S), -45, 45, fill=255, width=int(1.5 * S))
        sp.layer(arc, c)
    return sp.done()

INI = """[THEME]
; {name}, a SaigeCFW theme. Colours are 0x8000 + blue*1024 + green*32 + red, each 0-31.
StartBorderRenderY	= 81
StartBorderSpriteW	= 32
StartBorderSpriteH	= 80
StartTextRenderY	= 142

BubbleTipRenderY	= 79
BubbleTipRenderX	= 122
BubbleTipSpriteW	= 11
BubbleTipSpriteH	= 8

TitleboxRenderY		= 85
TitleboxMaxLines	= 4
TitleboxTextY		= 30
TitleboxTextW		= 240
TitleboxTextLarge	= 1

VolumeRenderX		= 4
VolumeRenderY		= 4
ShoulderLRenderY	= 172
ShoulderLRenderX	= 0
ShoulderRRenderY	= 172
ShoulderRRenderX	= 178
BatteryRenderY		= 5
BatteryRenderX		= 235

{palettes}
; The theme's own colours, whatever favourite colour is set on the console
StartTextUserPalette	= 0
StartBorderUserPalette	= 0
ButtonArrowUserPalette	= 0
MovingArrowUserPalette	= 0
LaunchDotsUserPalette	= 0
DialogBoxUserPalette	= 0
UsernameUserPalette		= 0
ProgressUserPalette		= 0
ProgressBarUserPalette	= 0
ProgressBarColor		= {bar}
PurpleBatteryAvailable	= 0
; Shows the name on the top screen instead of a photo
RenderPhoto				= 0
DarkLoading				= {dark}

; SaigeCFW: uses the SaigeCFW theme's music, and these colours for the tiles on the home menu
SaigeMusic				= 1
{tiles}

[MACRO]
TitleboxTextY	= 38
TitleboxTextW	= 224
"""

def bgr(c):
    return f"0x{0x8000 | (c[2] >> 3) << 10 | (c[1] >> 3) << 5 | c[0] >> 3:04X}"

def ini():
    lines = []
    for name, ink, paper in (("", INK, PANEL), ("Titlebox", INK, PANEL), ("Dialog", INK, PANEL), ("Overlay", INK, T["bg"][1]),
                             ("Disabled", DIMINK, PANEL), ("Username", INK, BAR), ("DateTime", INK, BAR)):
        lines.append(f"FontPalette{name}1	= 0x0000")
        lines += [f"FontPalette{name}{i}	= {bgr(mix(paper, ink, t))}" for i, t in ((2, 0.33), (3, 0.67), (4, 1))]
        lines.append("")
    avg = [mix(c, mix(c, (0, 0, 0), 0.28), 0.5) for c in T["tiles"]]
    mid = tuple(sum(c[i] for c in avg) // len(avg) for i in range(3))
    # writing on the tiles
    lines += [f"FontPaletteTile{i}	= {bgr(mix(mid, WHITE, t))}" for i, t in ((2, 0.4), (3, 0.72), (4, 1))] + [""]
    b0, b1 = (screen(0.45, 60).getpixel((128, y)) for y in (0, 191))
    t = ["TileStyle		= 1", f"TileBackdropTop	= {bgr(b0)}", f"TileBackdropBottom	= {bgr(b1)}", f"TileRing		= {bgr(WHITE if not T['light'] else INK)}",
         f"PickerTop		= {bgr(BTN_HI if args.name != 'Carbon' else (60, 60, 70))}", f"PickerBottom	= {bgr(mix(BTN_LO, h(THEMES[args.name]['blobs'][0][3]), 0.35 if not T['light'] else 0))}"]
    for n, c in zip(("Favourites", "DS", "GBA", "RomHacks", "Other", "Tools", "Continue", "FileTransfer"), T["tiles"]):
        t += [f"Tile{n}Top	= {bgr(mix(c, WHITE, 0.06))}", f"Tile{n}Bottom	= {bgr(mix(c, (0, 0, 0), 0.28))}"]
    return INI.format(palettes="\n".join(lines), bar=bgr(LINE), dark=0 if T["light"] else 1, name=args.name, tiles="\n".join(t))

TOP = [None]
def settings_palette():
    """The settings app's two backgrounds and its writing in this theme's colours. The app keeps its pictures and loads this
    in place of their palettes: 240 colours for the top screen, 240 for the bottom one, 8 for the writing."""
    bg, light = T["bg"][0], T["light"]
    accent = mix(bg, BTN_HI, 0.42) if light else mix(bg, BTN_LO, 0.85)
    def recolour(c):
        w = max(0, min(1, (c[0] - 20) / 235)); t = max(0, min(1, (c[2] - 255 * w - 8) / 200))
        return mix(mix(bg, accent, t), INK, w)
    out = []
    for n in ("top_bg", "sub_bg"):
        pal = Image.open(args.settings_gfx / f"{n}.png").getpalette()
        pal += [0] * (768 - len(pal))
        out += [recolour(pal[i * 3:i * 3 + 3]) for i in range(16, 256)]
    for c in (INK, DIMINK):
        out += [(0, 0, 0)] + [mix(accent if light else bg, c, t) for t in (0.4, 0.72, 1)]
    return b"".join(int(bgr(c), 16).to_bytes(2, "little") for c in out)

def main():
    global args
    p = argparse.ArgumentParser()
    p.add_argument("name", choices=THEMES)
    p.add_argument("out", type=Path)
    p.add_argument("settings_gfx", type=Path, help="settings/gfx in the source")
    p.add_argument("--brand", default="SaigeCFW")
    p.add_argument("--fonts", type=Path, default=Path(__file__).resolve().parent / "nunito")
    args = p.parse_args()
    setup(args.name)
    TOP[0] = top()
    for d in ("grit", "background_grit", "ui", "battery", "volume", "quickmenu", "settings"):
        (args.out / d).mkdir(parents=True, exist_ok=True)

    save_bg("top", TOP[0]); save_bg("bottom", bottom()); save_bg("bottom_moving", moving())
    save_bg("bottom_bubble", bubble(4, 4, 252, 80)); save_bg("bottom_bubble_macro", bubble(20, 20, 236, 80))
    for f, n in ((box, "box"), (folder, "folder"), (settings, "icon_settings"), (cornerbutton, "cornerbutton"), (start_border, "start_border"),
                 (start_text, "start_text"), (bubble_tip, "bubble"), (button_arrow, "button_arrow"), (scroll_window, "scroll_window"), (bips, "bips"),
                 (brace, "brace"), (launch_dot, "launch_dot"), (moving_arrow, "moving_arrow"), (progress, "progress"), (dialogbox, "dialogbox"),
                 (small_cart, "small_cart"), (icon_manual, "icon_manual"), (icon_unk, "icon_unk"), (icon_img, "icon_img"), (icon_vid, "icon_vid"), (icon_plg, "icon_plg")):
        save_grit(n, f())
    for l, w in (("L", "Prev"), ("R", "Next")):
        shoulder(l, w, True).save(args.out / "ui" / f"{l}shoulder.png")
        shoulder(l, w, False).save(args.out / "ui" / f"{l}shoulder_greyed.png")
    blue, red, orange, green = LINE, (240, 70, 70), (250, 150, 40), (60, 200, 100)
    for n, a in {"battery0": (0, blue), "battery1": (1, red), "battery2": (2, blue), "battery3": (3, blue), "battery4": (4, blue),
                 "batteryfull": (4, blue), "batteryfullDS": (4, green), "batterylow": (1, red), "batterycharge": (0, orange, True),
                 "batterychargeblink": (4, orange)}.items():
        battery(*a).save(args.out / "battery" / f"{n}.png")
    for i in range(5):
        volume(i).save(args.out / "volume" / f"volume{i}.png")
    (args.out / "settings" / "palette.bin").write_bytes(settings_palette())
    (args.out / "theme.ini").write_text(ini())
    # DS Classic Menu backgrounds, which follow the same theme
    # Its own pictures are for dark backgrounds, so light themes get a deep shade here
    if T["light"]:
        T["bg"] = [mix(BTN_LO, (0, 0, 0), t) for t in (0.8, 0.65)]; T["blobs"] = [(128, 96, 150, mix(BTN_LO, (0, 0, 0), 0.4))]; globals()["BAR"] = mix(BTN_LO, (0, 0, 0), 0.85)
    q = to15(screen(0.6))
    for n in ("topbg", "phat_topbg"):
        q.save(args.out / "quickmenu" / f"{n}.png")
    status_bar(q)
    q.save(args.out / "quickmenu" / "bottombg.png")

main()
