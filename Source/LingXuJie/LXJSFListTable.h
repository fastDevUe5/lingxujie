// Rows of the authoritative client SFList (LXJ-655).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_SFList, imported from Assets/Data/SFList.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 1338 entries of
// the fixed CN2025 client's Resource/Client/SFList.bin (CMHFile version base 20040308, simple, decoded 14731 B, strict UTF-8, 1338 lines x 3 tab columns). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSFListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSFListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column EntryIndex (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SFList")
	int32 EntryIndex = 0;

	/** Authoritative column Value1 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SFList")
	int32 Value1 = 0;

	/** Authoritative column Value2 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SFList")
	int32 Value2 = 0;

	/** Authoritative column Value3 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SFList")
	int32 Value3 = 0;
};
