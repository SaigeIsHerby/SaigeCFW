# SaigeCFW
A fork to fix/update Twilight Menu++ because I was bored!! (Everything that was added was changes I wanted no hate to RocketRobz he made a awsome product)

A simple, tile-based home menu for the Nintendo DSi and 3DS. It is a modified version of
[TWiLight Menu++](https://github.com/DS-Homebrew/TWiLightMenu) v27.25.1 by RocketRobz and contributors.

SaigeCFW is a menu, not real custom firmware. It does not change the console's system memory (NAND).
It is not made or endorsed by the TWiLight Menu++ team, so please don't send them SaigeCFW problems.

## What it changes
- A home screen with big tiles: Continue, Favourites, DS, GBA, ROM hacks and Tools
- Settings as tiles, with fewer things on each page
- Six new themes, picked with Y, with matching start screens, icons, font and menu music
- File transfer over Wi-Fi (FTP)
- A "Download covers" button

## Before you install
- You need an already modded console (DSi with Unlaunch, or 3DS with Luma3DS).
- It uses the same folders as TWiLight Menu++ and **replaces it**. Updating TWiLight Menu++ later overwrites SaigeCFW.
- Back up the `_nds` folder and `BOOT.NDS` on your SD card first.

## Install on DSi
1. Set up TWiLight Menu++ first, following https://wiki.ds-homebrew.com/twilightmenu/
2. Unzip `SaigeCFW-1.3-DSi.zip` onto the top of the SD card and choose Replace.
3. Start `BOOT.NDS` from Unlaunch.

## Install on 3DS / 2DS
1. Unzip `SaigeCFW-1.3-3DS.zip` onto the top of the SD card and choose Replace.
2. In FBI, open SD, then `cias`, and install `SaigeCFW.cia`.
3. Open SaigeCFW from the HOME Menu.

Emulators for other consoles are not included. Get TWiLight Menu++'s Virtual Console add-on from its releases page.

## Building
- `saigecfw/build-saigecfw.sh <new folder>` builds the menu (needs Docker, git, curl, 7z).
- `saigecfw/build-filetransfer.sh` builds the file transfer app in `saigecfw/filetransfer`.
- `saigecfw/tools/` draws the themes and icons and makes the menu music.

## Use of AI
SaigeCFW's changes to TWiLight Menu++, including code, artwork and music, were made with Claude, an AI model
by Anthropic, directed by SaigeIsHerby.

## Credits and licences
- TWiLight Menu++ by RocketRobz and contributors, GPL-3.0 (see LICENSE)
- nds-bootstrap by ahezard, RocketRobz and contributors, unmodified, GPL-3.0
- TwilightBoxart by KirovAir, unmodified, GPL-3.0: https://github.com/KirovAir/TwilightBoxart
- File transfer is based on ftpd by Michael Theall, GPL-3.0, with dswifi and zlib (licences in `saigecfw/filetransfer`)
- Nunito font, SIL Open Font License
