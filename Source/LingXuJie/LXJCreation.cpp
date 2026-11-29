// The character-creation screen's console switch.
//
// Header-only code cannot register a console variable eagerly: a function-local static inside an inline
// function is only constructed on first call, and the first call is the HUD's first draw. Measured on
// 2026-11-29: `LingXuJie.ShowCreation 1` typed before PIE was an unknown variable and SearchCVars returned
// {} - so the toggle silently did nothing. A namespace-scope variable here is constructed when the module
// loads, which is what "the CVar exists" has to mean for a console command to work.

#include "LXJCreation.h"

namespace LXJCreation
{
	TAutoConsoleVariable<int32> CVarShowCreation(
		TEXT("LingXuJie.ShowCreation"),
		0,
		TEXT("1 = draw the character-creation screen over the game (arrows to pick, Enter to log the choice)."),
		ECVF_Default);
}
