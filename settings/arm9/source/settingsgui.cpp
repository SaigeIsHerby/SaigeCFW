#include "settingsgui.h"

#include "graphics/fontHandler.h"
#include "graphics/graphics.h"
#include "common/bootstrapsettings.h"
#include "common/twlmenusettings.h"
#include <variant>
#include <algorithm>
#include <nds.h>
#include <maxmod9.h>
#include "soundeffect.h"
#include "language.h"
#include "gbarunner2settings.h"
#include "version.h"

// Screen offsets for scrollbar
#define CURSOR_MIN 30
#define CURSOR_MAX (SCREEN_HEIGHT - 40)
#define CURSOR_HEIGHT (CURSOR_MAX - CURSOR_MIN)

extern bool fadeType; // false = out, true = in
extern int currentTheme;
extern bool currentMacroMode;
extern bool lcdSwapped;
extern int titleDisplayLength;

void SettingsGUI::processInputs(int pressed, touchPosition &touch)
{
	if (currentMacroMode && ((pressed & KEY_SELECT) || (lcdSwapped && (pressed & KEY_B)))) {
		mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_launch : &snd().snd_switch);
		fadeType = false;
		for (int i = 0; i < 25; i++) {
			swiWaitForVBlank();
		}
		lcdSwap();
		lcdSwapped = !lcdSwapped;
		fadeType = true;
		return;
	}

	if (!lcdSwapped) {
		if (tileLook) {
			pressed = gridInputs(touchInputs(pressed, touch));
			if (!pressed)
				return;
		}
		if ((pressed & KEY_B || pressed & KEY_A) && inSub()) {
			mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_back : &snd().snd_select);
			exitSub();
			return;
		} else if (((pressed & KEY_B) || (pressed & KEY_TOUCH && touch.py >= 170)) && !inSub()) {
			if (_pages[_selectedPage].parent() >= 0) {
				mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_back : &snd().snd_back);
				titleDisplayLength = 0;
				backToParent();
				return;
			}
			saveAndExit(currentTheme);
			return;
		} else if ((pressed & KEY_START) && !inSub()) {
			saveAndExit(currentTheme);
			return;
		}

		// Rows that open another page
		if (!inSub() && (pressed & (KEY_A | KEY_RIGHT | KEY_LEFT)) && _pages[_selectedPage].options().size() > 0) {
			int link = _pages[_selectedPage].options()[_selectedOption].link();
			if (link >= 0) {
				if (pressed & KEY_LEFT)
					return;
				mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_launch : &snd().snd_select);
				titleDisplayLength = 0;
				openPage(link);
				return;
			}
		}

		if (pressed & KEY_RIGHT) {
			mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_select : &snd().snd_select);
			setOptionNext();
		}

		if (pressed & KEY_LEFT) {
			mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_select : &snd().snd_select);
			setOptionPrev();
		}

		if (pressed & KEY_DOWN) {
			mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_select : &snd().snd_select);
			incrementOption();
		}

		if (pressed & KEY_UP) {
			mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_select : &snd().snd_select);
			decrementOption();
		}

		if ((pressed & KEY_X || pressed & KEY_R) && !inSub()) {
			mm_sound_effect pannedSound = currentTheme == 4 ? snd().snd_saturn_launch : snd().snd_switch;
			pannedSound.panning = 178;

			mmEffectEx(&pannedSound);
			titleDisplayLength = 0;
			rotatePage(1);
		}

		if ((pressed & KEY_Y || pressed & KEY_L) && !inSub()) {
			mm_sound_effect pannedSound = currentTheme == 4 ? snd().snd_saturn_launch : snd().snd_switch;
			pannedSound.panning = 76;

			mmEffectEx(&pannedSound);
			titleDisplayLength = 0;
			rotatePage(-1);
		}

		if (pressed & KEY_A && !inSub()) {
			auto opt = _pages[_selectedPage].options()[_selectedOption];
			if (opt.action_sub().has_sub()) {
				if (opt.action_sub().sub()) {
					mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_launch : &snd().snd_select);
					titleDisplayLength = 0;
					enterSub();
				} else {
					mmEffectEx(&snd().snd_wrong);
				}
			} else {
				setOptionNext();
			}
		}
	}
}

