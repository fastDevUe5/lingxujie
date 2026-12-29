// Authoritative client char-make face/hair model list readers (LXJ-648).
//
// Reads /Game/Data/DT_FaceListM, DT_FaceListW, DT_HairListM and DT_HairListW (official
// UDataTable assets imported from the fixed CN2025 client's Resource/Client/FaceList_M.bin,
// FaceList_W.bin, HairList_M.bin and HairList_W.bin by Tools/authoritative_tables.py). A
// missing table is reported once and returns an empty catalog / null. Each list has 8 entries
// (EntryIndex 0..7); ModFile is the entry token verbatim including case. The column meaning
// is not interpreted and no prototype behaviour reads these catalogs.

#pragma once

#include "CoreMinimal.h"

/** Which client model list: FaceList_M.bin, FaceList_W.bin, HairList_M.bin or HairList_W.bin. */
enum class ELXJCharMakeListKind : uint8
{
	FaceMale,
	FaceFemale,
	HairMale,
	HairFemale
};

struct FLXJCharMakeListDef
{
	/** 0-based entry index in source order (same as the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Entry .MOD file name token, verbatim including case. Meaning NOT interpreted. */
	FString ModFile;
};

namespace LXJCharMakeLists
{
	/**
	 * All entries of one client model list in ascending EntryIndex order (source order).
	 * Built once per list from the corresponding DT_FaceListM / DT_FaceListW / DT_HairListM /
	 * DT_HairListW table.
	 */
	const TArray<FLXJCharMakeListDef>& All(ELXJCharMakeListKind Kind);

	/** Looks an entry up by its entry index in one list; nullptr when missing or out of range. */
	const FLXJCharMakeListDef* FindByIndex(ELXJCharMakeListKind Kind, int32 EntryIndex);
}
