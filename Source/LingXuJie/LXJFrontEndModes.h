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

struct FLXJCharacterDef;
class ULXJLoginWidget;
class ULXJSelectWidget;

/** Title / login scene: the front screen (LXJ-523: original IDDlg login panel as UMG). */
UCLASS()
class LINGXUJIE_API ALXJLoginGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ALXJLoginGameMode();

	/** LXJ-523: the panel created on the first Tick (LingXuJie.LoginPanelCheck reads it). */
	virtual void Tick(float DeltaSeconds) override;

	ULXJLoginWidget* GetLoginPrompt() const { return LoginPrompt; }

private:
	UPROPERTY(Transient)
	TObjectPtr<ULXJLoginWidget> LoginPrompt;
};

/** Character creation: the camera pawn, the $CHARMAKEDLG panel, and the character it spawns. */
UCLASS()
class LINGXUJIE_API ALXJCharMakeGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ALXJCharMakeGameMode();

	virtual void StartPlay() override;

	/** Show the definition's hair and face options (one actor per option; visibility switch). */
	void ApplyAppearance(const FLXJCharacterDef& Definition);

private:
	/**
	 * Spawns the part-based character being made: one base body actor plus one actor per hair and face
	 * option, all on the client's 95-bone rig and playing the same stand clip. The client does the same
	 * in CCharMake::Init, which is why nothing is pre-placed in the level (NEXT-SESSION 334/335).
	 */
	void SpawnPreviewCharacter();

	/** Places the creation panel (UMG widget) in the scene, to the right of the character's centre. */
	void SpawnCreationPanel(AActor* CharacterActor);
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

	/** LXJ-521: the panel created on the first tick (LingXuJie.SelectPanelCheck reads it). */
	ULXJSelectWidget* GetSelectPrompt() const { return SelectPrompt; }

private:
	/** Minimal UMG prompt (name + Enter/Esc hints); created on the first Tick that has a player controller. */
	UPROPERTY(Transient)
	TObjectPtr<ULXJSelectWidget> SelectPrompt;

	/** LXJ-566: roster revision currently shown on the stage (-1 = nothing spawned yet). */
	int32 ShownRosterRevision = -1;
};
