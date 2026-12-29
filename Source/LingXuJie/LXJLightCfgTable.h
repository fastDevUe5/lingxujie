// Rows of the authoritative client light.cfg (LXJ-662).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_LightCfg, imported from Assets/Data/LightCfg.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 16 data rows of the
// fixed CN2025 client's Resource/Client/light.cfg (plain UTF-8 text outside the CMHFile container:
// a 'total<TAB>16<TAB><TAB>' header line followed by 16 rows of four integer tokens, CRLF).
//
// Row name = decimal EntryIndex 0..15. No decompiled reader was found; what Value1..Value4 drive
// is NOT interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJLightCfgTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJLightCfgRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Derived EntryIndex = 0-based data row order after the 'total' header line (0..15) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "LightCfg")
	int32 EntryIndex = 0;

	/** Literal first integer token of the row; meaning NOT interpreted */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "LightCfg")
	int32 Value1 = 0;

	/** Literal second integer token of the row; meaning NOT interpreted */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "LightCfg")
	int32 Value2 = 0;

	/** Literal third integer token of the row; meaning NOT interpreted */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "LightCfg")
	int32 Value3 = 0;

	/** Literal fourth integer token of the row; meaning NOT interpreted */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "LightCfg")
	int32 Value4 = 0;
};
