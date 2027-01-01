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

/** LXJ-770: select-stage motion state of one seat, mirroring the same-engine reference client
 *  (luna-plus CharSelect.cpp ChangeBaseMotion / ChangeMotion SelBefore / SelAfter / SelAfterstop / SelBack
 *  and the old Motion.h numbering 290/294/298/302 + 37/42/2/40). */
enum class ELXJSelectSeatAnim : uint8
{
	Before,     // idle loop on the standpoint (SelNBefore)
	After,      // one-shot transition when this character is selected (SelNAfter)
	AfterStop,  // selected base loop (SelNAfterstop, a standing pose)
	Back,       // one-shot transition when deselected (SelNBack) -> Before
};

/** LXJ-770: per-seat runtime state: the spawned base actor and the SelN motion driving its clip. */
struct FLXJSelectSeatRuntime
{
	TWeakObjectPtr<AActor> Base;
	ELXJSelectSeatAnim State = ELXJSelectSeatAnim::Before;
	/** Seconds left on the one-shot SelNAfter / SelNBack clip before the base loop takes over. */
	float TransitionRemaining = 0.f;
	int32 Sex = 0;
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

	/** LXJ-770: roster content signature currently shown on the stage (selection excluded). The actors
	 *  are rebuilt only when this changes (create / delete / commit / load). */
	FString ShownRosterSignature;

	/** LXJ-770: selected slot the stage was last driven to (INDEX_NONE = nothing selected). */
	int32 ShownSelectedIndex = INDEX_NONE;

	/** LXJ-770: false until the first spawn ran (the first tick spawns even an empty roster). */
	bool bSelectStageSpawned = false;

	/** LXJ-770: one entry per spawned seat, index = seat / standpoint index. */
	TArray<FLXJSelectSeatRuntime> SeatRuntimes;
};
