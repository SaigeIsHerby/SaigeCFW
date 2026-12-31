#include "tileLook.h"

#include <nds.h>
#include <stdio.h>
#include <string>

#include "FontGraphic.h"
#include "common/inifile.h"
#include "common/systemdetails.h"
#include "common/tonccpy.h"
#include "common/twlmenusettings.h"

extern u16 *colorTable;

bool tileLook = false;

struct TileColor {
	u16 top, bottom;              // Soft tiles
	u16 edge, fill, fillSelected; // Outlined tiles
};

// The same colours that the home menu has for themes without their own
static const TileColor outlined[TILE_COLORS] = {
	{0, 0, RGB15(31, 21, 5), RGB15(12, 7, 1), RGB15(20, 12, 2)},   // Favourites: amber
	{0, 0, RGB15(10, 17, 31), RGB15(2, 5, 15), RGB15(4, 9, 25)},   // DS: blue
	{0, 0, RGB15(21, 13, 31), RGB15(8, 3, 14), RGB15(14, 6, 23)},  // GBA: purple
	{0, 0, RGB15(31, 12, 11), RGB15(13, 3, 3), RGB15(21, 5, 5)},   // ROM hacks: red
	{0, 0, RGB15(19, 21, 24), RGB15(6, 7, 9), RGB15(11, 12, 15)},  // Other games: grey
	{0, 0, RGB15(8, 25, 15), RGB15(1, 9, 6), RGB15(2, 15, 9)},     // Tools: green
	{0, 0, RGB15(8, 27, 30), RGB15(1, 9, 12), RGB15(2, 15, 19)},   // Continue: teal
	{0, 0, RGB15(13, 16, 22), RGB15(4, 6, 11), RGB15(8, 11, 19)},  // File transfer: slate
};
static const char *const names[TILE_COLORS] = {"Favourites", "DS", "GBA", "RomHacks", "Other", "Tools", "Continue", "FileTransfer"};

static TileColor colors[TILE_COLORS];
static bool soft, lightTheme;
static u16 backdrop[2], ring;
static u16 ink[4]; // In the order of FontPalette
static std::string loadedTheme = "?";

static u16 *background; // The top screen's picture
static u16 *canvas;     // The bottom screen without its text
static u16 *lineBuf;
static u8 icons[18 * 100];
static int bgTop, bgBottom;

static inline u16 blend(u32 a, u32 b, u32 part) { // part: 0-32
	const u32 r = ((a & 0x7C1F) * (32 - part) + (b & 0x7C1F) * part) >> 5;
	const u32 g = ((a & 0x03E0) * (32 - part) + (b & 0x03E0) * part) >> 5;
	return (r & 0x7C1F) | (g & 0x03E0) | BIT(15);
}

static bool load(const std::string &path, void *to, size_t size, long from = 0) {
	FILE *file = fopen(path.c_str(), "rb");
	if (!file)
		return false;
	fseek(file, from, SEEK_SET);
	const bool ok = fread(to, 1, size, file) == size;
	fclose(file);
	return ok;
}

void tileLookFollowTheme(void) {
	const std::string theme = ms().theme == TWLSettings::EThemeDSi ? ms().dsi_theme : "";
	if (!tileLook || theme == loadedTheme)
		return;
	loadedTheme = theme;

	soft = false;
	backdrop[0] = backdrop[1] = RGB15(0, 0, 2) | BIT(15);
	ring = 0xFFFF;
	ink[0] = ink[2] = ink[3] = 0xFFFF;
	ink[1] = 0xFF14;
	for (int i = 0; i < TILE_COLORS; i++)
		colors[i] = outlined[i];

	const std::string folder = std::string(sys().isRunFromSD() ? "sd" : "fat") + ":/_nds/TWiLightMenu/dsimenu/themes/" + theme;
	u16 writing[8]; // The end of palette.bin
	if (!theme.empty() && load(folder + "/settings/palette.bin", writing, sizeof(writing), 480 * sizeof(u16))
		&& load(folder + "/settings/top.bin", background, 256 * 192 * sizeof(u16))) {
		CIniFile ini(folder + "/theme.ini");
		soft = true;
		ink[0] = writing[3];
		ink[1] = writing[7];
		backdrop[0] = ini.GetInt("THEME", "TileBackdropTop", backdrop[0]);
		backdrop[1] = ini.GetInt("THEME", "TileBackdropBottom", backdrop[0]);
		ring = ini.GetInt("THEME", "TileRing", ring);
		ink[2] = ink[3] = ini.GetInt("THEME", "FontPaletteTile4", 0xFFFF);
		for (int i = 0; i < TILE_COLORS; i++) {
			colors[i].top = ini.GetInt("THEME", std::string("Tile") + names[i] + "Top", 0xA94A);
			colors[i].bottom = ini.GetInt("THEME", std::string("Tile") + names[i] + "Bottom", colors[i].top);
		}
	} else {
		load("nitro:/graphics/top.bin", background, 256 * 192 * sizeof(u16));
	}
	lightTheme = (ink[0] & 31) + ((ink[0] >> 5) & 31) + ((ink[0] >> 10) & 31) < 46;
}

