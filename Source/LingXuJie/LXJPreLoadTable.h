// Rows of the authoritative per-map preload monster list (LXJ-612).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_PreLoad, imported from Assets/Data/PreLoad.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Client/PreLoadData.bin #MAPNUM lines (CMHFile version base 20040308, 15 maps): the monster kinds
// the client preloads for a map (CMHMap::LoadPreData reads GetPreDataInfo(MapNum)->Count /
// Kind[ePreLoad_Monster] -> GetMonsterListInfo(id) -> ChxName, _Client_LUNA_MHMap.cpp:159-163).
// The #MAPEFFECT / #EFFECT lines of that file are recorded in Assets/Data/preload_schema.json
// only and are deliberately NOT columns of this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPreLoadTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPreLoadRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client #MAPNUM field 1: the map id, also the decimal row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PreLoad")
	int32 MapId = 0;

	/** Client #MAPNUM field 2: number of monster kinds preloaded for MapId (6..20). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PreLoad")
	int32 MonsterCount = 0;

	/** Client #MAPNUM fields 3..n: space-separated monster ids; each resolves in DT_Monster. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PreLoad")
	FString MonsterIds;
};
