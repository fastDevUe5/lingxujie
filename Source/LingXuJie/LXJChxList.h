// Authoritative client item/npc chx filename list readers (LXJ-649).
//
// Reads /Game/Data/DT_ItemChxList and DT_NpcChxList (official UDataTable assets imported from the
// fixed CN2025 client's Resource/Client/ItemChxList.bin and NpcChxList.bin by
// Tools/authoritative_tables.py). A missing table is reported once and returns an empty
// catalog / null. ItemChxList has 2 entries (EntryIndex 0..1), NpcChxList 87 (0..86); FileName
// is the entry token verbatim including case. The column meaning is not interpreted and no
// prototype behaviour reads these catalogs.

#pragma once

#include "CoreMinimal.h"

/** Which client chx filename list: ItemChxList.bin or NpcChxList.bin. */
enum class ELXJChxListKind : uint8
{
	Item,
	Npc
};

struct FLXJChxListDef
{
	/** 0-based entry index in source order (same as the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Entry .chx file name token, verbatim including case. Meaning NOT interpreted. */
	FString FileName;
};

namespace LXJChxLists
{
	/**
	 * All entries of one client chx list in ascending EntryIndex order (source order).
	 * Built once per list from the corresponding DT_ItemChxList / DT_NpcChxList table.
	 */
	const TArray<FLXJChxListDef>& All(ELXJChxListKind Kind);

	/** Looks an entry up by its entry index in one list; nullptr when missing or out of range. */
	const FLXJChxListDef* FindByIndex(ELXJChxListKind Kind, int32 EntryIndex);
}
