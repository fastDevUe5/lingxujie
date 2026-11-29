// The three front-end game modes: login, character creation, character select.
//
// Each scene is its own map and carries its own GameMode (World Settings > Default Game Mode), which is
// what keeps them isolated: the pawn, the controller and the HUD a scene uses are decided by that class,
// so no scene needs to know another exists (Docs/SCENE-ARCHITECTURE.md section 1).
//
// The login and select scenes deliberately spawn no pawn: ALXJCharacter polls global keys every frame for
// movement and combat, so "no gameplay input here" is achieved by not having it in the scene at all.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "LXJFrontEndModes.generated.h"

/** Title / login scene: background only, no pawn, no gameplay HUD. */
UCLASS()
class LINGXUJIE_API ALXJLoginGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ALXJLoginGameMode();

	/**
	 * Enter opens the character-creation scene. The client's login screen has a server list and a connect
	 * button; until that UI exists, one key is the whole entry point - deliberately the only behaviour of
	 * this scene, so the flow login -> create -> select -> world can be exercised as a chain.
	 */
	virtual void Tick(float DeltaSeconds) override;
};

/** Character creation: the camera pawn plus the $CHARMAKEDLG panel. */
UCLASS()
class LINGXUJIE_API ALXJCharMakeGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ALXJCharMakeGameMode();
};

/** Character select: stand-ins for the client's character slots; no pawn yet. */
UCLASS()
class LINGXUJIE_API ALXJSelectGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ALXJSelectGameMode();

	/**
	 * Enter confirms the slot and enters the world. It lives on the GameMode rather than a HUD so this
	 * scene needs no new class yet; a real slot list replaces it later (NEXT-SESSION 334).
	 */
	virtual void Tick(float DeltaSeconds) override;
};
