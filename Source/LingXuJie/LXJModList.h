// Authoritative client mod list readers (LXJ-647).
//
// Reads /Game/Data/DT_ModListM, DT_ModListW and DT_ModListT (official UDataTable assets imported
// from the fixed CN2025 client's Resource/Client/ModList_M.bin, ModList_W.bin and ModList_T.bin by
// Tools/authoritative_tables.py). A missing table is reported once and returns an empty catalog /
// null. M/W have 855 entries (EntryIndex 0..854), T has 42 (EntryIndex 0..41); ModFile is the
// entry token verbatim, duplicates and case preserved. The column meaning is not interpreted and
// no prototype behaviour reads these catalogs.

#pragma once

#include "CoreMinimal.h"

/** Which client mod list: ModList_M.bin (Male), ModList_W.bin (Female) or ModList_T.bin (Titan). */
enum class ELXJModListKind : uint8
{
	Male,
	Female,
	Titan
};

struct FLXJModListDef
{
	/** 0-based entry index in source order (same as the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Entry file name token, verbatim including case. Meaning NOT interpreted. */
	FString ModFile;
};

namespace LXJModLists
{
	/**
	 * All entries of one client mod list in ascending EntryIndex order (source order).
	 * Built once per list from the corresponding DT_ModListM / DT_ModListW / DT_ModListT table.
	 */
	const TArray<FLXJModListDef>& All(ELXJModListKind Kind);

	/** Looks an entry up by its entry index in one list; nullptr when missing or out of range. */
	const FLXJModListDef* FindByIndex(ELXJModListKind Kind, int32 EntryIndex);
}
