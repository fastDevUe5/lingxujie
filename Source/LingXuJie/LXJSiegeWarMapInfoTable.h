// Rows of the authoritative siege war map info table (LXJ-633).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_SiegeWarMapInfo, imported from Assets/Data/SiegeWarMapInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/SiegeWarMapInfo.bin lines (CMHFile version base 20040308, simple decode, 116 B -> 102 B,
// strict UTF-8, 7 lines, CRLF x 6 with no trailing newline): 5 data lines
// '#VILLAGEMAP<TAB>2<TAB><mapid><TAB>5' (map ids 1/6/7/12/17), one empty line, then 'END'.
// Directive is the directive without its leading '#'; Kind=2 and Value=5 on every row; the row
// name is the decimal MapId. The meaning of every field is NOT interpreted (no consumer was found
// in client or lunaref) and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSiegeWarMapInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSiegeWarMapInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Directive token without the leading '#': VILLAGEMAP on all 5 rows. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SiegeWarMapInfo")
	FString Directive;

	/** Second tab token: 2 on all 5 rows. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SiegeWarMapInfo")
	int32 Kind = 0;

	/** Third tab token (also the decimal row name): 1 / 6 / 7 / 12 / 17. Semantics NOT proven. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SiegeWarMapInfo")
	int32 MapId = 0;

	/** Fourth tab token: 5 on all 5 rows. Meaning and unit NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SiegeWarMapInfo")
	int32 Value = 0;
};
