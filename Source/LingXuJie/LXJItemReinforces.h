// Authoritative item reinforce list reader (LXJ-622).
//
// Reads /Game/Data/DT_ItemReinforceList (official UDataTable asset imported from the fixed CN2025
// client's Resource/itemReinforceList.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 40 rows are literal 4-field lines
// (ItemId, Code, Value1, Value2); the column meanings are not interpreted and no prototype
// behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJItemReinforceListDef
{
	/** Client line field 0: unique row item id. */
	int32 ItemId = 0;

	/** Client line field 1: literal code 1..20 (each value on exactly 2 rows). */
	int32 Code = 0;

	/** Client line field 2: literal decimal text. */
	FString Value1;

	/** Client line field 3: literal decimal text. */
	FString Value2;
};

namespace LXJItemReinforces
{
	/** All 40 client rows sorted by ItemId ascending. Built once from DT_ItemReinforceList. */
	const TArray<FLXJItemReinforceListDef>& All();

	/** Looks a row up by its ItemId; nullptr when missing. */
	const FLXJItemReinforceListDef* FindByItemId(int32 ItemId);
}
