// Authoritative client UserCommandList reader (LXJ-652).
//
// Reads /Game/Data/DT_UserCommandList (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/UserCommandList.bin by Tools/authoritative_tables.py). A
// missing table is reported once and returns an empty catalog / null. The table has 3 rows
// (ActionNumber 1..3), each with a UserAction simplified-Chinese label literal. The column
// meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJUserCommandListDef
{
	/** Source column 0: action number 1..3 (also the row name). Meaning NOT interpreted. */
	int32 ActionNumber = 0;

	/** Source column 1: simplified-Chinese action label literal (GBK). Meaning NOT interpreted. */
	FString UserAction;
};

namespace LXJUserCommandLists
{
	/**
	 * All 3 client rows in ascending ActionNumber order (source order).
	 * Built once from the DT_UserCommandList table.
	 */
	const TArray<FLXJUserCommandListDef>& All();

	/** Looks a row up by its action number; nullptr when missing or out of range. */
	const FLXJUserCommandListDef* FindByActionNumber(int32 ActionNumber);
}