static bool wasOptionModified(Option& option) {
	if (auto action = std::get_if<Option::Bool>(&option.action())) {
		return action->was_modified();
	}
	if (auto action = std::get_if<Option::Int>(&option.action())) {
		return action->was_modified();
	}
	if (auto action = std::get_if<Option::Str>(&option.action())) {
		return action->was_modified();
	}
	if (auto action = std::get_if<Option::Nul>(&option.action())) {
		return action->was_modified();
	}
	return false;
}

void SettingsGUI::draw()
{
	if (_selectedPage < 0 || (int)_pages.size() < 1 || _selectedPage >= (int)_pages.size())
		return;

	if (tileLook) {
		drawTiles();
		return;
	}

	if (inSub()) {
		drawSub();
		return;
	}

	/*if (_isSaved) {
		clearText();
		printSmall(false, 4, 2, "Settings saved.");
		return;
	} else if (_isExited) {
		clearText();
		printSmall(false, 4, 2, "Saving settings...");
		return;
	}*/

	clearText();
	drawTopText();

	// If the language is set to RTL, mirror everything
	if (ms().rtl()) {
		printLarge(false, SCREEN_WIDTH - 6, 1, titleDisplayLength>=60*4 ? STR_SELECT_SEE_DESC_VER : _pages[_selectedPage].title().c_str(), Alignment::right);

		std::string str;
		for (int i = _topCursor; i < _bottomCursor; i++) {
			auto option = _pages[_selectedPage].options()[i];
			int selected = option.selected();

			if (i == _selectedOption) {
				if (currentTheme == 4) {
					printSmall(false, SCREEN_WIDTH - 4, 29 + (i - _topCursor) * 14, "<", Alignment::right);
				}
				// print scroller on the other side
				drawScroller(30 + i * CURSOR_HEIGHT / _pages[_selectedPage].options().size() + 1, (CURSOR_HEIGHT / _pages[_selectedPage].options().size() + 1), true);
			}

			bool modified = wasOptionModified(option);

			printSmall(false, SCREEN_WIDTH - 12, 30 + (i - _topCursor) * 14, _pages[_selectedPage].options()[i].displayName().c_str(), Alignment::right, FontPalette::regular);
			if (selected < 0) continue;

			str = _pages[_selectedPage].options()[i].labels()[selected];
			if (modified)
				str += "*";
			printSmall(false, 12, 30 + (i - _topCursor) * 14, str.c_str(), Alignment::left, FontPalette::regular);
		}
	} else {
		printLarge(false, 6, 1, titleDisplayLength>=60*4 ? STR_SELECT_SEE_DESC_VER : _pages[_selectedPage].title().c_str());

		std::string str;
		for (int i = _topCursor; i < _bottomCursor; i++) {
			auto option = _pages[_selectedPage].options()[i];
			int selected = option.selected();

			if (i == _selectedOption) {
				if (currentTheme == 4) {
					printSmall(false, 4, 29 + (i - _topCursor) * 14, ">");
				}
				// print scroller on the other side
				drawScroller(30 + i * CURSOR_HEIGHT / _pages[_selectedPage].options().size() + 1, (CURSOR_HEIGHT / _pages[_selectedPage].options().size() + 1), false);
			}

			bool modified = wasOptionModified(option);

			printSmall(false, 12, 30 + (i - _topCursor) * 14, _pages[_selectedPage].options()[i].displayName().c_str(), Alignment::left, FontPalette::regular);
			if (selected < 0) continue;

			str = _pages[_selectedPage].options()[i].labels()[selected];
			if (modified)
				str += "*";

			printSmall(false, SCREEN_WIDTH - 12, 30 + (i - _topCursor) * 14, str.c_str(), Alignment::right, FontPalette::regular);
		}
	}

	// Divide CURSOR_HEIGHT into _subOption->values().size() pieces and get the ith piece.
	// Integer division is good enough for this case.
	// int scrollSections = CURSOR_HEIGHT / _pages[_selectedPage].options().size() + 1;
	// // Print a nice thick scroller.
	// printSmall(false, 252, (scrollSections * (_selectedOption)) + CURSOR_MIN, "|");
	// printSmall(false, 254, (scrollSections * (_selectedOption)) + CURSOR_MIN, "|");

	printSmall(false, 0, 173, _pages[_selectedPage].parent() < 0 ? STR_B_SAVE_EXIT : STR_B_BACK, Alignment::center);
	printSmall(false, 2, 173, "<  / "); // L / Y
	printSmall(false, 256 - 2, 173, " /  >", Alignment::right); // R / X

	updateText(false);
	updateText(true);
}