void tileLookInit(void) {
	background = new u16[256 * 192];
	canvas = new u16[256 * 192];
	lineBuf = new u16[256];
	toncset16(background, BIT(15), 256 * 192);
	load("nitro:/graphics/icons.bin", icons, sizeof(icons));
	tileLook = true;
	tileLookFollowTheme();
	tileLookClear();

	bgTop = bgInit(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
	bgBottom = bgInitSub(3, BgType_Bmp16, BgSize_B16_256x256, 0, 0);
	tileLookShow(true);
	tileLookShow(false);
}

static inline u16 backdropAt(int y) { return blend(backdrop[0], backdrop[1], y * 32 / 191); }

void tileLookClear(void) {
	if (!tileLook)
		return;
	for (int y = 0; y < 192; y++)
		toncset16(canvas + y * 256, backdropAt(y), 256);
}

static void hLine(int x0, int x1, int y, u16 color) {
	if (y < 0 || y > 191)
		return;
	x0 = x0 < 0 ? 0 : x0;
	x1 = x1 > 255 ? 255 : x1;
	if (x1 >= x0)
		toncset16(canvas + y * 256 + x0, color, x1 - x0 + 1);
}

static void softBox(int x, int y, int w, int h, u16 top, u16 bottom) {
	static const int inset[] = {5, 3, 2, 1, 1};
	for (int i = 0; i < h; i++) {
		const int edge = i < h - 1 - i ? i : h - 1 - i;
		const int in = edge < 5 ? inset[edge] : 0;
		hLine(x + in, x + w - 1 - in, y + i, blend(top, bottom, h > 1 ? i * 32 / (h - 1) : 0));
	}
}

static void box(int x, int y, int w, int h, u16 color) {
	static const int inset[] = {3, 1, 1};
	for (int i = 0; i < h; i++) {
		const int edge = i < h - 1 - i ? i : h - 1 - i;
		const int in = edge < 3 ? inset[edge] : 0;
		hLine(x + in, x + w - 1 - in, y + i, color | BIT(15));
	}
}

void tileLookDrawTile(int x, int y, int w, int h, int color, bool selected, bool faint) {
	const TileColor &tile = colors[color % TILE_COLORS];
	if (soft) {
		const u16 behind = backdropAt(y + h / 2);
		if (selected) { // A ring with a gap inside it
			softBox(x - 3, y - 3, w + 6, h + 6, ring, ring);
			softBox(x - 1, y - 1, w + 2, h + 2, behind, behind);
		}
		// White text needs the full colour on a light theme
		const int part = faint && !selected && !lightTheme ? 14 : 0;
		softBox(x, y, w, h, blend(tile.top, behind, part), blend(tile.bottom, behind, part));
	} else {
		if (selected) // A white ring inside a wider coloured one
			box(x - 2, y - 2, w + 4, h + 4, tile.edge);
		box(x, y, w, h, selected ? 0xFFFF : faint ? blend(tile.edge, tile.fill, 18) : tile.edge);
		const int border = selected ? 2 : 1;
		box(x + border, y + border, w - border * 2, h - border * 2, selected ? tile.fillSelected : tile.fill);
	}
}

void tileLookDrawIcon(int x, int y, char icon) {
	const int index = icon - 'a';
	if (index < 0 || index >= (int)(sizeof(icons) / 100))
		return;
	static const u8 cover[4] = {0, 11, 21, 32};
	for (int i = 0; i < 400; i++) {
		const int part = cover[(icons[index * 100 + i / 4] >> ((3 - i % 4) * 2)) & 3];
		u16 &pixel = canvas[(y + i / 20) * 256 + x + i % 20];
		if (part)
			pixel = blend(pixel, ink[2], part);
	}
}

void tileLookDrawScrollbar(int x, int y, int h, int first, int shown, int count) {
	if (count <= shown)
		return;
	const int length = h * shown / count, start = y + (h - length) * first / (count - shown);
	for (int i = 0; i < h; i++) {
		const bool on = y + i >= start && y + i < start + length;
		hLine(x, x + 1, y + i, on ? ink[0] : blend(backdropAt(y + i), ink[0], 7));
	}
}

ITCM_CODE void tileLookShow(bool top) {
	static const u8 cover[4][4] = {{0, 13, 23, 32}, {0, 13, 23, 32}, {0, 13, 23, 32}, {0, 11, 19, 27}};
	const u16 *from = top ? background : canvas;
	const u8 *text = FontGraphic::textBuf[top];
	u16 *to = bgGetGfxPtr(top ? bgTop : bgBottom);
	for (int y = 0; y < 192; y++) {
		for (int x = 0; x < 256; x++) {
			u16 color = *from++;
			if (const u8 t = *text++)
				color = blend(color, ink[(t >> 2) & 3], cover[(t >> 2) & 3][t & 3]);
			lineBuf[x] = colorTable ? colorTable[color % 0x8000] | BIT(15) : color;
		}
		tonccpy(to + y * 256, lineBuf, 512);
	}
}
