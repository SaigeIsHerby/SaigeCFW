// SaigeCFW file transfer screen for the DS/DSi build of ftpd.
// Replaces ftpd's text console with a touch screen UI. The FTP server itself is ftpd's.
//
// Based on source/nds/platform.cpp and source/main.cpp from ftpd,
// Copyright (C) 2024 Michael Theall. Changed for SaigeCFW, 2026.
//
// This program is free software: you can redistribute it and/or modify
// it under the terms of the GNU General Public License as published by
// the Free Software Foundation, either version 3 of the License, or
// (at your option) any later version.
//
// This program is distributed in the hope that it will be useful,
// but WITHOUT ANY WARRANTY; without even the implied warranty of
// MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
// GNU General Public License for more details.
//
// You should have received a copy of the GNU General Public License
// along with this program.  If not, see <https://www.gnu.org/licenses/>.

#include "platform.h"

#include "font.h"
#include "ftpConfig.h"
#include "ftpServer.h"

#include <dswifi9.h>
#include <fat.h>

#include <netinet/in.h>

#include <nds/cothread.h>

#include <cctype>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>

// log.cpp still refers to these; the text consoles are not used
// ---- reporting a freeze ----
// If nothing moves for 8 seconds, a timer interrupt writes where the program is stuck onto the
// bottom screen. The numbers are code addresses, looked up in the .elf of the same build.
extern "C" char __sp_irq[], __dtcm_top[], __text_start[], __text_end[];

volatile std::uint32_t s_heartbeat = 0;
// main() runs on its own thread stack; step() notes where that is
volatile std::uint32_t s_mainStack = 0;

PrintConsole g_statusConsole;
PrintConsole g_logConsole;
PrintConsole g_sessionConsole;

