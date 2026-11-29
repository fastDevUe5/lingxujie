// The flow between scenes: login -> character creation -> character select -> world.
//
// Scenes are separate maps with their own GameMode (see Docs/SCENE-ARCHITECTURE.md). The only thing that
// has to survive a map change is the character definition, and UGameInstance is the object the engine keeps
// alive across OpenLevel - its subsystems are the official place for session-scoped state
// (UGameInstance::GetSubsystem, Engine/Classes/Engine/GameInstance.h:440). So the flow lives here and the
// scenes stay ignorant of each other.

#pragma once

#include "CoreMinimal.h"
#include "LXJCharacterDef.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "LXJFlowSubsystem.generated.h"

UCLASS()
class LINGXUJIE_API ULXJFlowSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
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

	/** Creation scene: store the choice and open the character-select scene. */
	UFUNCTION(BlueprintCallable, Category = "LingXuJie|Flow")
	void CommitCharacter(const FLXJCharacterDef& Definition);

	/** Select scene: enter the world with the committed character (or the default one). */
	UFUNCTION(BlueprintCallable, Category = "LingXuJie|Flow")
	bool EnterWorld();

	/** The world's GameMode reads this when it spawns the player. */
	UFUNCTION(BlueprintPure, Category = "LingXuJie|Flow")
	const FLXJCharacterDef& GetCharacterDef() const { return CharacterDef; }

	UFUNCTION(BlueprintPure, Category = "LingXuJie|Flow")
	bool HasCharacterDef() const { return bHasCharacterDef; }

	/** Map names in one place, so no scene hard-codes another scene's path. */
	static FName LoginMap() { return FName(TEXT("/Game/Maps/L_Login")); }
	static FName CharMakeMap() { return FName(TEXT("/Game/Maps/L_CharMake")); }
	static FName SelectMap() { return FName(TEXT("/Game/Maps/L_CharSelect")); }
	static FName WorldMap() { return FName(TEXT("/Game/Maps/LingXuJie")); }

private:
	void TravelTo(FName MapName);

	FLXJCharacterDef CharacterDef;
	bool bHasCharacterDef = false;
};
