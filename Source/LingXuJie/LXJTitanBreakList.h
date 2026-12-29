// Authoritative client titan break list reader (LXJ-649).
//
// Reads /Game/Data/DT_TitanBreakList (official UDataTable asset imported from the fixed CN2025
// client's Resource/TitanBreakList.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The list has 1 entry (EntryIndex 0, Value
// 100). The column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTitanBreakListDef
{
	/** 0-based entry index in source order (same as the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Single integer token of the entry line. Meaning NOT interpreted. */
	int32 Value = 0;
};

namespace LXJTitanBreakLists
{
	/** All entries in ascending EntryIndex order (source order). Built once from DT_TitanBreakList. */
	const TArray<FLXJTitanBreakListDef>& All();

	/** Looks an entry up by its entry index; nullptr when missing or out of range. */
	const FLXJTitanBreakListDef* FindByIndex(int32 EntryIndex);
}
