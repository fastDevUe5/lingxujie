// Authoritative titan mix list reader (LXJ-643).
//
// Reads /Game/Data/DT_TitanMixList (official UDataTable asset imported from the fixed CN2025
// client's Resource/TitanMixList.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 1404 rows are the 1404 data lines of
// the source file (no header, comment or blank line; 27 tab tokens per line with columns 21..26
// empty on all rows); columns 0..20 are exposed. Row name = decimal EntryId = 1-based source
// line ordinal 1..1404 (the file has 40 exact duplicate row groups and no unique key). The
// column semantics are candidate labels only, not interpreted, and no prototype behaviour
// reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTitanMixListDef
{
	/** Decimal EntryId = 1-based source line ordinal 1..1404 (same as the row name). */
	FString RowName;
	/** Decimal EntryId (1..1404). */
	int32 EntryId = 0;
	/** Candidate label BaseItemId (meaning NOT interpreted). */
	int32 BaseItemId = 0;
	/** Candidate label BaseItemName (meaning NOT interpreted). */
	FString BaseItemName;
	/** Candidate label BaseCount (meaning NOT interpreted). */
	int32 BaseCount = 0;
	/** Candidate label ResultItemId (meaning NOT interpreted). */
	int32 ResultItemId = 0;
	/** Candidate label ResultItemName (meaning NOT interpreted). */
	FString ResultItemName;
	/** Candidate label ResultCount (literal 5 on all rows; meaning NOT interpreted). */
	int32 ResultCount = 0;
	/** Candidate label Value6 (meaning NOT interpreted). */
	int32 Value6 = 0;
	/** Candidate label Value7 (meaning NOT interpreted). */
	int32 Value7 = 0;
	/** Number of non-empty material slots 1..4 (meaning NOT interpreted). */
	int32 MaterialCount = 0;
	/** Candidate label Material1Id; 0 when slot 1 is empty (meaning NOT interpreted). */
	int32 Material1Id = 0;
	/** Candidate label Material1Name; empty when slot 1 is empty (meaning NOT interpreted). */
	FString Material1Name;
	/** Candidate label Material1Qty; 0 when slot 1 is empty (meaning NOT interpreted). */
	int32 Material1Qty = 0;
	/** Candidate label Material2Id; 0 when slot 2 is empty (meaning NOT interpreted). */
	int32 Material2Id = 0;
	/** Candidate label Material2Name; empty when slot 2 is empty (meaning NOT interpreted). */
	FString Material2Name;
	/** Candidate label Material2Qty; 0 when slot 2 is empty (meaning NOT interpreted). */
	int32 Material2Qty = 0;
	/** Candidate label Material3Id; 0 when slot 3 is empty (meaning NOT interpreted). */
	int32 Material3Id = 0;
	/** Candidate label Material3Name; empty when slot 3 is empty (meaning NOT interpreted). */
	FString Material3Name;
	/** Candidate label Material3Qty; 0 when slot 3 is empty (meaning NOT interpreted). */
	int32 Material3Qty = 0;
	/** Candidate label Material4Id; 0 when slot 4 is empty (meaning NOT interpreted). */
	int32 Material4Id = 0;
	/** Candidate label Material4Name; empty when slot 4 is empty (meaning NOT interpreted). */
	FString Material4Name;
	/** Candidate label Material4Qty; 0 when slot 4 is empty (meaning NOT interpreted). */
	int32 Material4Qty = 0;
};

namespace LXJTitanMixLists
{
	/**
	 * All 1404 client rows in EntryId order (1..1404). Built once from DT_TitanMixList.
	 */
	const TArray<FLXJTitanMixListDef>& All();

	/** Looks a row up by its exact decimal EntryId; nullptr when missing. */
	const FLXJTitanMixListDef* FindByEntryId(int32 EntryId);
}