void SettingsGUI::setTopText(const std::string &text)
{
	_topText.clear();
	_topTextLines = 0;
	std::u16string _topTextStr(FontGraphic::utf8to16(text));
	std::vector<std::u16string> words;
	const int maxWidth = tileLook ? 226 : 240;
	std::size_t pos;

	// Process comment to stay within the box
	while ((pos = _topTextStr.find(' ')) != std::string::npos) {
		words.push_back(_topTextStr.substr(0, pos));
		_topTextStr = _topTextStr.substr(pos + 1);
	}
	if (_topTextStr.size())
		words.push_back(_topTextStr);
	std::u16string temp;
	for (auto word : words) {
		// Split word if the word is too long for a line
		int width = calcSmallFontWidth(word);
		if (width > maxWidth) {
			if (temp.length()) {
				_topText += temp + u"\n";
				_topTextLines++;
				temp = u"";
			}
			for (int i = 0; i < (float)width/maxWidth; i++) {
				word.insert((float)((i + 1) * word.length()) / ((width/maxWidth) + 1), u"\n");
			}
			_topText += word + u"\n";
			_topTextLines++;
			continue;
		}

		width = calcSmallFontWidth(temp + u" " + word);
		if (width > maxWidth) {
			_topText += temp + u"\n";
			_topTextLines++;
			temp = word;
		} else {
			temp += u" " + word;
		}
	}
	if (temp.size()) {
		_topText += temp;
		_topTextLines++;
	}
	
	// Ensure there are no newlines at the beggining / end
	while (_topText[0] == '\n')
		_topText = _topText.substr(1);
	while (_topText[_topText.length() - 1] == '\n')
		_topText = _topText.substr(0, _topText.length() - 2);
}

void SettingsGUI::drawSub()
{
	clearText();
	drawTopText();
	int selected = _subOption->selected();

	if (ms().rtl()) {
		printLarge(false, SCREEN_WIDTH - 6, 1, titleDisplayLength>=60*4 ? STR_SELECT_SEE_DESC_VER : _subOption->displayName().c_str(), Alignment::right);
		for (int i = _subTopCursor; i < _subBottomCursor; i++) {
			if (i == selected) {
				if (currentTheme == 4) {
					printSmall(false, SCREEN_WIDTH - 4, 29 + (i - _subTopCursor) * 14, "<", Alignment::right);
				}

				// print scroller on the other side
				drawScroller(30 + i * CURSOR_HEIGHT / _subOption->labels().size() + 1, (CURSOR_HEIGHT / _subOption->labels().size() + 1), true);
			}

			printSmall(false, SCREEN_WIDTH - 12, 30 + (i - _subTopCursor) * 14, _subOption->labels()[i].c_str(), Alignment::right, FontPalette::regular);
		}
	} else {
		printLarge(false, 6, 1, titleDisplayLength>=60*4 ? STR_SELECT_SEE_DESC_VER : _subOption->displayName().c_str());
		for (int i = _subTopCursor; i < _subBottomCursor; i++) {
			if (i == selected) {
				if (currentTheme == 4) {
					printSmall(false, 4, 29 + (i - _subTopCursor) * 14, ">");
				}

				// print scroller on the other side
				drawScroller(30 + i * CURSOR_HEIGHT / _subOption->labels().size() + 1, (CURSOR_HEIGHT / _subOption->labels().size() + 1), false);
			}

			printSmall(false, 12, 30 + (i - _subTopCursor) * 14, _subOption->labels()[i].c_str(), Alignment::left, FontPalette::regular);
		}
	}

	printSmall(false, 0, 173, STR_B_BACK, Alignment::center);

	updateText(false);
	updateText(true);
}

