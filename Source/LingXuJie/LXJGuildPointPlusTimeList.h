// Authoritative guild point plus time list reader (LXJ-624).
//
// Reads /Game/Data/DT_GuildPointPlusTimeList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/GuildPointPlustimeList.bin by Tools/authoritative_tables.py).  A missing
// table is reported once and returns an empty catalog / null.  The 4 data rows are literal 6-field
// lines (EntryId, Kind, DisplayName, Value1, Value2, Value3); the column meanings are not
// interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJGuildPointPlusTimeListDef
{
	/** Client line field 0: unique row id, 1..4 consecutive ascending. */
	int32 EntryId = 0;

	/** Client line field 1: literal kind 0..3. */
	int32 Kind = 0;

	/** Client line field 2: literal GBK display name kept verbatim. */
	FString DisplayName;

	/** Client line field 3: literal integer, 60 on all 4 rows. */
	int32 Value1 = 0;

	/** Client line field 4: literal integer, 7000/8500/9500. */
	int32 Value2 = 0;

	/** Client line field 5: literal integer, 20/20/20/10. */
	int32 Value3 = 0;
};

namespace LXJGuildPointPlusTimeList
{
	/** All 4 client rows sorted by EntryId ascending. Built once from DT_GuildPointPlusTimeList. */
	const TArray<FLXJGuildPointPlusTimeListDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing. */
	const FLXJGuildPointPlusTimeListDef* FindByEntryId(int32 EntryId);
}
