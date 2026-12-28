// Rows of the authoritative instant dungeon rank standard table (LXJ-631).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_InsDGRankStandard, imported from Assets/Data/InsDGRankStandard.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/InsDungeonScript/InsDGRankStandard.bin tab-separated integers (CMHFile version base
// 20040308, simple decode, 437 B -> 423 B, strict UTF-8, 9 lines x 9 fields, CRLF x 8 with no
// trailing newline, no header or blank line): EntryId (= 1..9, also the row name), Value1..Value8.
// In every row Value1 < Value2 < Value3 < Value4 and Value5 > Value6 > Value7 > Value8; rows 6-9
// repeat row 1's Value1..Value8. The column semantics are NOT interpreted (no consumer was found
// in client or lunaref) and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJInsDGRankStandardTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJInsDGRankStandardRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Tab field 0 (1..9 consecutive); also the row name in decimal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 EntryId = 0;

	/** Tab field 1: 720000..2400000 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value1 = 0;

	/** Tab field 2: 780000..2800000 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value2 = 0;

	/** Tab field 3: 900000..3200000 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value3 = 0;

	/** Tab field 4: 1000000..3500000 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value4 = 0;

	/** Tab field 5: 100..900 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value5 = 0;

	/** Tab field 6: 90..650 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value6 = 0;

	/** Tab field 7: 80..600 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value7 = 0;

	/** Tab field 8: 60..500 (rows 6-9 repeat row 1). Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "InsDGRankStandard")
	int32 Value8 = 0;
};
