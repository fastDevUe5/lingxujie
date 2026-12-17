#include "LXJFlowSubsystem.h"

#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"

// LogTemp matches the rest of the project's [LingXuJie] lines, which log_scan reads. A macro rather than a
// helper: FString::Printf takes varargs, not a va_list, so a forwarding function would not compile.
#define FLOW_LOG(Format, ...) \
	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] FLOW: " Format), ##__VA_ARGS__)

ULXJFlowSubsystem* ULXJFlowSubsystem::Get(const UObject* WorldContextObject)
{
	if (!WorldContextObject)
	{
		return nullptr;
	}
	UGameInstance* GameInstance = UGameplayStatics::GetGameInstance(WorldContextObject);
	return GameInstance ? GameInstance->GetSubsystem<ULXJFlowSubsystem>() : nullptr;
}

void ULXJFlowSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	// The default is what the client's CharMake_SelectOption table calls the first option: 侠士 / 啡色短发1 / 鹰眼1 / 剑.
	CharacterDef = FLXJCharacterDef();
	FLOW_LOG(TEXT("subsystem ready (defaults: %s)"), *CharacterDef.ToLogString());
}

void ULXJFlowSubsystem::Deinitialize()
{
	FLOW_LOG(TEXT("subsystem released"));
	Super::Deinitialize();
}

void ULXJFlowSubsystem::TravelTo(FName MapName)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		FLOW_LOG(TEXT("no world; cannot travel to %s"), *MapName.ToString());
		return;
	}
	FLOW_LOG(TEXT("travel -> %s (has character = %s)"), *MapName.ToString(),
		bHasCharacterDef ? TEXT("yes") : TEXT("no"));
	UGameplayStatics::OpenLevel(World, MapName);
}

void ULXJFlowSubsystem::BeginLogin()
{
	TravelTo(LoginMap());
}

void ULXJFlowSubsystem::StartCharMake()
{
	TravelTo(CharMakeMap());
}

void ULXJFlowSubsystem::CommitCharacter(const FLXJCharacterDef& Definition)
{
	CharacterDef = Definition;
	bHasCharacterDef = true;
	FLOW_LOG(TEXT("character committed: %s"), *CharacterDef.ToLogString());
	TravelTo(SelectMap());
}

bool ULXJFlowSubsystem::EnterWorld()
{
	UWorld* World = GetWorld();
	if (!World)
	{
		FLOW_LOG(TEXT("no world; cannot enter the game world"));
		return false;
	}
	FLOW_LOG(TEXT("enter world with %s: %s"),
		bHasCharacterDef ? TEXT("committed character") : TEXT("defaults (nothing was committed)"),
		*CharacterDef.ToLogString());
	UGameplayStatics::OpenLevel(World, WorldMap());
	return true;
}