void SettingsGUI::drawTopText()
{
	if (ms().rtl()) {
		printSmall(true, SCREEN_WIDTH - 4, 0, titleDisplayLength>=60*4 ? STR_SELECT_SETTING_LIST : STR_NDS_BOOTSTRAP_VER + " " + bsVerText[ms().bootstrapFile], Alignment::right);
	} else {
		printSmall(true, 4, 0, titleDisplayLength>=60*4 ? STR_SELECT_SETTING_LIST : STR_NDS_BOOTSTRAP_VER + " " + bsVerText[ms().bootstrapFile]);
	}
	if (_topTextLines < 5 || currentTheme == 4)
		printSmall(true, 256 - 4, 174, "SaigeCFW 1.3 (TWLMenu++ " VER_NUMBER ")", Alignment::right);
	printSmall(true, 0, (currentTheme == 4 ? 96 : 138) - (calcSmallFontHeight(_topText) / 2), _topText, Alignment::center);
}

void SettingsGUI::rotatePage(int rotateAmount)
{
	// int pageIndex = (_selectedPage + rotateAmount) % (_pages.size());
	int pageIndex = (_selectedPage + rotateAmount);
	if (pageIndex < 0) pageIndex = _pages.size()-1;
	else if (pageIndex > ((int)_pages.size()) - 1) pageIndex = 0;
	_selectedPage = pageIndex;
	_bottomCursor = std::min<int>(_pages[_selectedPage].options().size(), rowsOn(_selectedPage));
	_topCursor = 0;
	_topText.clear();
	_selectedOption = 0;
	rotateOption(0);
}

void SettingsGUI::openPage(int page, int option)
{
	if (page < 0 || page >= (int)_pages.size())
		return;
	_selectedPage = page;
	const int count = _pages[_selectedPage].options().size();
	_selectedOption = std::max(0, std::min(option, count - 1));
	_topCursor = std::max(0, _selectedOption - rowsOn(_selectedPage) + 1);
	_bottomCursor = std::min<int>(count, _topCursor + rowsOn(_selectedPage));
	_topText.clear();
	rotateOption(0);
}

void SettingsGUI::backToParent()
{
	const int parent = _pages[_selectedPage].parent();
	auto &options = _pages[parent].options();
	int option = 0;
	for (int i = 0; i < (int)options.size(); i++) {
		if (options[i].link() == _selectedPage)
			option = i;
	}
	openPage(parent, option);
}

void SettingsGUI::rotateOptionValue(int rotateAmount)
{
	// Only the main menu pages have left-right option values. Sub menus only control one Option.
	if (inSub())
		return;
	if (_pages[_selectedPage].options().size() == 0) return;

	auto selectedOption = _pages[_selectedPage].options()[_selectedOption];
	int currentValueIndex = selectedOption.selected();
	int nextValueIndex = (currentValueIndex + rotateAmount + selectedOption.values().size()) % (selectedOption.values().size());
	if (currentValueIndex == -1)
		nextValueIndex = 0;
	auto nextValue = selectedOption.values()[nextValueIndex];

	if (auto action = std::get_if<Option::Bool>(&selectedOption.action())) {
		action->set(*std::get_if<bool>(&nextValue));
	}

	if (auto action = std::get_if<Option::Int>(&selectedOption.action())) {
		action->set(*std::get_if<int>(&nextValue));
	}

	if (auto action = std::get_if<Option::Str>(&selectedOption.action())) {
		action->set(*std::get_if<cstr>(&nextValue));
	}

	if (auto action = std::get_if<Option::Nul>(&selectedOption.action())) {
		action->set();
	}
	clearText();
}

