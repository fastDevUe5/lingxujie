// Authoritative client PlusItemEffect reader (LXJ-650).
//
// Reads /Game/Data/DT_PlusItemEffect (official UDataTable asset imported from the fixed CN2025
// client's Resource/Client/PlusItemEffect.bin by Tools/authoritative_tables.py). A missing
// table is reported once and returns an empty catalog / null. The table has 6 records
// (ItemType 1..6), each with 20 .chx name tokens (ChxName1..20) stored verbatim. The column
// meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJPlusItemEffectDef
{
	/** Record header word (table key, also the row name). Meaning NOT interpreted. */
	int32 ItemType = 0;

	/** Record name tokens 1..20 in source order, verbatim. Meaning NOT interpreted. */
	TArray<FString> ChxNames;
};

namespace LXJPlusItemEffects
{
	/**
	 * All 6 client records in ascending ItemType order (source order).
	 * Built once from the DT_PlusItemEffect table.
	 */
	const TArray<FLXJPlusItemEffectDef>& All();

	/** Looks a record up by its item type; nullptr when missing or out of range. */
	const FLXJPlusItemEffectDef* FindByItemType(int32 ItemType);
}
