// The flow between scenes: login -> character creation -> character select -> world.
//
// Scenes are separate maps with their own GameMode (see Docs/SCENE-ARCHITECTURE.md). The only thing that
// has to survive a map change is the character definition, and UGameInstance is the object the engine keeps
// alive across OpenLevel - its subsystems are the official place for session-scoped state
// (UGameInstance::GetSubsystem, Engine/Classes/Engine/GameInstance.h:440). So the flow lives here and the
// scenes stay ignorant of each other.
//
// LXJ-566: the flow now carries a local roster of up to five character definitions (the five
// $PUSHUPBTN slots of CharSelectDlg.bin) and persists it with a USaveGame object. This is a local
// replica save, not the original client's account/server protocol (which is not available).

#pragma once

#include "CoreMinimal.h"
#include "LXJCharacterDef.h"
#include "LXJOfflineFrontend.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "LXJFlowSubsystem.generated.h"

UCLASS()
class LINGXUJIE_API ULXJFlowSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	/** The five character-slot buttons of CharSelectDlg.bin. */
	static constexpr int32 MaxCharacterSlots = 5;

	/** Convenience: the subsystem of the game instance that owns this object, or null. */
	UFUNCTION(BlueprintPure, Category = "LingXuJie|Flow", meta = (WorldContext = "WorldContextObject"))
	static ULXJFlowSubsystem* Get(const UObject* WorldContextObject);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Front end: show the login scene. */
	UFUNCTION(BlueprintCallable, Category = "LingXuJie|Flow")
	void BeginLogin();

	/** Front end: open the character-creation scene. */
	UFUNCTION(BlueprintCallable, Category = "LingXuJie|Flow")
	void StartCharMake();

	/**
	 * LXJ-724 (owner ruling 2026-12-30): the creation panel's cancel closes the dialog like the
	 * original CMID_CharCancel - CreationCancelled travels back to the character-select scene.
	 * Plain method (not reflected), so adding it does not change the UCLASS layout.
	 */
	bool CancelCharMake();

	/** Creation scene: store the choice and open the character-select scene. false = roster is full. */
	UFUNCTION(BlueprintCallable, Category = "LingXuJie|Flow")
	bool CommitCharacter(const FLXJCharacterDef& Definition);

	/** Login confirm: an existing roster goes to the select scene, an empty one to creation. */
	UFUNCTION(BlueprintCallable, Category = "LingXuJie|Flow")
	void ContinueAfterLogin();

	/** Select scene: enter the world with the selected character. */
	UFUNCTION(BlueprintCallable, Category = "LingXuJie|Flow")
	bool EnterWorld();

	/** The world's GameMode reads the selected definition when it spawns the player. */
	UFUNCTION(BlueprintPure, Category = "LingXuJie|Flow")
	const FLXJCharacterDef& GetCharacterDef() const;

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Flow")
	bool HasCharacterDef() const;

	/** LXJ-566 local roster: five slots, slot order = CharSelectDlg button order. */
	int32 GetCharacterCount() const { return Characters.Num(); }
	int32 GetSelectedCharacterIndex() const { return SelectedCharacterIndex; }
	/** Changes whenever the roster or its selection changes, so the select stage can follow it. */
	int32 GetRosterRevision() const { return RosterRevision; }
	const FLXJCharacterDef* GetCharacterAt(int32 Index) const;

	/** LXJ-782: the character occupying standpoint slot 0..4 (null when that seat is empty). The
	 *  select list row index, the seat index in L_CharSelect and NotifySelectRowClicked all use
	 *  this standpoint slot, while SelectCharacter / GetSelectedCharacterIndex use the compact
	 *  roster index (Characters is kept compact; every entry carries its Standpoint). */
	const FLXJCharacterDef* GetCharacterAtStandpoint(int32 Standpoint) const;
	int32 FindRosterIndexAtStandpoint(int32 Standpoint) const;

	/** Select scene: click a slot. false = the slot is empty. */
	bool SelectCharacter(int32 Index);

	/** Select scene: delete the selected character after the panel's confirmation. */
	bool DeleteSelectedCharacter();

	/**
	 * LXJ-600: world level ups write the new level back to the selected roster character and save.
	 * Clamps to 1..FLXJCharacterDef::MaxLevel. false = no selected character or save failed.
	 */
	bool SetSelectedCharacterLevel(int32 NewLevel);

	/** Map names in one place, so no scene hard-codes another scene's path. */
	static FName LoginMap() { return FName(TEXT("/Game/Maps/L_Login")); }
	static FName CharMakeMap() { return FName(TEXT("/Game/Maps/L_CharMake")); }
	static FName SelectMap() { return FName(TEXT("/Game/Maps/L_CharSelect")); }
	static FName WorldMap() { return FName(TEXT("/Game/Maps/L_ReplicaMap17")); }

	/**
	 * LXJ-718 (P3-01): offline front-end state machine accessors. The machine is an offline adaptation
	 * (see LXJOfflineFrontend.h); it is not an original-client scripting VM or network protocol claim.
	 */
	ELXJOfflineFrontendState GetOfflineFrontendState() const { return FrontendState; }
	int32 GetOfflineFrontendRevision() const { return FrontendRevision; }

	/** Notify the machine of an offline UI / scene event that does not itself travel (panel buttons, scene ready). */
	bool NotifyOfflineFrontend(ELXJOfflineFrontendEvent Event, const TCHAR* Caller);

private:
	void TravelTo(FName MapName);
	void LoadRoster();
	bool SaveRoster();
	FLXJOfflineFrontendFacts MakeOfflineFrontendFacts(bool bSlotOccupied) const;
	bool AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent Event, const FLXJOfflineFrontendFacts& Facts, const TCHAR* Caller);

	UPROPERTY(Transient)
	TArray<FLXJCharacterDef> Characters;

	UPROPERTY(Transient)
	int32 SelectedCharacterIndex = INDEX_NONE;

	/** Plain runtime counter: not part of the save file. */
	int32 RosterRevision = 0;

	/** LXJ-718 offline front-end machine state (plain runtime values, not part of the save file). */
	ELXJOfflineFrontendState FrontendState = ELXJOfflineFrontendState::Boot;
	int32 FrontendRevision = 0;
};