void SettingsGUI::rotateOption(int rotateAmount)
{
	if (!inSub()) {
		// If we're not in the sub option menu, change the option.
		if ((_selectedOption + rotateAmount) < 0 || ((_selectedOption + rotateAmount) >= (int)_pages[_selectedPage].options().size())) {
			return;
		}

		if (_selectedOption + rotateAmount >= _bottomCursor) {
			_topCursor++;
			_bottomCursor++;
		}

		if (_selectedOption + rotateAmount < _topCursor) {
			_topCursor--;
			_bottomCursor--;
		}

		_selectedOption = (_selectedOption + rotateAmount) % (_pages[_selectedPage].options().size());
		setTopText(_pages[_selectedPage].options()[_selectedOption].longDescription());
	} else {
		if (_pages[_selectedPage].options().size() == 0) return;
		// Change the sub option instead.
		auto selectedOption = _pages[_selectedPage].options()[_selectedOption];
		auto &action = selectedOption.action_sub();
		if (action.sub()) {
			auto sub = *action.sub();
			int currentValueIndex = sub.selected();

			// Update cursors.
			if ((currentValueIndex + rotateAmount) < 0 || ((currentValueIndex + rotateAmount) >= (int)sub.values().size())) {
				// Prevent overflows...
				return;
			}

			if (currentValueIndex + rotateAmount >= _subBottomCursor) {
				_subTopCursor++;
				_subBottomCursor++;
			}

			if (currentValueIndex + rotateAmount < _subTopCursor) {
				_subTopCursor--;
				_subBottomCursor--;
			}

			int nextValueIndex = (currentValueIndex + rotateAmount) % (sub.values().size());
			if (currentValueIndex == -1) {
				nextValueIndex = 0;
			}
			auto nextValue = sub.values()[nextValueIndex];

			if (auto subaction = std::get_if<Option::Bool>(&sub.action())) {
				subaction->set(*std::get_if<bool>(&nextValue));
			}

			if (auto subaction = std::get_if<Option::Str>(&sub.action())) {
				subaction->set(*std::get_if<cstr>(&nextValue));
			}

			if (auto subaction = std::get_if<Option::Int>(&sub.action())) {
				int value = *std::get_if<int>(&nextValue);
				subaction->set(value);
			}
			if (auto subaction = std::get_if<Option::Nul>(&sub.action())) {
				subaction->set();
			}
		}
	}

	clearText();
}

void SettingsGUI::saveAndExit(int currentTheme)
{
	_isExited = true;
	mmEffectEx(currentTheme == 4 ? &snd().snd_saturn_back : &snd().snd_back);
	// Draw in between here.
	draw();

	fadeType = false;
	for (int i = 0; i < 25; i++) {
		swiWaitForVBlank();
	}
	ms().saveSettings();
	gs().saveSettings();
	bs().saveSettings();
	_isSaved = true;
	draw();
	for (int i = 0; i < 30; i++)
		swiWaitForVBlank();
	snd().stopBgMusic();

	if (_exitCallback != nullptr) {
		_exitCallback();
	}
}

// ---- The home menu's look ----

bool SettingsGUI::isGrid(int page)
{
	auto &options = _pages[page].options();
	return tileLook && options.size() <= 10 && std::any_of(options.begin(), options.end(), [](Option &option) { return option.link() >= 0; });
}

int SettingsGUI::tileColor(int page, int option)
{
	// Neighbours always differ. Continue's colour is first, because some themes only have that one.
	static const int order[] = {6, 2, 1, 5, 0, 3, 1, 5, 2, 7};
	auto &options = _pages[page].options();
	if (page == 0 && options[option].link() >= 0)
		return 7;
	return order[option % 10];
}

int SettingsGUI::pageColor(int page)
{
	const int parent = _pages[page].parent();
	if (parent < 0)
		return 1;
	auto &options = _pages[parent].options();
	for (int i = 0; i < (int)options.size(); i++) {
		if (options[i].link() == page)
			return tileColor(parent, i);
	}
	return 1;
}

void SettingsGUI::tileRect(int count, int i, int &x, int &y, int &w, int &h)
{
	const int rows = (count + 1) / 2;
	h = std::min(38, (166 - (rows - 1) * 4) / rows);
	y = 4 + (i / 2) * (h + 4);
	const bool alone = (i == count - 1 && count % 2 == 1);
	w = alone ? 244 : 119;
	x = (i % 2 == 0) ? 6 : 131;
	if (ms().rtl())
		x = 256 - x - w;
}

int SettingsGUI::gridInputs(int pressed)
{
	if (inSub() || !isGrid(_selectedPage))
		return pressed;
	const int arrows = KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT;
	if (!(pressed & arrows))
		return pressed;
	const int count = _pages[_selectedPage].options().size();
	const bool backwards = pressed & (ms().rtl() ? KEY_RIGHT : KEY_LEFT);
	int to = _selectedOption;
	if (pressed & KEY_UP) {
		to -= 2;
	} else if (pressed & KEY_DOWN) {
		to += 2;
		if (to == count && count % 2 == 1)
			to = count - 1; // The wide tile is below both columns
	} else if (backwards) {
		to -= to % 2;
	} else if (to % 2 == 0) {
		to++;
	}
	if (to >= 0 && to < count && to != _selectedOption) {
		mmEffectEx(&snd().snd_select);
		titleDisplayLength = 0;
		rotateOption(to - _selectedOption);
	}
	return pressed & ~arrows;
}

