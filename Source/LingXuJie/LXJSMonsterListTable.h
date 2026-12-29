// Rows of the authoritative client SMonsterList (LXJ-650).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_SMonsterList, imported from Assets/Data/SMonsterList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 2 data lines of
// the fixed CN2025 client's Resource/SMonsterList.bin (CMHFile version base 20040308, simple,
// 47 B -> 33 B, strict UTF-8): declared count '2', then per line an integer the client loader
// reads and discards (LeadingValue) and a file name (FileName). Row name = decimal 0-based
// EntryIndex (the loop index passed to LoadSMonsterInfo). The two referenced files
// Resource/sBoss001.bin and Resource/sBoss002.bin are absent from the fixed client corpus.
// The runtime meaning of the columns is NOT interpreted and no prototype behaviour reads this
// table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSMonsterListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSMonsterListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 0-based loop index in source order (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SMonsterList")
	int32 EntryIndex = 0;

	/** Source column 0 literal (read and discarded by the loader). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SMonsterList")
	int32 LeadingValue = 0;

	/** Source column 1 literal file name (e.g. sBoss001.bin). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SMonsterList")
	FString FileName;
};
