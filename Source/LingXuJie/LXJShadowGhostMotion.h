// Authoritative client ShadowGhostMotion reader (LXJ-655).
//
// Reads /Game/Data/DT_ShadowGhostMotion (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/shadowGhost.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 6 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJShadowGhostMotionDef
{
	/** Group */
	FString Group;

	/** MotionId */
	int32 MotionId = 0;

	/** GroupIndex */
	int32 GroupIndex = 0;

	/** GroupCount */
	int32 GroupCount = 0;

	/** MotionCount */
	int32 MotionCount = 0;

	/** MotionIds */
	FString MotionIds;
};

namespace LXJShadowGhostMotions
{
	/**
	 * All 6 client rows in ascending Group order.
	 * Built once from the DT_ShadowGhostMotion table.
	 */
	const TArray<FLXJShadowGhostMotionDef>& All();

	/** Looks a row up by its Group; nullptr when missing or out of range. */
	const FLXJShadowGhostMotionDef* FindByGroup(const FString& Group);
}
