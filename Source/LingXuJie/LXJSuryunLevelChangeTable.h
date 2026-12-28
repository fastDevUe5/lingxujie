// Rows of the authoritative SuryunLevelChange table (LXJ-635).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_SuryunLevelChange, imported from Assets/Data/SuryunLevelChange.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/SuryunLevelChange.bin lines (CMHFile version base 20040308, simple decode, 1446 B ->
// 1432 B, strict UTF-8): 96 lines x 4 tab-separated integers, CRLF x 95 with no trailing newline
// and no header. Column 0 is a bare unsigned EntryId 5..100 (also the decimal row name);
// columns 1..3 are signed literals (positive has an explicit '+', zero is '0', negative '-'):
// Value1 -51..0, Value2 -46..10, Value3 -65..11. Their meaning and any consumer are NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSuryunLevelChangeTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSuryunLevelChangeRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Column 0 (also the decimal row name): bare unsigned 5..100 consecutive ascending. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunLevelChange")
	int32 EntryId = 0;

	/** Column 1 (signed source literal, -51..0): meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunLevelChange")
	int32 Value1 = 0;

	/** Column 2 (signed source literal, -46..10; >= Value1 on every row): meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunLevelChange")
	int32 Value2 = 0;

	/** Column 3 (signed source literal, -65..11): meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunLevelChange")
	int32 Value3 = 0;
};
