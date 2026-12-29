// Authoritative item mix list reader (LXJ-644).
//
// Reads /Game/Data/DT_ItemMixList (official UDataTable asset imported from the fixed CN2025
// client's Resource/ItemMixList.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 65312 rows are the 65312 data lines
// of the source file (no header, comment or blank line; 28 tab tokens per line). Row name
// = decimal EntryId = 1-based source line ordinal 1..65312. The column semantics are
// candidate labels only, not interpreted, and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJItemMixListDef
{
	/** Decimal EntryId = 1-based source line ordinal 1..65312 (same as the row name). */
	FString RowName;

	/** Decimal EntryId (1-based source line ordinal 1..65312); duplicates the row name. */
	int32 EntryId = 0;

	/** Candidate label BaseItemId (meaning NOT interpreted). */
	int32 BaseItemId = 0;

	/** Candidate label Flag1 (meaning NOT interpreted). */
	int32 Flag1 = 0;

	/** Candidate label BaseItemName (meaning NOT interpreted). */
	FString BaseItemName;

	/** Candidate label BaseCount (meaning NOT interpreted). */
	int32 BaseCount = 0;

	/** Candidate label ResultItemId (meaning NOT interpreted). */
	int32 ResultItemId = 0;

	/** Candidate label ResultItemName (meaning NOT interpreted). */
	FString ResultItemName;

	/** Candidate label ResultCount (meaning NOT interpreted). */
	int32 ResultCount = 0;

	/** Candidate label Value7 (meaning NOT interpreted). */
	int32 Value7 = 0;

	/** Candidate label Value8 (meaning NOT interpreted). */
	int32 Value8 = 0;

	/** Number of non-empty material slots 1..6 (meaning NOT interpreted). */
	int32 MaterialCount = 0;

	/** Candidate label Material1Id (meaning NOT interpreted). */
	int32 Material1Id = 0;

	/** Candidate label Material1Name (meaning NOT interpreted). */
	FString Material1Name;

	/** Candidate label Material1Qty (meaning NOT interpreted). */
	int32 Material1Qty = 0;

	/** Candidate label Material2Id (meaning NOT interpreted). */
	int32 Material2Id = 0;

	/** Candidate label Material2Name (meaning NOT interpreted). */
	FString Material2Name;

	/** Candidate label Material2Qty (meaning NOT interpreted). */
	int32 Material2Qty = 0;

	/** Candidate label Material3Id (meaning NOT interpreted). */
	int32 Material3Id = 0;

	/** Candidate label Material3Name (meaning NOT interpreted). */
	FString Material3Name;

	/** Candidate label Material3Qty (meaning NOT interpreted). */
	int32 Material3Qty = 0;

	/** Candidate label Material4Id (meaning NOT interpreted). */
	int32 Material4Id = 0;

	/** Candidate label Material4Name (meaning NOT interpreted). */
	FString Material4Name;

	/** Candidate label Material4Qty (meaning NOT interpreted). */
	int32 Material4Qty = 0;

	/** Candidate label Material5Id (meaning NOT interpreted). */
	int32 Material5Id = 0;

	/** Candidate label Material5Name (meaning NOT interpreted). */
	FString Material5Name;

	/** Candidate label Material5Qty (meaning NOT interpreted). */
	int32 Material5Qty = 0;

	/** Candidate label Material6Id (meaning NOT interpreted). */
	int32 Material6Id = 0;

	/** Candidate label Material6Name (meaning NOT interpreted). */
	FString Material6Name;

	/** Candidate label Material6Qty (meaning NOT interpreted). */
	int32 Material6Qty = 0;
};

namespace LXJItemMixLists
{
	/**
	 * All 65312 client rows in EntryId order (1..65312). Built once from DT_ItemMixList.
	 */
	const TArray<FLXJItemMixListDef>& All();

	/** Looks a row up by its exact decimal EntryId; nullptr when missing. */
	const FLXJItemMixListDef* FindByEntryId(int32 EntryId);
}
