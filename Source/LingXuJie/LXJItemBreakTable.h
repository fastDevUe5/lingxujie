// Rows of the authoritative item break table (LXJ-621).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_ItemBreak, imported from Assets/Data/ItemBreak.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/itembreak.bin lines (CMHFile version base 20230131, AES-256-ECB zero key, 3950 B ->
// 3924 B, strict UTF-8, 204 lines x 5 tab fields, no header):
//   ItemId, Kind, Amount, TargetItemId, TargetAmount.
// The row name is the decimal ItemId.  The column meanings are deliberately NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJItemBreakTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJItemBreakRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: unique row item id (204 distinct, 40003..61865, not sorted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemBreak")
	int32 ItemId = 0;

	/** Client line field 1: literal kind value (1 on all 204 rows; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemBreak")
	int32 Kind = 0;

	/** Client line field 2: literal amount (18 values 2..500; equals TargetAmount on all rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemBreak")
	int32 Amount = 0;

	/** Client line field 3: target item id (38 distinct, 40001..51510, all resolve in DT_Item). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemBreak")
	int32 TargetItemId = 0;

	/** Client line field 4: target amount (equals Amount on all 204 rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemBreak")
	int32 TargetAmount = 0;
};
