// Rows of the authoritative client titan break list (LXJ-649).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table lives
// in /Game/Data/DT_TitanBreakList, imported from Assets/Data/TitanBreakList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The row is the single entry line of the
// fixed CN2025 client's Resource/TitanBreakList.bin (CMHFile version base 20040308, simple,
// 19 B -> 5 B): one integer '100' (CRLF terminated). Row name = decimal 0-based EntryIndex
// (0..0). The runtime meaning of Value is NOT interpreted and no prototype behaviour reads this
// table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTitanBreakListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTitanBreakListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 0-based entry index in source order (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanBreakList")
	int32 EntryIndex = 0;

	/** Single integer token of the entry line (literally 100 in the fixed client). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanBreakList")
	int32 Value = 0;
};
