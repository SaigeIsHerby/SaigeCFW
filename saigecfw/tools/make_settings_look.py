#!/usr/bin/env python3
"""Draws what the settings app needs to look like the home menu: make_settings_look.py <source>
- settings/top.bin for every SaigeCFW theme, and nitro:/graphics/top.bin for all other looks (256x192, 15-bit colours)
- startscreen/top.png and bottom.png for every SaigeCFW theme (the others use the pictures from make_bootscreen.py)
- nitro:/graphics/icons.bin, the tile icons: 20x20, two bits per pixel, letters from 'a' in the order of ICONS"""
import argparse, math, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
src = (here / "make_themes.py").read_text(); assert src.rstrip().endswith("main()")
exec(compile(src.rstrip()[:-len("main()")], "make_themes.py", "exec"))
import icons as I
R, C, P, S20 = I.R, I.C, I.P, I.S

def look(name):
    if name == "SaigeCFW":
        THEMES[name] = dict(bg=("000008", "000008"), blobs=((128, 60, 130, "1432c8"),), btn=("3c78ff", "2038c0"), sel=("ffffff", "ffffff"), selink="000000",
            ink="ffffff", dim="aabeff", panel="000820", leaf="78f0aa", tiles=("000000",) * 8)
    setup(name)
    im = screen(); status_bar(im)
    e = shrink(emblem(44, mix(BTN_HI, WHITE, 0.08), BTN_LO, T["leaf"]), 44)
    x0 = (256 - 44 - 10 - 116) // 2; y0 = 27
    sh = Image.new("RGBA", (256, 192)); sh.paste((0, 0, 0, 90 if not T["light"] else 40), (x0, y0 + 3), e)
    im.paste(Image.new("RGB", im.size), (0, 0), sh.getchannel("A").filter(ImageFilter.GaussianBlur(3)))
    im.paste(e, (x0, y0), e)
    # the app prints the page's name under this one
    ImageDraw.Draw(im).text((x0 + 54, y0 + 13), args.brand, font=fit(args.brand, 26, 116), fill=INK, anchor="lm")
    sp = Sprite(256, 192)
    sp.rrect(6, 79, 250, 170, 9, LINE if not T["light"] else mix(BTN_HI, WHITE, 0.45)).rrect(7.2, 80.2, 248.8, 168.8, 7.8, mix(PANEL, BTN_LO, 0.10), PANEL)
    a = np.array(to15(smooth(im, sp))).astype("uint16") >> 3
    return (0x8000 | a[..., 2] << 10 | a[..., 1] << 5 | a[..., 0]).astype("<u2").tobytes()

def start_screens(name, folder):
    """The console icons fly in around the edges of the top one, so the emblem and name stay between y=42 and y=120."""
    setup(name); folder.mkdir(exist_ok=True)
    def text(im, y, s, size, weight, color):
        while font(size, weight).getlength(s) > 236: size -= 1
        ImageDraw.Draw(im).text((128, y), s, font=font(size, weight), fill=color, anchor="mm")
    top = screen()
    e = shrink(emblem(46, mix(BTN_HI, WHITE, 0.08), BTN_LO, T["leaf"]), 46)
    sh = Image.new("RGBA", (256, 192)); sh.paste((0, 0, 0, 90 if not T["light"] else 40), (105, 45), e)
    top.paste(Image.new("RGB", top.size), (0, 0), sh.getchannel("A").filter(ImageFilter.GaussianBlur(3))); top.paste(e, (105, 42), e)
    text(top, 107, args.brand, 30, "ExtraBold", INK)
    bottom = screen(0.45, 60)
    text(bottom, 70, "made by", 15, "Medium", DIMINK); text(bottom, 97, args.credit, 30, "ExtraBold", INK)
    # Upstream shows its copyright line here; keep it (GPL-3.0).
    for y, line in ((162, "Based on TWiLight Menu++"), (176, "2017-2026 Rocket Robz")):
        text(bottom, y, line, 12, "Medium", mix(DIMINK, INK, 0.2))
    top.save(folder / "top.png", optimize=True); bottom.save(folder / "bottom.png", optimize=True)

L = lambda d, p, w=2.3: (d.line([(x * S20, y * S20) for x, y in p], fill=255, width=int(w * S20), joint="curve"), [C(d, x, y, w / 2) for x, y in p])
def paint(d): C(d, 10, 10, 9); C(d, 13.4, 14.6, 2.7, 0); [C(d, x, y, 1.6, 0) for x, y in ((5.2, 10.5), (7.2, 6), (12, 5), (15.4, 8.6))]
def note(d): C(d, 5.4, 15.4, 3.3); C(d, 14.6, 13.6, 3.3); P(d, [(6.6, 3.6), (17.9, 1.2), (17.9, 5.4), (6.6, 7.8)]); R(d, 6.6, 4, 8.7, 15.5, .3); R(d, 15.8, 3, 17.9, 13.6, .3)
def speaker(d):
    P(d, [(1.5, 7), (5, 7), (10, 2.6), (10, 17.4), (5, 13), (1.5, 13)])
    for r in (4, 7.6): d.arc(((10.5 - r) * S20, (10 - r) * S20, (10.5 + r) * S20, (10 + r) * S20), -48, 48, fill=255, width=int(2 * S20))
