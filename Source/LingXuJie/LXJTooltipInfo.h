// Authoritative client Tooltipinfo reader (LXJ-656).
//
// Reads /Game/Data/DT_TooltipInfo (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/Tooltipinfo.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 4155 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTooltipInfoDef
{
	/** Authoritative EntryIndex = 1-based block order (1..4155) */
	int32 EntryIndex = 0;

	/** Authoritative MsgId literal from '#Msg <id>' */
	int32 MsgId = 0;

	/** Authoritative Body = block lines joined with newline (raw text kept) */
	FString Body = TEXT("");

	/** Derived LineCount = number of Body lines */
	int32 LineCount = 0;

	/** Derived Closed = 1 when the block has its closing '}', else 0 */
	int32 Closed = 0;


};

namespace LXJTooltipInfos
{
	/**
	 * All 4155 client rows in ascending EntryIndex order.
	 * Built once from the DT_TooltipInfo table.
	 */
	const TArray<FLXJTooltipInfoDef>& All();

	/** First row in ascending EntryIndex order whose MsgId equals the key; nullptr when missing. */
	const FLXJTooltipInfoDef* FindByMsgId(int32 MsgId);

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJTooltipInfoDef* FindByEntryIndex(int32 EntryIndex);
}
