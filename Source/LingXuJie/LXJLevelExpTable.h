// Rows of the authoritative level experience curve (LXJ-607).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_LevelExp, imported from Assets/Data/LevelExp.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// characterExpPoint table (client/Resource/characterExpPoint.bin, CMHFile version base 20150413,
// 100 rows: Level 1..100). The game currently plays to LevelCap 60; the remaining rows are kept
// untouched for later caps. Nothing here invents a fallback value.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJLevelExpTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJLevelExpRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Character level (the row name is its decimal string). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Progress")
	int32 Level = 0;

	/** Experience required to advance from Level to Level + 1 (client value as int64). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Progress")
	int64 ExpRequired = 0;
};