namespace
{
char s_lastCommand[40] = "";

constexpr int W = 256;
constexpr int H = 192;

bool s_wifiStarted = false;
bool s_screensUp   = false;

// ---- joining Wi-Fi ----
// The same way, and in the same order, as TwilightBoxart (the Download covers app): the network it
// saved on the card first, then the connections saved in the DSi's System Settings.

// TwilightBoxart's settings file
constexpr char const *COVERS_INI = "/_nds/TwilightBoxart.ini";

enum class Join
{
	Start,
	Saved,
	SavedSettle,
	System,
	SystemSettle,
	Connected,
};

Join s_join      = Join::Start;
int s_joinFrames = 0;
int s_attempt    = 0;
bool s_inDhcp    = false;
bool s_wifiOk    = false;
char s_ssid[33]  = "";
char s_key[65]   = "";
char s_problem[48] = "";

// dswifi wants somewhere to write each of these, it can't take null pointers
in_addr localAddress ()
{
	in_addr gateway, mask, dns1, dns2;
	return Wifi_GetIPInfo (&gateway, &mask, &dns1, &dns2);
}

void readCoversNetwork ()
{
	s_ssid[0] = s_key[0] = 0;
	auto const fp = std::fopen (COVERS_INI, "r");
	if (!fp)
		return;

	char line[192];
	while (std::fgets (line, sizeof (line), fp))
	{
		char *p = line;
		while (std::isspace (static_cast<unsigned char> (*p)))
			++p;
		char *eq = std::strchr (p, '=');
		if (*p == ';' || *p == '#' || !eq)
			continue;
		*eq = 0;
		for (char *e = eq - 1; e >= p && std::isspace (static_cast<unsigned char> (*e)); --e)
			*e = 0;
		char *value = eq + 1;
		while (std::isspace (static_cast<unsigned char> (*value)))
			++value;
		value[std::strcspn (value, "\r\n")] = 0;

		if (strcasecmp (p, "ssid") == 0)
			std::snprintf (s_ssid, sizeof (s_ssid), "%s", value);
		else if (strcasecmp (p, "key") == 0)
			std::snprintf (s_key, sizeof (s_key), "%s", value);
	}
	std::fclose (fp);
}

void enter (Join stage)
{
	s_join       = stage;
	s_joinFrames = 0;
	s_inDhcp     = false;
}

void joinSaved ()
{
	Wifi_AccessPoint ap;
	std::memset (&ap, 0, sizeof (ap));
	auto const length = std::strlen (s_ssid);
	std::memcpy (ap.ssid, s_ssid, length);
	ap.ssid_len = length;

	auto const keyLength = std::strlen (s_key);
	enter (Join::Saved);
	if (Wifi_ConnectSecureAP (&ap, keyLength ? s_key : nullptr, keyLength) != 0)
		s_joinFrames = 100 * 60; // give up on this attempt at once
}

void joinSystem ()
{
	enter (Join::System);
	Wifi_AutoConnect ();
}

void restartJoin ()
{
	s_problem[0] = 0;
	s_attempt    = 0;
	if (s_wifiOk)
		Wifi_DisconnectAP ();
	enter (Join::Start);
}

// called once a frame while sharing is on; true once there is an IP address
bool wifiStep ()
{
	if (!s_wifiOk)
		return false;

	int const status = Wifi_AssocStatus ();
	if (s_join == Join::Connected)
	{
		if (status == ASSOCSTATUS_ASSOCIATED)
			return true;
		restartJoin (); // the connection dropped
		return false;
	}

	++s_joinFrames;
	bool const joining = s_join == Join::Saved || s_join == Join::System;
	if (joining)
	{
		if (status == ASSOCSTATUS_ASSOCIATED)
		{
			s_problem[0] = 0;
			enter (Join::Connected);
			return true;
		}
		if (status == ASSOCSTATUS_ACQUIRINGDHCP)
			s_inDhcp = true;
	}

	// once the network lets us in, asking for an address can take a while
	int const limit    = (s_inDhcp ? 60 : s_join == Join::Saved ? 30 : 20) * 60;
	bool const gaveUp  = joining && (s_joinFrames > limit ||
                                       (s_joinFrames > 60 && status == ASSOCSTATUS_CANNOTCONNECT));
	switch (s_join)
	{
	case Join::Start:
		readCoversNetwork ();
		if (s_ssid[0])
			joinSaved ();
		else
			joinSystem ();
		break;

	case Join::Saved:
		if (gaveUp)
		{
			std::snprintf (s_problem, sizeof (s_problem), "%s",
			    s_inDhcp ? "Joined, but the router gave no address."
			             : "Couldn't join the saved network.");
			Wifi_DisconnectAP ();
			enter (Join::SavedSettle);
		}
		break;

	case Join::System:
		if (gaveUp)
		{
			if (!s_ssid[0])
				std::snprintf (s_problem, sizeof (s_problem), "%s",
				    s_inDhcp ? "Joined, but the router gave no address."
				             : "No network. Run Download covers once.");
			Wifi_DisconnectAP ();
			enter (Join::SystemSettle);
		}
		break;

	// the radio needs a few seconds after a failed try, or the next one fails at once
	case Join::SavedSettle:
		if (s_joinFrames > 180)
		{
			if (++s_attempt < 2)
				joinSaved ();
			else
				joinSystem ();
		}
		break;

	case Join::SystemSettle:
		if (s_joinFrames > 180)
		{
			s_attempt = 0;
			enter (Join::Start);
		}
		break;

	case Join::Connected:
		break;
	}

	return false;
}

// what the screen says while connecting
void wifiText (char (&line1)[64], char (&line2)[64])
{
	line2[0] = 0;
	if (isDSiMode () && REG_SCFG_EXT == 0)
		std::snprintf (line1, sizeof (line1), "The menu locked the Wi-Fi hardware.");
	else if (!s_wifiOk)
		std::snprintf (line1, sizeof (line1), "Wi-Fi didn't start. Restart the DSi.");
	else if (s_inDhcp)
		std::snprintf (line1, sizeof (line1), "Joined. Getting an address...");
	else if (s_join == Join::Saved || s_join == Join::SavedSettle)
		std::snprintf (line1, sizeof (line1), "Joining %s", s_ssid);
	else
		std::snprintf (line1, sizeof (line1), "Trying System Settings connections");
	std::snprintf (line2, sizeof (line2), "%s", s_problem);
}

struct Canvas
{
	u16 px[W * H];
	u16 *vram;
};

Canvas s_top;
Canvas s_bottom;

struct Rgb
{
	int r, g, b;
};

constexpr Rgb BG{2, 3, 18};
constexpr Rgb PANEL{14, 24, 92};
constexpr Rgb BORDER{72, 118, 255};
constexpr Rgb WHITE{255, 255, 255};
constexpr Rgb SOFT{160, 180, 235};
constexpr Rgb GREEN{16, 92, 56};
constexpr Rgb GREEN_EDGE{70, 220, 130};
constexpr Rgb RED{112, 28, 32};
constexpr Rgb RED_EDGE{255, 100, 100};
constexpr Rgb PURPLE{70, 30, 122};
constexpr Rgb PURPLE_EDGE{170, 110, 255};
constexpr Rgb YELLOW{255, 214, 90};

u16 pack (Rgb c)
{
	return RGB15 (c.r >> 3, c.g >> 3, c.b >> 3) | BIT (15);
}

void fill (Canvas &c, int x, int y, int w, int h, Rgb col)
{
	auto const v = pack (col);
	for (int j = y < 0 ? 0 : y; j < y + h && j < H; ++j)
		for (int i = x < 0 ? 0 : x; i < x + w && i < W; ++i)
			c.px[j * W + i] = v;
}

void box (Canvas &c, int x, int y, int w, int h, Rgb in, Rgb edge, int t = 1)
{
	fill (c, x + 1, y, w - 2, h, edge);
	fill (c, x, y + 1, w, h - 2, edge);
	fill (c, x + t, y + t, w - 2 * t, h - 2 * t, in);
}

int textWidth (Font const &f, char const *s)
{
	int w = 0;
	for (; *s; ++s)
		if (*s >= 32 && *s < 127)
			w += f.g[*s - 32].adv;
	return w;
}

void text (Canvas &c, Font const &f, int x, int y, char const *s, Rgb col)
{
	for (; *s; ++s)
	{
		if (*s < 32 || *s >= 127)
			continue;
		auto const &g = f.g[*s - 32];
		for (int j = 0; j < f.h; ++j)
		{
			for (int i = 0; i < g.w; ++i)
			{
				int const a  = f.a[g.off + j * g.w + i];
				int const dx = x + i, dy = y + j;
				if (!a || dx < 0 || dy < 0 || dx >= W || dy >= H)
					continue;
				u16 const old = c.px[dy * W + dx];
				int const r   = (old & 31) << 3, gg = ((old >> 5) & 31) << 3,
				          b = ((old >> 10) & 31) << 3;
				c.px[dy * W + dx] = pack ({r + (col.r - r) * a / 255,
				    gg + (col.g - gg) * a / 255,
				    b + (col.b - b) * a / 255});
			}
		}
		x += g.adv;
	}
}

void centre (Canvas &c, Font const &f, int cx, int y, char const *s, Rgb col)
{
	text (c, f, cx - textWidth (f, s) / 2, y, s, col);
}

// shorten so it fits the width
std::string fit (Font const &f, std::string s, int width)
{
	if (textWidth (f, s.c_str ()) <= width)
		return s;
	while (!s.empty () && textWidth (f, (s + "...").c_str ()) > width)
		s.pop_back ();
	return s + "...";
}

void present (Canvas &c)
{
	DC_FlushRange (c.px, sizeof (c.px));
	dmaCopy (c.px, c.vram, sizeof (c.px));
}

struct Rect
{
	int x, y, w, h;

