// Authoritative client Item_DragonBlessingOptionInfo reader (LXJ-654).
//
// Reads /Game/Data/DT_ItemDragonBlessingOptionInfo (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/Item_DragonBlessingOptionInfo.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 4 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJItemDragonBlessingOptionInfoDef
{
	/** Kind */
	FString Kind;

	/** Value1 */
	int32 Value1 = 0;

	/** Value2 */
	int32 Value2 = 0;

	/** Value3 */
	int32 Value3 = 0;

	/** Value4 */
	int32 Value4 = 0;

	/** Value5 */
	int32 Value5 = 0;

	/** Value6 */
	int32 Value6 = 0;

	/** Value7 */
	int32 Value7 = 0;

	/** Value8 */
	int32 Value8 = 0;

	/** Value9 */
	int32 Value9 = 0;

	/** Value10 */
	int32 Value10 = 0;

	/** Value11 */
	int32 Value11 = 0;

	/** Value12 */
	int32 Value12 = 0;

	/** Value13 */
	int32 Value13 = 0;

	/** Value14 */
	int32 Value14 = 0;

	/** Value15 */
	int32 Value15 = 0;

	/** Value16 */
	int32 Value16 = 0;

	/** Value17 */
	int32 Value17 = 0;

	/** Value18 */
	int32 Value18 = 0;

	/** Value19 */
	int32 Value19 = 0;

	/** Value20 */
	int32 Value20 = 0;

	/** Value21 */
	int32 Value21 = 0;

	/** Value22 */
	int32 Value22 = 0;

	/** Value23 */
	int32 Value23 = 0;

	/** Value24 */
	int32 Value24 = 0;

	/** Value25 */
	int32 Value25 = 0;

	/** Value26 */
	int32 Value26 = 0;

	/** Value27 */
	int32 Value27 = 0;

	/** Value28 */
	int32 Value28 = 0;

	/** Value29 */
	int32 Value29 = 0;

	/** Value30 */
	int32 Value30 = 0;

	/** Value31 */
	int32 Value31 = 0;

	/** Value32 */
	int32 Value32 = 0;
};

namespace LXJItemDragonBlessingOptionInfos
{
	/**
	 * All 4 client rows in ascending Kind order.
	 * Built once from the DT_ItemDragonBlessingOptionInfo table.
	 */
	const TArray<FLXJItemDragonBlessingOptionInfoDef>& All();

	/** Looks a row up by its Kind; nullptr when missing or out of range. */
	const FLXJItemDragonBlessingOptionInfoDef* FindByKind(const FString& Kind);
}
