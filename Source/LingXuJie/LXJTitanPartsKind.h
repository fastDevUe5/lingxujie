// Authoritative titan part kind reader (LXJ-619).
//
// Reads /Game/Data/DT_TitanPartsKind (official UDataTable asset imported from the fixed CN2025
// client's Resource/TitanPartsKind.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 92 rows are literal 3-field lines
// (ItemId, Kind, UpgradeRootId) grouped into 20 upgrade-root groups (17 of 4 rows, 3 of 8);
// the column meanings are not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTitanPartsKindDef
{
	/** Client line field 0: part item id. */
	int32 ItemId = 0;

	/** Client line field 1: literal kind value 0..3. */
	int32 Kind = 0;

	/** Client line field 2: one of the 20 chain-root UpgradeId values of DT_TitanUpgradeInfo. */
	int32 UpgradeRootId = 0;
};

namespace LXJTitanPartsKind
{
	/** All 92 client rows sorted by ItemId ascending. Built once from DT_TitanPartsKind. */
	const TArray<FLXJTitanPartsKindDef>& All();

	/** Looks a row up by its ItemId; nullptr when missing. */
	const FLXJTitanPartsKindDef* FindByItemId(int32 ItemId);

	/**
	 * All rows whose UpgradeRootId equals the argument, sorted by ItemId ascending; empty when
	 * the root is unknown.
	 */
	TArray<FLXJTitanPartsKindDef> FindByUpgradeRootId(int32 UpgradeRootId);
}
