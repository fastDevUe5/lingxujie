// Rows of the authoritative titan upgrade chains (LXJ-618).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_TitanUpgradeInfo, imported from Assets/Data/TitanUpgradeInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/TitanUpgradeInfo.bin lines (CMHFile version base 20040308, simple, 2319 B -> 2305 B,
// strict UTF-8, 55 lines x 12 tab fields, no header):
//   UpgradeId, NextItemId, UpgradeCost, MaterialCount,
//   Material1Id, Material1Qty, Material2Id, Material2Qty,
//   Material3Id, Material3Qty, Material4Id, Material4Qty.
// NextItemId == 0 marks the 20 terminal rows (their last 8 fields are empty in the source and are
// normalized to 0 here).  The row name is the decimal UpgradeId.  The column meanings are
// deliberately NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTitanUpgradeTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTitanUpgradeRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: source item id of this upgrade step (55 distinct, 55916..64413). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 UpgradeId = 0;

	/** Client line field 1: next UpgradeId in the chain, or 0 on the 20 terminal rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 NextItemId = 0;

	/** Client line field 2: literal cost integer (0 on terminal rows; 50000..350000 otherwise). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 UpgradeCost = 0;

	/** Client line field 3: material slot count (4 on non-terminal rows, 0 on terminal rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 MaterialCount = 0;

	/** Client line field 4: first material item id (0 on terminal rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material1Id = 0;

	/** Client line field 5: first material quantity. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material1Qty = 0;

	/** Client line field 6: second material item id (0 on terminal rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material2Id = 0;

	/** Client line field 7: second material quantity. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material2Qty = 0;

	/** Client line field 8: third material item id (0 on terminal rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material3Id = 0;

	/** Client line field 9: third material quantity. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material3Qty = 0;

	/** Client line field 10: fourth material item id (0 on terminal rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material4Id = 0;

	/** Client line field 11: fourth material quantity. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanUpgrade")
	int32 Material4Qty = 0;
};
