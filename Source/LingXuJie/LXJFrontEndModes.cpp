#include "LXJFrontEndModes.h"

#include "LXJCharMakeHUD.h"
#include "LXJCharMakePawn.h"

// A scene with no player pawn. bStartPlayersAsSpectators is protected, so each derived constructor sets
// its own - a free helper cannot reach it.
ALXJLoginGameMode::ALXJLoginGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
}

ALXJCharMakeGameMode::ALXJCharMakeGameMode()
{
	DefaultPawnClass = ALXJCharMakePawn::StaticClass();
	HUDClass = ALXJCharMakeHUD::StaticClass();
}

ALXJSelectGameMode::ALXJSelectGameMode()
{
	DefaultPawnClass = nullptr;
	bStartPlayersAsSpectators = true;
}
