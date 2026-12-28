// Authoritative PetMergeList reader (LXJ-636).
//
// Reads /Game/Data/DT_PetMergeList (official UDataTable asset imported from the fixed CN2025
// client's Resource/PetMergeList.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 114 rows are the source's literal 5
// tokens per row (EntryId is the row key); the meaning of the columns and any consumer are not
// proven and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJPetMergeListDef
{
	/** Column 0 (also the row name): unique EntryId 3..137 ascending, 114 values. */
	int32 EntryId = 0;
	/** Column 1: literal CP949 source name; meaning NOT interpreted. */
	FString SourceName;
	/** Column 2: TargetItemId 60713..62084 (114 distinct). */
	int32 TargetItemId = 0;
	/** Column 3: literal CP949 target name. */
	FString TargetName;
	/** Column 4: literal Value (5000..9000, determined by the source grade). */
	int32 Value = 0;
};

namespace LXJPetMergeLists
{
	/**
	 * All 114 client rows in ascending EntryId order (3..137), built once from DT_PetMergeList.
	 */
	const TArray<FLXJPetMergeListDef>& All();

	/** Looks a row up by its exact EntryId; nullptr when missing. */
	const FLXJPetMergeListDef* FindByEntryId(int32 EntryId);
}
