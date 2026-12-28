// Rows of the authoritative full moon rate table (LXJ-632).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_FullMoonRate, imported from Assets/Data/FullMoonRate.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/FullMoonRate.bin lines (CMHFile version base 20150413, aes-256-ecb-zero-key decode,
// 62 B -> 37 B, strict UTF-8, 3 lines, CRLF x 2 with no trailing newline, no header or blank
// line): '#DUN<TAB><TAB>0', '#CHINESECAKE<TAB>60', '#NOTHING<TAB>40'. Key is the directive
// without its leading '#' (also the row name); Value is the bare integer. The meaning and unit of
// both are NOT interpreted (no consumer was found in client or lunaref) and no prototype
// behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJFullMoonRateTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJFullMoonRateRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Directive key without the leading '#': DUN / CHINESECAKE / NOTHING (also the row name). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FullMoonRate")
	FString Key;

	/** Bare canonical decimal integer: 0 / 60 / 40. Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FullMoonRate")
	int32 Value = 0;
};
