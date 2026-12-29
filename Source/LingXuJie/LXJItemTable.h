// Rows of the authoritative item catalog (LXJ-608, LXJ-664).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_Item, imported from Assets/Data/Item.csv by Tools/authoritative_tables.py through
// UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// ItemList table (client/Resource/ItemList.bin, CMHFile version base 20230131, GBK, 18075 rows x 61
// columns). The first 8 value columns are the LXJ-608 exposure (measured); LXJ-664 appends the
// stat columns aligned by the read order of the reference client's CItemManager::LoadItemList
// (evidence grade reader_order, Assets/Data/item_schema.json): Life/Shield/NaeRyuk (13/14/15),
// MeleeAttackMin/Max (33/34), RangeAttackMin/Max (35/36), CriticalPercent (37) and PhyDef (46).
// Columns 38..40 and 47..60 remain uninterpreted and are not imported.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJItemTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJItemRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client ItemList column 0: the item id, also the decimal row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 ItemId = 0;

	/** Client ItemList column 1: the display name (GBK in the source, UTF-8 in the CSV). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	FString DisplayName;

	/** Client ItemList column 30: part type (1 weapon, 2 cloth, 3 shoes, 10 consumable, ...). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 Part3DType = 0;

	/** Client ItemList column 32: 0..854 index into Client/ModList_M.bin / ModList_W.bin. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 ModelIndex = 0;

	/** Client ItemList column 3: legacy model index, kept for audit only. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 LegacyModelIndex = 0;

	/** Client ItemList column 4: item type code, kept for audit only (meaning not proven). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 TypeCode = 0;

	/** Client ItemList column 5: buy price. int64 because the column reaches 2,000,000,000. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int64 BuyPrice = 0;

	/** Client ItemList column 6: sell price. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int64 SellPrice = 0;

	/** Client ItemList column 13: Life, aligned to LoadItemList `pInfo->Life = GetDword()`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 Life = 0;

	/** Client ItemList column 14: Shield, aligned to `pInfo->Shield = GetDword()`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 Shield = 0;

	/** Client ItemList column 15: NaeRyuk, aligned to `pInfo->NaeRyuk = GetWord()`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 NaeRyuk = 0;

	/** Client ItemList column 33: MeleeAttackMin, aligned to `pInfo->MeleeAttackMin = GetWord()`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 MeleeAttackMin = 0;

	/** Client ItemList column 34: MeleeAttackMax, aligned to `pInfo->MeleeAttackMax = GetWord()`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 MeleeAttackMax = 0;

	/** Client ItemList column 35: RangeAttackMin, aligned to `pInfo->RangeAttackMin = GetWord()`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 RangeAttackMin = 0;

	/** Client ItemList column 36: RangeAttackMax, aligned to `pInfo->RangeAttackMax = GetWord()`. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 RangeAttackMax = 0;

	/** Client ItemList column 37: CriticalPercent, aligned to `pInfo->CriticalPercent = GetWord()`; unit not proven. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 CriticalPercent = 0;

	/**
	 * Client ItemList column 46: PhyDef, aligned to `pInfo->PhyDef = GetWord()`. The reference
	 * reader reads it at position 43; the CN2025 table has 3 extra integer columns (38..40) before
	 * the five AttrAttack floats (41..45), so the same field lands on column 46.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Items")
	int32 PhyDef = 0;
};
