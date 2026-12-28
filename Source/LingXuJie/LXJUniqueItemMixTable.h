// Rows of the authoritative unique item mix table (LXJ-626).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_UniqueItemMixList, imported from Assets/Data/UniqueItemMixList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/UniqueItemMixList.bin rows (CMHFile version base 20040308, simple decode,
// 7698 B -> 7684 B, strict UTF-8, 126 lines x 14 tab fields, CRLF with no trailing newline):
//   ResultItemId, ResultCount, BaseItemId, BaseCount, Item1Id, Item1Count, Item2Id, Item2Count,
//   Item3Id, Item3Count, Item4Id, Item4Count, Item5Id, Item5Count.
// The row name is the decimal ResultItemId.  Every field is a literal integer; the runtime meaning
// of the columns is NOT interpreted (no consumer was found in client or lunaref).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJUniqueItemMixTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJUniqueItemMixRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: unique row id, 37500..65095 ascending, 126 distinct. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 ResultItemId = 0;

	/** Client line field 1: literal integer, 1 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 ResultCount = 0;

	/** Client line field 2: 18 values, 7 rows each (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 BaseItemId = 0;

	/** Client line field 3: literal integer, 1 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 BaseCount = 0;

	/** Client line field 4: equals ResultItemId + 1 on all 126 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item1Id = 0;

	/** Client line field 5: literal integer 10/15/20/25 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item1Count = 0;

	/** Client line field 6: literal integer 37500..65168 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item2Id = 0;

	/** Client line field 7: literal integer 24/30/32/38 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item2Count = 0;

	/** Client line field 8: literal integer 37500..65168 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item3Id = 0;

	/** Client line field 9: literal integer 24/26/30 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item3Count = 0;

	/** Client line field 10: literal integer 37500..65168 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item4Id = 0;

	/** Client line field 11: literal integer 21/23/25 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item4Count = 0;

	/** Client line field 12: literal integer 37500..65168 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item5Id = 0;

	/** Client line field 13: literal integer 1/2/3/4 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemMix")
	int32 Item5Count = 0;
};
