// What the character-creation screen produces, and the only thing that crosses scenes.
//
// The screen's own state (cursor, which row is being edited) stays in that scene; this struct is the
// handoff. It is deliberately plain data - no UObject pointers, no asset references - so the creation
// scene can be thrown away when the world loads without taking anything the world needs with it.
//
// Values follow the client's own table (tables/char_make_options.csv):
//   Sex    0 = 侠士, 1 = 侠女
//   Hair   CMID_ManHairType index 0..7      (8 styles)
//   Face   CMID_ManFaceType index 0..7      (8 faces)
//   Weapon CMID_WeaponType index 0..5       (剑 拳 刀 枪 弓 暗器)
//   Height / Build  0..1 slider position; the client turns them into scale 0.9 + r*0.2

#pragma once

#include "CoreMinimal.h"
#include "LXJCharacterDef.generated.h"

USTRUCT(BlueprintType)
struct LINGXUJIE_API FLXJCharacterDef
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	FString Name;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	uint8 Sex = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	uint8 Hair = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	uint8 Face = 0;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	uint8 Weapon = 0;

	/** 0..1 slider position, 0.5 = the client's default (scale 1.0). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	float Height = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	float Build = 0.5f;

	/** The client's conversion, CharMakeManager::ApplyScale: 0.9 + rate*0.2, i.e. 0.9..1.1. */
	FORCEINLINE float HeightScale() const { return 0.9f + FMath::Clamp(Height, 0.f, 1.f) * 0.2f; }
	FORCEINLINE float BuildScale() const { return 0.9f + FMath::Clamp(Build, 0.f, 1.f) * 0.2f; }

	/** One line for the log, so a handoff can be checked by grep. */
	FString ToLogString() const
	{
		return FString::Printf(TEXT("name=%s sex=%d hair=%d face=%d weapon=%d height=%.2f build=%.2f"),
			*Name, Sex, Hair, Face, Weapon, Height, Build);
	}
};
