#include "NXJGameSubsystem.h"
#include "NXJSaveGame.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

void UNXJGameSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	if (FParse::Param(FCommandLine::Get(), TEXT("NXJFresh")))
	{
		const bool bDeleted = UGameplayStatics::DeleteGameInSlot(SaveSlot, 0);
		UE_LOG(LogTemp, Display, TEXT("[NewClient] SAVE fresh=%d slot=%s"), bDeleted ? 1 : 0, *SaveSlot);
	}

	ReloadFromDisk();
}

UNXJGameSubsystem* UNXJGameSubsystem::Get(const UObject* WorldContextObject)
{
	if (!WorldContextObject)
	{
		return nullptr;
	}
	const UWorld* World = WorldContextObject->GetWorld();
	UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
	return GameInstance ? GameInstance->GetSubsystem<UNXJGameSubsystem>() : nullptr;
}

void UNXJGameSubsystem::ReloadFromDisk()
{
	bHasSavedState = false;
	DefeatCount = 0;
	PlayerDeathCount = 0;

	if (!UGameplayStatics::DoesSaveGameExist(SaveSlot, 0))
	{
		LastStatus = TEXT("NEW GAME");
		return;
	}

	UNXJSaveGame* Save = Cast<UNXJSaveGame>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0));
	if (!Save)
	{
		LastStatus = TEXT("LOAD FAILED");
		UE_LOG(LogTemp, Warning, TEXT("[NewClient] SAVE load-at-start failed slot=%s"), *SaveSlot);
		return;
	}

	bHasSavedState = true;
	SavedHealth = Save->PlayerHealth;
	SavedLocation = Save->PlayerLocation;
	SavedRotation = Save->PlayerRotation;
	DefeatCount = Save->DefeatCount;
	PlayerDeathCount = Save->PlayerDeathCount;
	LastStatus = TEXT("LOADED");
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SAVE load-at-start ok defeats=%d deaths=%d hp=%.0f slot=%s"),
		DefeatCount, PlayerDeathCount, SavedHealth, *SaveSlot);
}

bool UNXJGameSubsystem::SavePlayerState(float Health, FVector Location, FRotator Rotation)
{
	UNXJSaveGame* Save = Cast<UNXJSaveGame>(UGameplayStatics::CreateSaveGameObject(UNXJSaveGame::StaticClass()));
	if (!Save)
	{
		LastStatus = TEXT("SAVE FAILED");
		OnStateChanged.Broadcast();
		return false;
	}

	Save->PlayerHealth = Health;
	Save->PlayerLocation = Location;
	Save->PlayerRotation = Rotation;
	Save->DefeatCount = DefeatCount;
	Save->PlayerDeathCount = PlayerDeathCount;

	const bool bSaved = UGameplayStatics::SaveGameToSlot(Save, SaveSlot, 0);
	if (bSaved)
	{
		bHasSavedState = true;
		SavedHealth = Health;
		SavedLocation = Location;
		SavedRotation = Rotation;
		LastStatus = TEXT("SAVED");
		UE_LOG(LogTemp, Display, TEXT("[NewClient] SAVE ok defeats=%d deaths=%d hp=%.0f slot=%s"),
			DefeatCount, PlayerDeathCount, SavedHealth, *SaveSlot);
	}
	else
	{
		LastStatus = TEXT("SAVE FAILED");
		UE_LOG(LogTemp, Error, TEXT("[NewClient] SAVE failed slot=%s"), *SaveSlot);
	}

	OnStateChanged.Broadcast();
	return bSaved;
}

bool UNXJGameSubsystem::LoadSavedGame()
{
	if (!UGameplayStatics::DoesSaveGameExist(SaveSlot, 0))
	{
		bHasSavedState = false;
		LastStatus = TEXT("NO SAVE");
		OnStateChanged.Broadcast();
		UE_LOG(LogTemp, Display, TEXT("[NewClient] LOAD no-save slot=%s"), *SaveSlot);
		return false;
	}

	UNXJSaveGame* Save = Cast<UNXJSaveGame>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0));
	if (!Save)
	{
		LastStatus = TEXT("LOAD FAILED");
		OnStateChanged.Broadcast();
		UE_LOG(LogTemp, Error, TEXT("[NewClient] LOAD failed slot=%s"), *SaveSlot);
		return false;
	}

	bHasSavedState = true;
	SavedHealth = Save->PlayerHealth;
	SavedLocation = Save->PlayerLocation;
	SavedRotation = Save->PlayerRotation;
	DefeatCount = Save->DefeatCount;
	PlayerDeathCount = Save->PlayerDeathCount;
	LastStatus = TEXT("LOADED");
	OnStateChanged.Broadcast();
	UE_LOG(LogTemp, Display, TEXT("[NewClient] LOAD ok defeats=%d deaths=%d hp=%.0f slot=%s"),
		DefeatCount, PlayerDeathCount, SavedHealth, *SaveSlot);
	return true;
}

void UNXJGameSubsystem::ResetProgress(bool bDeleteSaveFile)
{
	if (bDeleteSaveFile)
	{
		UGameplayStatics::DeleteGameInSlot(SaveSlot, 0);
	}

	bHasSavedState = false;
	DefeatCount = 0;
	PlayerDeathCount = 0;
	SavedHealth = 100.0f;
	SavedLocation = FVector(0.0f, 0.0f, 100.0f);
	SavedRotation = FRotator::ZeroRotator;
	LastStatus = TEXT("RESET");
	OnStateChanged.Broadcast();
	UE_LOG(LogTemp, Display, TEXT("[NewClient] SAVE reset slot=%s"), *SaveSlot);
}

void UNXJGameSubsystem::NotifyTargetDefeated()
{
	++DefeatCount;
	LastStatus = TEXT("TARGET DEFEATED");
	OnStateChanged.Broadcast();
	UE_LOG(LogTemp, Display, TEXT("[NewClient] COUNT defeats=%d deaths=%d"), DefeatCount, PlayerDeathCount);
}

void UNXJGameSubsystem::NotifyPlayerDied()
{
	++PlayerDeathCount;
	LastStatus = TEXT("PLAYER DIED");
	OnStateChanged.Broadcast();
	UE_LOG(LogTemp, Display, TEXT("[NewClient] COUNT defeats=%d deaths=%d"), DefeatCount, PlayerDeathCount);
}
