// Authoritative per-map monster info reader (LXJ-610).
//
// Reads /Game/Data/DT_MonsterInMap (official UDataTable asset imported from the fixed CN2025
// client's Client/MonsterInfoInMap.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null: no prototype behaviour is touched.
// RangeMin/RangeMax are inferred candidate values (see Assets/Data/monster_in_map_schema.json);
// nothing in the game consumes them yet.

#pragma once

#include "CoreMinimal.h"

struct FLXJMonsterInMapDef
{
	/** Client MonsterInfoInMap field 0 (also the row name). */
	int32 MapId = 0;

	/** Client MonsterInfoInMap field 1: the Korean map name. */
	FString MapName;

	/** Candidate (inferred) lower bound of the map's monster level range; not proven. */
	int32 RangeMin = 0;

	/** Candidate (inferred) upper bound of the map's monster level range; not proven. */
	int32 RangeMax = 0;
};

namespace LXJMonsterInMap
{
	/** The whole DT_MonsterInMap catalog (14 rows), built once from the DataTable. Empty when missing. */
	const TArray<FLXJMonsterInMapDef>& All();

	/** Looks a map up by its client map id; nullptr when the row or the table is missing. */
	const FLXJMonsterInMapDef* FindMap(int32 MapId);
}