	bool has (touchPosition const &t) const
	{
		return t.px >= x && t.px < x + w && t.py >= y && t.py < y + h;
	}
};

constexpr Rect ON_BUTTON{8, 12, 116, 68};
constexpr Rect OFF_BUTTON{132, 12, 116, 68};
constexpr Rect LOGIN_BUTTON{8, 90, 240, 46};
constexpr Rect BACK_BUTTON{8, 146, 240, 36};

void button (Rect const &r, char const *title, char const *sub, Rgb in, Rgb edge, bool selected)
{
	box (s_bottom, r.x, r.y, r.w, r.h, in, selected ? WHITE : edge, selected ? 3 : 1);
	int const height = BIG.h + (sub ? SMALL.h + 2 : 0);
	int const y      = r.y + (r.h - height) / 2;
	centre (s_bottom, BIG, r.x + r.w / 2, y, title, WHITE);
	if (sub)
		centre (s_bottom, SMALL, r.x + r.w / 2, y + BIG.h + 2, sub, SOFT);
}

// ---- on screen keyboard ----

char const *const KEYS[2][4] = {
    {"1234567890", "qwertyuiop", "asdfghjkl-", "zxcvbnm._@"},
    {"!\"#$%&'()*", "QWERTYUIOP", "ASDFGHJKL+", "ZXCVBNM=?/"},
};

constexpr Rect SHIFT_KEY{3, 156, 60, 32};
constexpr Rect DELETE_KEY{66, 156, 60, 32};
constexpr Rect CANCEL_KEY{129, 156, 60, 32};
constexpr Rect OK_KEY{192, 156, 61, 32};
constexpr std::size_t MAX_LENGTH = 20;

void keyButton (Rect const &r, char const *s, Rgb in, Rgb edge)
{
	box (s_bottom, r.x, r.y, r.w, r.h, in, edge);
	centre (s_bottom, BIG, r.x + r.w / 2, r.y + (r.h - BIG.h) / 2, s, WHITE);
}

void drawKeyboard (bool shift)
{
	fill (s_bottom, 0, 0, W, H, BG);
	for (int row = 0; row < 4; ++row)
		for (int col = 0; col < 10; ++col)
		{
			char const s[2] = {KEYS[shift][row][col], 0};
			keyButton ({3 + col * 25, 8 + row * 36, 24, 34}, s, PANEL, BORDER);
		}
	keyButton (SHIFT_KEY, "Shift", shift ? PURPLE : PANEL, shift ? PURPLE_EDGE : BORDER);
	keyButton (DELETE_KEY, "Delete", PANEL, BORDER);
	keyButton (CANCEL_KEY, "Cancel", RED, RED_EDGE);
	keyButton (OK_KEY, "OK", GREEN, GREEN_EDGE);
	present (s_bottom);
}

void drawEntry (char const *title, char const *hint, std::string const &value)
{
	fill (s_top, 0, 0, W, H, BG);
	centre (s_top, BIG, W / 2, 24, title, WHITE);
	box (s_top, 16, 66, 224, 40, PANEL, BORDER);
	auto const shown = value + "_";
	centre (s_top, BIG, W / 2, 66 + (40 - BIG.h) / 2, shown.c_str (), WHITE);
	centre (s_top, SMALL, W / 2, 124, hint, SOFT);
	centre (s_top, SMALL, W / 2, 142, "Leave it empty for none.", SOFT);
	present (s_top);
}

// returns false if cancelled
bool typeText (char const *title, char const *hint, std::string &value)
{
	bool shift = false;
	bool dirty = true;
	drawKeyboard (shift);
	while (true)
	{
		if (dirty)
			drawEntry (title, hint, value);
		dirty = false;

		++s_heartbeat;
		cothread_yield_irq (IRQ_VBLANK);
		scanKeys ();
		auto const down = keysDown ();
		if (down & KEY_B)
			return false;
		if (down & KEY_START)
			return true;
		if (!(down & KEY_TOUCH))
			continue;

		touchPosition t;
		touchRead (&t);
		if (OK_KEY.has (t))
			return true;
		if (CANCEL_KEY.has (t))
			return false;
		if (SHIFT_KEY.has (t))
		{
			shift = !shift;
			drawKeyboard (shift);
		}
		else if (DELETE_KEY.has (t))
		{
			if (!value.empty ())
				value.pop_back ();
			dirty = true;
		}
		else if (t.py >= 8 && t.py < 8 + 4 * 36 && t.px >= 3 && t.px < 253 &&
		         value.size () < MAX_LENGTH)
		{
			value.push_back (KEYS[shift][(t.py - 8) / 36][(t.px - 3) / 25]);
			dirty = true;
		}
	}
	return false;
}

struct Login
{
	std::string user, pass;
	std::uint16_t port;
};

void step (char const *what);

Login readLogin ()
{
	Login login{"", "", 5000};

	step ("Login: opening the file...");
	auto const fp = std::fopen (FTPDCONFIG, "rb");
	if (fp)
	{
		step ("Login: reading the file...");
		char line[128];
		for (int i = 0; i < 16 && std::fgets (line, sizeof (line), fp); ++i)
		{
			line[std::strcspn (line, "\r\n")] = 0;
			if (std::strncmp (line, "user=", 5) == 0)
				login.user = line + 5;
			else if (std::strncmp (line, "pass=", 5) == 0)
				login.pass = line + 5;
		}
		step ("Login: closing the file...");
		std::fclose (fp);
	}
	step (nullptr);
	return login;
}

bool writeLogin (Login const &login)
{
	auto config = FtpConfig::create ();
	config->setUser (login.user);
	config->setPass (login.pass);
	return config->save (FTPDCONFIG);
}

void drawMain (FtpServer *server, Login const &login, bool showPass, int selected,
    char const *notice)
{
	std::string host;
	std::uint16_t port = 0;
	bool const ready   = server && server->address (host, port);

	// top screen: what to type on the PC
	fill (s_top, 0, 0, W, H, BG);
	centre (s_top, BIG, W / 2, 5, "File transfer", WHITE);

	auto const status = !server ? "Off" : ready ? "On" : "Connecting to Wi-Fi...";
	centre (s_top, BIG, W / 2, 28, status, !server ? RED_EDGE : ready ? GREEN_EDGE : YELLOW);

	box (s_top, 6, 48, 244, 42, PANEL, BORDER);
	if (ready)
	{
		char url[64];
		std::snprintf (url, sizeof (url), "ftp://%s:%u", host.c_str (), port);
		centre (s_top, SMALL, W / 2, 52, "Type this on your PC", SOFT);
		centre (s_top, BIG, W / 2, 68, url, WHITE);
	}
	else if (!server)
		centre (s_top, SMALL, W / 2, 62, "Press Turn on to see the address", SOFT);
	else
	{
		char line1[64], line2[64];
		wifiText (line1, line2);
		centre (s_top, SMALL, W / 2, line2[0] ? 54 : 62, fit (SMALL, line1, 236).c_str (), WHITE);
		centre (s_top, SMALL, W / 2, 70, line2, YELLOW);
	}

	auto const user = "Username: " + (login.user.empty () ? std::string ("any") : login.user);
	auto pass       = std::string ("Password: ");
	if (login.pass.empty ())
		pass += "none";
	else
		pass += showPass ? login.pass : std::string (login.pass.size (), '*') + "   (hold Y to see)";
	text (s_top, SMALL, 12, 96, fit (SMALL, user, 232).c_str (), WHITE);
	text (s_top, SMALL, 12, 112, fit (SMALL, pass, 232).c_str (), WHITE);

	if (ready)
	{
		auto const pcs = server->sessionCount ();
		text (s_top, SMALL, 12, 132, pcs ? "A PC is connected" : "Waiting for your PC",
		    pcs ? GREEN_EDGE : SOFT);
		if (pcs && s_lastCommand[0])
			text (s_top, SMALL, 12, 148, fit (SMALL, s_lastCommand, 232).c_str (), SOFT);
	}

	if (notice)
		centre (s_top, SMALL, W / 2, 172, notice, YELLOW);
	else if (login.pass.empty ())
		centre (s_top, SMALL, W / 2, 172, "No password set. Home Wi-Fi only!", YELLOW);
	else
		centre (s_top, SMALL, W / 2, 172, "Use on your home Wi-Fi only.", SOFT);
	present (s_top);

	// bottom screen: controls
	fill (s_bottom, 0, 0, W, H, BG);
	button (ON_BUTTON, "Turn on", server ? "sharing now" : nullptr, GREEN, GREEN_EDGE, selected == 0);
	button (OFF_BUTTON, "Turn off", server ? nullptr : "not sharing", RED, RED_EDGE, selected == 1);
	button (LOGIN_BUTTON, "Username & password", nullptr, PURPLE, PURPLE_EDGE, selected == 2);
	button (BACK_BUTTON, "Back to menu", nullptr, PANEL, BORDER, selected == 3);
	present (s_bottom);
}
// the touch screen UI replaces the start-up text
void initScreens ()
{
	videoSetMode (MODE_5_2D);
	videoSetModeSub (MODE_5_2D);
	vramSetBankA (VRAM_A_MAIN_BG);
	vramSetBankC (VRAM_C_SUB_BG);
	s_top.vram    = bgGetGfxPtr (bgInit (3, BgType_Bmp16, BgSize_B16_256x256, 0, 0));
	s_bottom.vram = bgGetGfxPtr (bgInitSub (3, BgType_Bmp16, BgSize_B16_256x256, 0, 0));
	lcdMainOnTop ();
	s_screensUp = true;
}

// says which step is running, so that a freeze can be pinned to it
void step (char const *what)
{
	++s_heartbeat;
	volatile std::uint32_t mark = 0;
	s_mainStack                 = reinterpret_cast<std::uint32_t> (&mark);
	if (!s_screensUp)
	{
		if (what)
			std::printf ("  %s\n", what);
		return;
	}
	fill (s_bottom, 0, 183, W, 9, BG);
	if (what)
		text (s_bottom, SMALL, 4, 177, what, YELLOW);
	present (s_bottom);
}

void report (char const *line, int row)
{
	if (!s_screensUp)
	{
		std::printf ("%s\n", line);
		return;
	}
	fill (s_bottom, 0, row * 15, W, 15, RED);
	text (s_bottom, SMALL, 4, row * 15, line, WHITE);
}

__attribute__ ((noinline)) void showStuck ()
{
	// where the interrupted code was: the BIOS leaves its return address at the top of the IRQ stack
	auto const pc = *reinterpret_cast<std::uint32_t const *> (__sp_irq - 4);

	// and the code addresses left on the stacks, which say how it got there: first whatever was
	// running, then the main thread, which may be waiting
	std::uint32_t found[12];
	int count  = 0;
	auto const scan = [&] (std::uint32_t from, std::uint32_t to, int limit) {
		for (auto a = from & ~3u; a < to && count < limit; a += 4)
		{
			auto const v = *reinterpret_cast<std::uint32_t const *> (a);
			if (v >= reinterpret_cast<std::uint32_t> (__text_start) &&
			    v < reinterpret_cast<std::uint32_t> (__text_end))
				found[count++] = v;
		}
	};

	volatile std::uint32_t here = 0;
	auto const start            = reinterpret_cast<std::uint32_t> (&here);
	std::uint32_t const top     = reinterpret_cast<std::uint32_t> (__dtcm_top) - 0x40;
	if (start < top)
		scan (start, start + 1024 < top ? start + 1024 : top, 3);
	if (s_mainStack)
		scan (s_mainStack - 768, s_mainStack + 256, 12);

	char line[64];
	report ("STUCK - please send a photo of this", 0);
	std::snprintf (line, sizeof (line), "at %08lX", static_cast<unsigned long> (pc));
	report (line, 1);
	for (int i = 0; i < count; i += 3)
	{
		std::snprintf (line, sizeof (line), "%08lX %08lX %08lX",
		    static_cast<unsigned long> (found[i]),
		    static_cast<unsigned long> (i + 1 < count ? found[i + 1] : 0),
		    static_cast<unsigned long> (i + 2 < count ? found[i + 2] : 0));
		report (line, 2 + i / 3);
	}
	if (s_screensUp)
		present (s_bottom);
}

// once a second
void watchdog ()
{
	static std::uint32_t last = 0;
	static int still          = 0;
	if (s_heartbeat != last)
	{
		last  = s_heartbeat;
		still = 0;
	}
	else if (++still == 8)
		showStuck ();
}

}

