#ifndef GROUPTILES_H
#define GROUPTILES_H

#include <nds/ndstypes.h>

// The big tiles on the home screen, one for each group of games. fileBrowse.cpp fills these in and
// prints the text, the vblank handler draws the boxes.
struct GroupTile {
	int x, y, w, h;
	u16 edge, fill, fillSelected; // Outlined tiles
	u16 top, bottom;              // Modern tiles
};

constexpr int MAX_GROUP_TILES = 8; // The groups, and the file transfer button

extern GroupTile groupTiles[MAX_GROUP_TILES];
extern int groupTileCount;
extern int groupTileSelected;
extern bool groupTilesShown;
extern bool groupTilesRedraw; // Set when the tiles change without another one being selected
extern bool groupTilesModern;
extern u16 groupTilesRing;
extern u16 groupTilesBackdrop[2];

#endif // GROUPTILES_H
