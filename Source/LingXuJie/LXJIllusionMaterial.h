// Authoritative client IllusionMaterial reader (LXJ-653).
//
// Reads /Game/Data/DT_IllusionMaterial (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/IllusionMaterial.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 2 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJIllusionMaterialDef
{
	/** Source column 0: literal decimal 1..2 (also the row name). Meaning NOT interpreted. */
	int32 EntryId = 0;

	/** Source column 1: literal texture file name (arrow_red.tga / arrow_blue.tga). Meaning NOT interpreted. */
	FString TextureFile;

	/** Source column 2: empty on both rows (2/2). Meaning NOT interpreted. */
	FString Empty2;

	/** Source column 3: literal '255 255 255 255' on both rows. Meaning NOT interpreted. */
	FString ColorRGBA;

	/** Source column 4: empty on both rows (2/2). Meaning NOT interpreted. */
	FString Empty4;

	/** Source column 5: literal 'ADDITIVE' on both rows. Meaning NOT interpreted. */
	FString BlendMode;
};

namespace LXJIllusionMaterials
{
	/**
	 * All 2 client rows in ascending EntryId order (source order).
	 * Built once from the DT_IllusionMaterial table.
	 */
	const TArray<FLXJIllusionMaterialDef>& All();

	/** Looks a row up by its EntryId; nullptr when missing or out of range. */
	const FLXJIllusionMaterialDef* FindByEntryId(int32 EntryId);
}
