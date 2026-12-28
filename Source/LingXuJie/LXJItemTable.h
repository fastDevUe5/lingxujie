// Rows of the authoritative item catalog (LXJ-608).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_Item, imported from Assets/Data/Item.csv by Tools/authoritative_tables.py through
// UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// ItemList table (client/Resource/ItemList.bin, CMHFile version base 20230131, GBK, 18075 rows x 61
// columns). Only the columns with measured meaning are exposed here
// (Assets/Data/item_schema.json); the suspected stat columns (13/14/15/33/34/46) are deliberately
// not interpreted.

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
};
