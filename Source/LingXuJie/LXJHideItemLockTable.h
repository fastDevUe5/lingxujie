// Rows of the authoritative client hideitemlock (LXJ-653).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_HideItemLock, imported from Assets/Data/HideItemLock.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 22 data lines of
// the fixed CN2025 client's Resource/hideitemlock.bin (CMHFile version base 20040308, simple, decoded 152 B, strict UTF-8). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJHideItemLockTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJHideItemLockRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source line literal decimal item id (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "hideitemlock")
	int32 ItemId = 0;
};
