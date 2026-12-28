// Authoritative titan upgrade chain reader (LXJ-618).
//
// Reads /Game/Data/DT_TitanUpgradeInfo (official UDataTable asset imported from the fixed CN2025
// client's Resource/TitanUpgradeInfo.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 55 rows are literal 12-field lines
// forming 20 chains (15 of length 3, 5 of length 2) whose roots equal the 20 distinct third-column
// ids of TitanPartsKind.bin; the chain meaning is not interpreted and no prototype behaviour reads
// this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTitanUpgradeDef
{
	/** Client line field 0: source item id of this upgrade step. */
	int32 UpgradeId = 0;

	/** Client line field 1: next UpgradeId in the chain, or 0 on terminal rows. */
	int32 NextItemId = 0;

	/** Client line field 2: literal cost integer. */
	int32 UpgradeCost = 0;

	/** Client line field 3: material slot count. */
	int32 MaterialCount = 0;

	/** Client line field 4: first material item id (0 on terminal rows). */
	int32 Material1Id = 0;

	/** Client line field 5: first material quantity. */
	int32 Material1Qty = 0;

	/** Client line field 6: second material item id (0 on terminal rows). */
	int32 Material2Id = 0;

	/** Client line field 7: second material quantity. */
	int32 Material2Qty = 0;

	/** Client line field 8: third material item id (0 on terminal rows). */
	int32 Material3Id = 0;

	/** Client line field 9: third material quantity. */
	int32 Material3Qty = 0;

	/** Client line field 10: fourth material item id (0 on terminal rows). */
	int32 Material4Id = 0;

	/** Client line field 11: fourth material quantity. */
	int32 Material4Qty = 0;
};

namespace LXJTitanUpgrades
{
	/** All 55 client rows sorted by UpgradeId ascending. Built once from DT_TitanUpgradeInfo. */
	const TArray<FLXJTitanUpgradeDef>& All();

	/** Looks a row up by its UpgradeId; nullptr when missing. */
	const FLXJTitanUpgradeDef* FindByUpgradeId(int32 UpgradeId);

	/**
	 * Looks a row up by its NextItemId (the row whose NextItemId equals the argument); nullptr
	 * when missing or when the argument is 0 (terminal rows all carry NextItemId == 0).
	 */
	const FLXJTitanUpgradeDef* FindByNextItemId(int32 NextItemId);
}
