#pragma once

#include <nds/ndstypes.h>

// SaigeCFW: the settings drawn like the home menu, with tiles in the colours of the menu theme.
// The Saturn style keeps the plain list and its own background.
extern bool tileLook;

constexpr int TILE_COLORS = 8; // In the order of names in tileLook.cpp

void tileLookInit(void);
void tileLookFollowTheme(void);  // Loads the colours again if another theme was picked
void tileLookClear(void);        // Takes the tiles off the bottom screen
void tileLookDrawTile(int x, int y, int w, int h, int color, bool selected, bool faint);
void tileLookDrawIcon(int x, int y, char icon);
void tileLookDrawScrollbar(int x, int y, int h, int first, int shown, int count);
void tileLookShow(bool top);     // Puts the tiles and the text of a screen together, and shows them
