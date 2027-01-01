// What the character-creation screen produces, and the only thing that crosses scenes.
//
// The screen's own state (cursor, which row is being edited) stays in that scene; this struct is the
// handoff. It is deliberately plain data - no UObject pointers, no asset references - so the creation
// scene can be thrown away when the world loads without taking anything the world needs with it.
//
// Values follow the fixed client's own table (Resource/Client/CharMake_SelectOption.bin):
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

	/**
	 * LXJ-782: the standpoint (0..4) this character occupies in the select hall, mirroring the
	 * reference SEND_CHARSELECT_INFO::StandingArrayNum[i]: the list row index IS the standpoint / seat
	 * index, so an empty slot leaves its row blank and a seat empty (reference 05: row 4 blank while
	 * row 5 is occupied, the centre floor seat taken and the pillar seat empty). Assigned to the
	 * first free slot by ULXJFlowSubsystem::CommitCharacter and kept when other characters are
	 * deleted (holes stay). Saves older than schema v2 have no field; MigrateRoster assigns it by
	 * roster order.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	uint8 Standpoint = 0;

	/** 0..1 slider position, 0.5 = the client's default (scale 1.0). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	float Height = 0.5f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character")
	float Build = 0.5f;

	/**
	 * LXJ-599: local roster character level. New characters start at the same level as the world
	 * progress component (1); the cap matches ULXJProgressComponent::LevelCap (60).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Character", meta = (ClampMin = "1", ClampMax = "60"))
	int32 Level = 1;
	static constexpr int32 MaxLevel = 60;

	/** LXJ-600: roster/progress invariant - any stored level is read back inside 1..MaxLevel. */
	int32 ClampedLevel() const { return FMath::Clamp(Level, 1, MaxLevel); }

	/** Store the canonical display name; surrounding whitespace is not part of it. */
	void SetName(const FString& InName)
	{
		Name = InName;
		Name.TrimStartAndEndInline();
	}

	/** Creation cannot commit an empty or whitespace-only name. Uniqueness is a separate service. */
	bool HasValidName() const { return !Name.TrimStartAndEnd().IsEmpty(); }

	/** The client resets appearance selections when the sex changes; unrelated choices stay untouched. */
	void SetSex(uint8 NewSex)
	{
		NewSex = NewSex == 0 ? 0 : 1;
		if (Sex == NewSex)
		{
			return;
		}
		Sex = NewSex;
		Hair = 0;
		Face = 0;
	}

	/** DataTable groups for the current sex; the panel and preview must never choose these independently. */
	static FName HairGroup(uint8 ForSex) { return FName(ForSex == 0 ? TEXT("man_hair") : TEXT("woman_hair")); }
	static FName FaceGroup(uint8 ForSex) { return FName(ForSex == 0 ? TEXT("man_face") : TEXT("woman_face")); }

	/** The client's conversion, CharMakeManager::ApplyScale: 0.9 + rate*0.2, i.e. 0.9..1.1. */
	FORCEINLINE float HeightScale() const { return 0.9f + FMath::Clamp(Height, 0.f, 1.f) * 0.2f; }
	FORCEINLINE float BuildScale() const { return 0.9f + FMath::Clamp(Build, 0.f, 1.f) * 0.2f; }

	/**
	 * LXJ-599: character-select slot label, following the reference list's "[Lv54] name" /
	 * "[Lv 5] name" layout (two-digit right-aligned level, one space before the name).
	 */
	FString SelectSlotLabel() const
	{
		return FString::Printf(TEXT("[Lv%2d] %s"), ClampedLevel(), *Name);
	}

	/** One line for the log, so a handoff can be checked by grep. */
	FString ToLogString() const
	{
		return FString::Printf(TEXT("name=%s sex=%d hair=%d face=%d weapon=%d height=%.2f build=%.2f level=%d"),
			*Name, Sex, Hair, Face, Weapon, Height, Build, Level);
	}
};