int SettingsGUI::touchInputs(int pressed, touchPosition &touch)
{
	if (!(pressed & KEY_TOUCH) || touch.py >= 170)
		return pressed;
	pressed &= ~KEY_TOUCH;
	if (!(keysDown() & KEY_TOUCH)) // Still held
		return pressed;

	int target = -1, current;
	if (!inSub() && isGrid(_selectedPage)) {
		current = _selectedOption;
		const int count = _pages[_selectedPage].options().size();
		for (int i = 0; i < count; i++) {
			int x, y, w, h;
			tileRect(count, i, x, y, w, h);
			if (touch.px >= x && touch.px < x + w && touch.py >= y && touch.py < y + h)
				target = i;
		}
	} else {
		current = inSub() ? _subOption->selected() : _selectedOption;
		const int top = inSub() ? _subTopCursor : _topCursor, bottom = inSub() ? _subBottomCursor : _bottomCursor;
		const int row = (touch.py - 5) / 27;
		if (touch.py >= 5 && top + row < bottom)
			target = top + row;
	}
	if (target < 0)
		return pressed;
	if (target == current)
		return pressed | KEY_A;
	mmEffectEx(&snd().snd_select);
	if (inSub()) {
		for (int i = std::abs(target - current); i > 0; i--)
			rotateOption(target > current ? 1 : -1);
	} else {
		rotateOption(target - current);
	}
	return pressed;
}

// Shortens text that is too long for its tile
static std::u16string fitted(const std::string &text, int width, bool large = false)
{
	std::u16string out = FontGraphic::utf8to16(text);
	auto measure = [large](const std::u16string &s) { return large ? calcLargeFontWidth(s) : calcSmallFontWidth(s); };
	if (measure(out) <= width)
		return out;
	while (!out.empty() && measure(out + u"...") > width)
		out.pop_back();
	return out + u"...";
}

static std::string valueText(Option &option)
{
	const int selected = option.selected();
	if (option.link() >= 0 || selected < 0 || selected >= (int)option.labels().size())
		return "";
	return option.labels()[selected] + (wasOptionModified(option) ? "*" : "");
}

void SettingsGUI::drawTiles()
{
	tileLookFollowTheme();
	clearText();
	drawTilesTopText();
	if (inSub())
		drawRows(_subOption.get());
	else if (isGrid(_selectedPage))
		drawGrid();
	else
		drawRows(nullptr);

	// With one screen, the description is behind SELECT
	const std::string help = titleDisplayLength >= 60*4 ? STR_SELECT_SEE_DESC_VER
		: (!inSub() && _pages[_selectedPage].parent() < 0) ? STR_B_SAVE_EXIT : STR_B_BACK;
	printSmall(false, 0, 174, help, Alignment::center);
	if (!inSub() && titleDisplayLength < 60*4) {
		printSmall(false, 6, 174, "< ", Alignment::left, FontPalette::user);
		printSmall(false, 250, 174, " >", Alignment::right, FontPalette::user);
	}
	updateText(false);
	updateText(true);
}

void SettingsGUI::drawGrid()
{
	const bool rtl = ms().rtl();
	auto &options = _pages[_selectedPage].options();
	const int count = options.size();
	// The chosen tile is last, so that its ring is on top
	for (int n = 0; n < count; n++) {
		const int i = n == count - 1 ? _selectedOption : n < _selectedOption ? n : n + 1;
		int x, y, w, h;
		tileRect(count, i, x, y, w, h);
		tileLookDrawTile(x, y, w, h, tileColor(_selectedPage, i), i == _selectedOption, false);
		tileLookDrawIcon(rtl ? x + w - 24 : x + 4, y + (h - 20) / 2, options[i].icon());

		const int textX = rtl ? x + w - 27 : x + 27, textW = w - 29;
		const Alignment align = rtl ? Alignment::right : Alignment::left;
		const std::string value = valueText(options[i]);
		if (value.empty()) {
			// A long name goes on two lines, as much as fits on the first
			const std::string &name = options[i].displayName();
			size_t cut = std::string::npos;
			if (calcSmallFontWidth(name) > textW) {
				for (size_t at = name.find(' '); at != std::string::npos; at = name.find(' ', at + 1)) {
					if (calcSmallFontWidth(name.substr(0, at)) <= textW)
						cut = at;
				}
			}
			if (cut == std::string::npos) {
				printSmall(false, textX, y + (h - smallFontHeight()) / 2, fitted(name, textW), align, FontPalette::tile);
			} else {
				const int textY = y + h / 2 - smallFontHeight();
				printSmall(false, textX, textY + 1, name.substr(0, cut), align, FontPalette::tile);
				printSmall(false, textX, textY + smallFontHeight() - 1, fitted(name.substr(cut + 1), textW), align, FontPalette::tile);
			}
		} else {
			const int textY = y + h / 2 - smallFontHeight();
			printSmall(false, textX, textY + 1, fitted(options[i].displayName(), textW), align, FontPalette::tile);
			printSmall(false, textX, textY + smallFontHeight() - 1, fitted(value, textW), align, FontPalette::tileDim);
		}
	}
}