def grid(d): [R(d, x, y, x + 7.4, y + 7.4, 2) for x in (2, 10.8) for y in (2, 10.8)]
def sort(d): [R(d, 9.5, y, 9.5 + w, y + 2.4, 1) for y, w in ((3, 9), (8.6, 6.6), (14.2, 4))]; R(d, 3.6, 3, 5.8, 14, .4); P(d, [(.8, 12), (8.6, 12), (4.7, 17.6)])
def picture(d): R(d, 1.5, 3, 18.5, 17, 2.5); C(d, 6.2, 7.6, 1.8, 0); P(d, [(3.5, 15), (8, 10.6), (10, 12.4), (13.4, 8), (16.8, 15)], 0)
def down(d): R(d, 8.6, 1.5, 11.4, 9, .8); P(d, [(4.6, 7.6), (15.4, 7.6), (10, 13.6)]); R(d, 2, 15.6, 18, 18.4, 1.2)
def clock(d): C(d, 10, 10, 9); d.line([(10 * S20, 4.6 * S20), (10 * S20, 10.4 * S20), (14 * S20, 12.4 * S20)], fill=0, width=int(2 * S20), joint="curve")
def globe20(d):
    C(d, 10, 10, 9); d.ellipse((6.2 * S20, 1.6 * S20, 13.8 * S20, 18.4 * S20), outline=0, width=int(1.3 * S20)); [R(d, 1, y, 19, y + 1.3, 0, 0) for y in (6.2, 12.5)]
def gear20(d):
    for i in range(8):
        a = i * math.pi / 4; ux, uy = math.cos(a), math.sin(a)
        P(d, [(10 + ux * r - uy * w, 10 + uy * r + ux * w) for r, w in ((5, 2.7), (9.4, 1.7), (9.4, -1.7), (5, -2.7))])
    C(d, 10, 10, 6.8); C(d, 10, 10, 2.8, 0)
def rows(d): [(C(d, 3.4, y, 1.8), R(d, 7, y - 1.5, 18.6, y + 1.5, 1.3)) for y in (4, 10, 16)]
def power(d): d.arc((2 * S20, 3 * S20, 18 * S20, 19 * S20), -52, 232, fill=255, width=int(2.5 * S20)); R(d, 8.7, 1, 11.3, 10, 1.2)
def card20(d): P(d, [(3, 1.5), (14, 1.5), (17, 4.5), (17, 18.5), (3, 18.5)]); R(d, 5.6, 5, 14.4, 11.4, .8, 0); [R(d, x, 14.6, x + 1.5, 18.5, 0, 0) for x in (5.6, 9.2, 12.8)]
def chip(d):
    R(d, 4, 4, 16, 16, 2); R(d, 7.4, 7.4, 12.6, 12.6, .8, 0)
    for v in (6, 9.2, 12.4): R(d, v, 1, v + 1.7, 19, .5); R(d, 1, v, 19, v + 1.7, .5)
    R(d, 4, 4, 16, 16, 2); R(d, 7.4, 7.4, 12.6, 12.6, .8, 0)
def wrench(d): L(d, [(4, 16), (11.5, 8.5)], 3.8); C(d, 13.4, 6.6, 5.6); P(d, [(12.2, 5.6), (15.6, -1), (21, 4.4), (14.4, 7.8)], 0)
ICONS = [paint, note, speaker, grid, sort, picture, down, clock, globe20, gear20, rows, power, I.ds, I.gba, card20, chip, wrench, I.check]

def icon_cells():
    for f in ICONS:
        im = Image.new("L", (I.N, I.N)); f(ImageDraw.Draw(im))
        yield im.resize((20, 20), Image.BOX)

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("source", type=Path); p.add_argument("--brand", default="SaigeCFW")
    p.add_argument("--credit", default="SaigeIsHerby")
    p.add_argument("--fonts", type=Path, default=here / "nunito"); p.add_argument("--sheet"); args = p.parse_args()
    themes = args.source / "7zfile/_nds/TWiLightMenu/dsimenu/themes"; nitro = args.source / "settings/nitrofiles/graphics"
    for n in list(THEMES) + ["SaigeCFW"]:
        data = look(n)
        (nitro / "top.bin" if n == "SaigeCFW" else themes / n / "settings/top.bin").write_bytes(data)
    for n in THEMES:
        if n != "SaigeCFW": start_screens(n, themes / n / "startscreen")
    out = b""
    for im in icon_cells():
        t = bytearray(100)
        for k, v in enumerate(im.getdata()): t[k // 4] |= (0 if v < 38 else 1 if v < 105 else 2 if v < 172 else 3) << ((3 - k % 4) * 2)
        out += bytes(t)
    (nitro / "icons.bin").write_bytes(out)
    if args.sheet:
        sh = Image.new("L", (len(ICONS) * 24, 24), 40); [sh.paste(im, (2 + 24 * i, 2)) for i, im in enumerate(icon_cells())]
        sh.resize((sh.width * 3, 72), 0).save(args.sheet)
