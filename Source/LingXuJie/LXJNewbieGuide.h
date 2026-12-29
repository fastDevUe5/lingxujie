// Authoritative client NewbieGuide reader (LXJ-656).
//
// Reads /Game/Data/DT_NewbieGuide (official UDataTable asset imported from the fixed
// CN2025 client's Resource/QuestScript/NewbieGuide.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 72 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJNewbieGuideDef
{
	/** Authoritative EntryId literal after '#' (0..91, not sequential) */
	int32 EntryId = 0;

	/** Derived SourceLine = 1-based decoded line number of the data line */
	int32 SourceLine = 0;

	/** Authoritative Command = first token of the command field (&NAME) */
	FString Command = TEXT("");

	/** Derived ArgCount = number of argument tokens after Command (1..2) */
	int32 ArgCount = 0;

	/** Derived Value1 = first argument token, 0 when absent */
	int32 Value1 = 0;

	/** Derived Value2 = second argument token, 0 when absent */
	int32 Value2 = 0;

	/** Derived Section = last '// <text>' section header above the row */
	FString Section = TEXT("");

	/** Authoritative Comment = text after '//' on the data line (trimmed) */
	FString Comment = TEXT("");


};

namespace LXJNewbieGuides
{
	/**
	 * All 72 client rows in ascending EntryId order.
	 * Built once from the DT_NewbieGuide table.
	 */
	const TArray<FLXJNewbieGuideDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing or out of range. */
	const FLXJNewbieGuideDef* FindByEntryId(int32 EntryId);
}