void SettingsGUI::drawRows(Option *sub)
{
	const bool rtl = ms().rtl();
	auto &options = _pages[_selectedPage].options();
	const int color = sub && isGrid(_selectedPage) ? tileColor(_selectedPage, _selectedOption) : pageColor(_selectedPage);
	const int first = sub ? _subTopCursor : _topCursor, last = sub ? _subBottomCursor : _bottomCursor;
	const int count = sub ? sub->labels().size() : options.size();
	const int chosen = sub ? sub->selected() : _selectedOption;
	const int w = count > MAX_ELEMENTS ? 240 : 244, h = 23, x = rtl ? 250 - w : 6;
	const Alignment start = rtl ? Alignment::right : Alignment::left, end = rtl ? Alignment::left : Alignment::right;

	for (int pass = 0; pass < 2; pass++) { // The chosen one is last, so that its ring is on top
		for (int i = first; i < last; i++) {
			const bool selected = (i == chosen);
			if (selected != (pass == 1))
				continue;
			const int y = 7 + (i - first) * 27;
			const int textY = y + (h - smallFontHeight()) / 2;
			const int startX = rtl ? x + w - 9 : x + 9, endX = rtl ? x + 9 : x + w - 9;
			tileLookDrawTile(x, y, w, h, color, selected, true);
			if (sub) {
				printSmall(false, startX, textY, fitted(sub->labels()[i], w - 42), start, FontPalette::tile);
				if (selected)
					tileLookDrawIcon(rtl ? x + 8 : x + w - 28, y + 1, 'r');
				continue;
			}
			std::string value = options[i].link() >= 0 ? ">" : valueText(options[i]);
			if (selected && options[i].link() < 0 && options[i].labels().size() > 1)
				value = "< " + value + " >";
			const std::u16string shown = fitted(value, w * 3 / 5);
			printSmall(false, endX, textY, shown, end, selected ? FontPalette::tile : FontPalette::tileDim);
			printSmall(false, startX, textY, fitted(options[i].displayName(), w - 26 - calcSmallFontWidth(shown)), start, FontPalette::tile);
		}
	}
	tileLookDrawScrollbar(rtl ? 3 : 251, 7, 158, first, last - first, count);
}

void SettingsGUI::drawTilesTopText()
{
	const std::string version = titleDisplayLength >= 60*4 ? STR_SELECT_SETTING_LIST : "SaigeCFW 1.3";
	printSmall(true, 5, 3, version);
	printSmall(true, 251, 3, "TWLMenu++ " VER_NUMBER, Alignment::right, FontPalette::user);
	printSmall(true, 97, 53, fitted(_pages[_selectedPage].title(), 154), Alignment::left, FontPalette::user);

	// The chosen setting and what it does
	auto &options = _pages[_selectedPage].options();
	int top = 82;
	if (_topTextLines < 5 && !options.empty()) {
		printLarge(true, 0, 83, fitted(inSub() ? _subOption->displayName() : options[_selectedOption].displayName(), 230, true), Alignment::center);
		top = 99;
	}
	printSmall(true, 0, (top + 168 - calcSmallFontHeight(_topText)) / 2, _topText, Alignment::center);
	printSmall(true, 0, 174, STR_NDS_BOOTSTRAP_VER + " " + bsVerText[ms().bootstrapFile], Alignment::center, FontPalette::user);
}
