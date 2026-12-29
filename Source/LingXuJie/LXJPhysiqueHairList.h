// Authoritative client physique hair list reader (LXJ-648).
//
// Reads /Game/Data/DT_PhysiqueHairList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/PhysiqueHairList.bin by Tools/authoritative_tables.py). A
// missing table is reported once and returns an empty catalog / null. 193 entries
// (EntryIndex 0..192), token 0 is 0/1 (98 then 95 rows), token 1 is a 5-digit id (104
// distinct, all in DT_Item.ItemId). Column names are candidate labels, not interpreted, and
// no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJPhysiqueHairListDef
{
	/** 0-based line index in source order (same as the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Source token 0 (0/1). Candidate label Gender; meaning NOT interpreted. */
	int32 Gender = 0;

	/** Source token 1 (5-digit id). Candidate label ItemId; meaning NOT interpreted. */
	int32 ItemId = 0;
};

namespace LXJPhysiqueHairLists
{
	/** All 193 entries in ascending EntryIndex order (source order). Built once from DT_PhysiqueHairList. */
	const TArray<FLXJPhysiqueHairListDef>& All();

	/** Looks an entry up by its entry index; nullptr when missing or out of range. */
	const FLXJPhysiqueHairListDef* FindByIndex(int32 EntryIndex);
}
