// Authoritative per-map preload monster list reader (LXJ-612).
//
// Reads /Game/Data/DT_PreLoad (official UDataTable asset imported from the fixed CN2025 client's
// Client/PreLoadData.bin #MAPNUM lines by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty list / null.  The list is what the client preloads for a
// map (monster kind ids); it is NOT a spawn table (no coordinates, counts, or timers).

#pragma once

#include "CoreMinimal.h"

struct FLXJPreLoadDef
{
	/** Client #MAPNUM field 1: the map id (also the row name). */
	int32 MapId = 0;

	/** Client #MAPNUM field 2: number of monster ids listed for MapId. */
	int32 MonsterCount = 0;

	/** Client #MAPNUM fields 3..n parsed from the space-separated MonsterIds string. */
	TArray<int32> MonsterIds;
};

namespace LXJPreLoad
{
	/** All 15 client #MAPNUM rows (sorted by MapId), built once from DT_PreLoad. Empty when missing. */
	const TArray<FLXJPreLoadDef>& All();

	/** Looks a map up by its client map id; nullptr when the row or the table is missing. */
	const FLXJPreLoadDef* FindMap(int32 MapId);
}