void saigeLogCommand (char const *line)
{
	// never show the password a PC sends
	if (std::strncmp (line, "PASS", 4) == 0 || std::strncmp (line, "pass", 4) == 0)
		return;
	std::snprintf (s_lastCommand, sizeof (s_lastCommand), "%s", line);
	if (auto const end = std::strpbrk (s_lastCommand, "\r\n"))
		*end = 0;
}

bool platform::networkVisible ()
{
	return wifiStep ();
}

bool platform::networkAddress (SockAddr &addr_)
{
	sockaddr_in addr;
	addr.sin_family = AF_INET;
	addr.sin_addr   = localAddress ();

	addr_ = addr;
	return true;
}

bool platform::init ()
{
	// Plain text first: if a step stops the app on real hardware, the last line says which one
	defaultExceptionHandler ();
	consoleDemoInit ();
	// the menu fades the top screen to white before starting an app; undo that
	setBrightness (3, 0);
	std::printf ("SaigeCFW file transfer\n\n1 Started\n");
	std::printf ("  DSi mode %d, access %08lX\n", isDSiMode () ? 1 : 0,
	    isDSiMode () ? static_cast<unsigned long> (REG_SCFG_EXT) : 0UL);

	std::printf ("2 Opening the SD card...\n");
	if (!fatInitDefault ())
	{
		std::printf ("\nNo SD card found.\nPress START to go back.\n");
		while (true)
		{
			cothread_yield_irq (IRQ_VBLANK);
			scanKeys ();
			if (keysDown () & KEY_START)
				return false;
		}
	}

	timerStart (0, ClockDivider_1024, TIMER_FREQ_1024 (1), watchdog);
	++s_heartbeat;
	std::printf ("3 Drawing the screen...\n");
	cothread_yield_irq (IRQ_VBLANK);
	return true;
}

