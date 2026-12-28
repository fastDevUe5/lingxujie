// Rows of the authoritative quest regen table (LXJ-630).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_QuestRegen, imported from Assets/Data/QuestRegen.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/QuestScript/QuestRegen.bin directive values (CMHFile version base 20040308, simple decode,
// 2075 B -> 2061 B, strict UTF-8, 16 $REGENTYPE blocks x 8 lines = 128 lines, CRLF x 127 with no
// trailing newline): Regentype (= 1..16, also the row name), Condition, MonsterArg, MonsterId,
// Radius, OnePosX/OnePosY, PosType, PosX/PosY, PosTail. The decimal literals keep the source's two
// fraction digits as FString (no float conversion). The directive semantics are NOT interpreted (no
// consumer was found in client or lunaref) and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJQuestRegenTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJQuestRegenRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Block header `$REGENTYPE\t<n>` (1..16); also the row name in decimal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	int32 Regentype = 0;

	/** `#CONDITION` token 1 (1 on all 16 blocks). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	int32 Condition = 0;

	/** `#MONSTER` token 1 (1 on all 16 blocks). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	int32 MonsterArg = 0;

	/** `#MONSTER` token 2: MonsterList MonsterId (163,162,164,165,179,180,179,180,399 x5,400 x5). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	int32 MonsterId = 0;

	/** `#RADIUS` token 1: 10 on Regentype 1-8 and 5 on Regentype 9-16. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	int32 Radius = 0;

	/** `#ONEPOS` token 1: literal two-decimal source string (e.g. 2628.10). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	FString OnePosX;

	/** `#ONEPOS` token 2: literal two-decimal source string (e.g. 2729.10). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	FString OnePosY;

	/** `#POSITION` token 1: 0 on all 16 blocks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	int32 PosType = 0;

	/** `#POSITION` token 2: literal 12499.63 on all 16 blocks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	FString PosX;

	/** `#POSITION` token 3: literal 5933.75 on all 16 blocks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	FString PosY;

	/** `#POSITION` token 4: 10 on all 16 blocks. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestRegen")
	int32 PosTail = 0;
};
