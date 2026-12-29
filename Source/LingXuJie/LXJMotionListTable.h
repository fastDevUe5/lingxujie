// Rows of the authoritative client MotionList (LXJ-654).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_MotionList, imported from Assets/Data/MotionList.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 2 data lines of
// the fixed CN2025 client's Resource/Client/motionList.bin (CMHFile version base 20040308, simple, decoded 51 B, strict UTF-8, 4 physical lines (last empty)). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJMotionListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJMotionListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column EntryIndex (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MotionList")
	int32 EntryIndex = 0;

	/** Authoritative column LeadingValue (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MotionList")
	int32 LeadingValue = 0;

	/** Authoritative column FileName (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "MotionList")
	FString FileName;
};
