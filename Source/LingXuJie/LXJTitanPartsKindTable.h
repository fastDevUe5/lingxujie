// Rows of the authoritative titan part kind table (LXJ-619).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_TitanPartsKind, imported from Assets/Data/TitanPartsKind.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/TitanPartsKind.bin lines (CMHFile version base 20040308, simple, 1392 B -> 1378 B,
// strict UTF-8, 92 lines x 3 tab fields, no header):
//   ItemId, Kind, UpgradeRootId.
// The row name is the decimal ItemId.  The column meanings are deliberately NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTitanPartsKindTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTitanPartsKindRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: part item id (92 distinct, 60001..64079). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanPartsKind")
	int32 ItemId = 0;

	/** Client line field 1: literal kind value 0..3 (23 rows each). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanPartsKind")
	int32 Kind = 0;

	/** Client line field 2: one of the 20 chain-root UpgradeId values of DT_TitanUpgradeInfo. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanPartsKind")
	int32 UpgradeRootId = 0;
};
