// Authoritative PetList reader (LXJ-637).
//
// Reads /Game/Data/DT_PetList (official UDataTable asset imported from the fixed CN2025
// client's Resource/PetList.bin by Tools/authoritative_tables.py). A missing table is reported
// once and returns an empty catalog / null. The 138 rows carry the 9 exposed columns
// (EntryId/DisplayName/Grade/ChxName1..3/DieEffect1..3); the meaning of the columns and any
// consumer are not proven and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJPetListDef
{
	/** Column 0 (also the row name): unique EntryId 1..138 contiguous ascending. */
	int32 EntryId = 0;
	/** Column 1: literal GBK display name. */
	FString DisplayName;
	/** Column 2: literal Grade 0..7; meaning NOT interpreted. */
	int32 Grade = 0;
	/** Columns 5..7: literal "*.chx" file names (55 distinct across the three slots). */
	FString ChxName1;
	FString ChxName2;
	FString ChxName3;
	/** Columns 27..29: literal "*_die.beff" file names (29 distinct across the three slots). */
	FString DieEffect1;
	FString DieEffect2;
	FString DieEffect3;
};

namespace LXJPetLists
{
	/**
	 * All 138 client rows in ascending EntryId order (1..138), built once from DT_PetList.
	 */
	const TArray<FLXJPetListDef>& All();

	/** Looks a row up by its exact EntryId; nullptr when missing. */
	const FLXJPetListDef* FindByEntryId(int32 EntryId);
}
