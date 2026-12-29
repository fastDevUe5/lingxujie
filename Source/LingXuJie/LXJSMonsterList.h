// Authoritative client SMonsterList reader (LXJ-650).
//
// Reads /Game/Data/DT_SMonsterList (official UDataTable asset imported from the fixed CN2025
// client's Resource/SMonsterList.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The table has 2 rows (EntryIndex 0..1),
// each with a literal LeadingValue (read and discarded by the client loader) and a FileName.
// The column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSMonsterListDef
{
	/** 0-based loop index in source order (also the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Source column 0 literal (read and discarded by the loader). Meaning NOT interpreted. */
	int32 LeadingValue = 0;

	/** Source column 1 literal file name (e.g. sBoss001.bin). Meaning NOT interpreted. */
	FString FileName;
};

namespace LXJSMonsterLists
{
	/**
	 * All 2 client rows in ascending EntryIndex order (source order).
	 * Built once from the DT_SMonsterList table.
	 */
	const TArray<FLXJSMonsterListDef>& All();

	/** Looks a row up by its entry index; nullptr when missing or out of range. */
	const FLXJSMonsterListDef* FindByEntryIndex(int32 EntryIndex);
}
