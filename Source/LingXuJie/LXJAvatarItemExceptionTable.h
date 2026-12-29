// Rows of the authoritative client AvatarItemException list (LXJ-650).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_AvatarItemException, imported from
// Assets/Data/AvatarItemException.csv by Tools/authoritative_tables.py through
// UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the effective rows of
// the fixed CN2025 client's Resource/Client/AvatarItemException.bin (CMHFile version base
// 20040308, simple, 192 B -> 178 B, strict UTF-8): 20 source lines of (ItemIndex, Kind), the
// client loader keeps the first row per dwItemIndex, so source line 20 (53226, 1) is dropped
// and the table has 19 rows (53226 -> 0 from source line 9). Row name = decimal ItemIndex.
// The runtime meaning of the columns is NOT interpreted and no prototype behaviour reads
// this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJAvatarItemExceptionTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJAvatarItemExceptionRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source column 0 (table key, also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarItemException")
	int32 ItemIndex = 0;

	/** Source column 1 (0 or 1). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarItemException")
	int32 Kind = 0;
};
