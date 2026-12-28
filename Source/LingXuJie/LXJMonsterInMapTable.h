// Rows of the authoritative per-map monster info table (LXJ-610).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_MonsterInMap, imported from Assets/Data/MonsterInMap.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Client/MonsterInfoInMap.bin table (CMHFile version base 20040308, simple container, CP949, 14 rows
// x 3 tab fields). MapId/MapName are decoded values; RangeMin/RangeMax are only an INFERRED
// candidate monster level range (see Assets/Data/monster_in_map_schema.json) and are NOT consumed
// by gameplay.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJMonsterInMapTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJMonsterInMapRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client MonsterInfoInMap field 0: the map id, also the decimal row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MapMonsters")
	int32 MapId = 0;

	/** Client MonsterInfoInMap field 1: the Korean map name (CP949 in the source, UTF-8 in the CSV). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MapMonsters")
	FString MapName;

	/** First of the two integers of field 2. INFERRED candidate monster level range, not proven. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MapMonsters")
	int32 RangeMin = 0;

	/** Second of the two integers of field 2. INFERRED candidate monster level range, not proven. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MapMonsters")
	int32 RangeMax = 0;
};
