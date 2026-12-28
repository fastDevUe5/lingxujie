// Authoritative guild level reader (LXJ-629).
//
// Reads /Game/Data/DT_GuildLevel (official UDataTable asset imported from the fixed CN2025
// client's Resource/GuildLevel.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 4 rows are literal bare integers
// (EntryId = 1-based line number, Value); the column meanings are not interpreted and no
// prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJGuildLevelDef
{
	/** 1-based line number of the source row (1..4). */
	int32 EntryId = 0;

	/** Literal integer on that line (100000, 300000, 500000, 1000000). */
	int32 Value = 0;
};

namespace LXJGuildLevels
{
	/** All 4 client rows sorted by EntryId ascending. Built once from DT_GuildLevel. */
	const TArray<FLXJGuildLevelDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing. */
	const FLXJGuildLevelDef* FindByEntryId(int32 EntryId);
}