bool platform::loop ()
{
	return true;
}

void platform::render ()
{
	cothread_yield_irq (IRQ_VBLANK);
}

void platform::exit ()
{
}

/// \brief The file transfer screen; returns when the user wants to go back
void saigeRun ()
{
	UniqueFtpServer server;
	initScreens ();
	Login login{"", "", 5000};
	drawMain (nullptr, login, false, 0, "Reading your login...");
	login = readLogin ();
	int selected       = 0;
	int frame          = 0;
	bool dirty         = true;
	char const *notice = nullptr;

	while (platform::loop ())
	{
		++s_heartbeat;
		scanKeys ();
		auto const down = keysDown ();
		bool const showPass = keysHeld () & KEY_Y;
		if ((down | keysUp ()) & KEY_Y)
			dirty = true;

		int action = -1;
		if (down & (KEY_B | KEY_START))
			action = 3;
		if (down & KEY_A)
			action = selected;
		if (down & KEY_LEFT)
			selected = 0, dirty = true;
		if (down & KEY_RIGHT)
			selected = 1, dirty = true;
		if (down & KEY_UP)
			selected = selected == 3 ? 2 : 0, dirty = true;
		if (down & KEY_DOWN)
			selected = selected < 2 ? 2 : 3, dirty = true;
		if (down & KEY_TOUCH)
		{
			touchPosition t;
			touchRead (&t);
			Rect const rects[] = {ON_BUTTON, OFF_BUTTON, LOGIN_BUTTON, BACK_BUTTON};
			for (int i = 0; i < 4; ++i)
				if (rects[i].has (t))
					action = selected = i;
		}

		if (action == 3)
			return;
		if (action >= 0)
			dirty = true;

		if (action == 0 && !server)
		{
			s_lastCommand[0] = 0;
			notice           = nullptr;
			if (!s_wifiStarted && !(isDSiMode () && REG_SCFG_EXT == 0))
			{
				drawMain (nullptr, login, showPass, selected, "Starting Wi-Fi...");
				s_wifiStarted = true;
				step ("Wi-Fi: starting the hardware...");
				s_wifiOk = Wifi_InitDefault (INIT_ONLY | WIFI_ATTEMPT_DSI_MODE);
				step (nullptr);
			}
			restartJoin ();
			step ("Starting the server...");
			server = FtpServer::create ();
			step (nullptr);
		}
		else if (action == 1)
			server.reset ();
		else if (action == 2)
		{
			// changing the login stops sharing, so nothing stays connected with the old one
			server.reset ();
			auto next = login;
			notice    = nullptr;
			if (typeText ("Username", "Your PC will ask for this.", next.user) &&
			    typeText ("Password", "Pick one you don't use elsewhere.", next.pass))
			{
				if (writeLogin (next))
					notice = "Saved. Press Turn on.";
				else
					notice = "Couldn't save to the SD card.";
				login = readLogin ();
			}
		}

		if (server)
			server->draw ();

		// refresh now and then for the connection status
		if (dirty || ++frame >= 30)
		{
			drawMain (server.get (), login, showPass, selected, notice);
			dirty = false;
			frame = 0;
		}

		platform::render ();
	}
}
