// Rows of the authoritative client ItemRandomboxCeiling (LXJ-654).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_ItemRandomboxCeiling, imported from Assets/Data/ItemRandomboxCeiling.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 5 data lines of
// the fixed CN2025 client's Resource/Client/ItemRandomboxCeiling.bin (CMHFile version base 20230131, aes-256-ecb-zero-key, decoded 609 B, strict UTF-8, 18 lines (5 data directives)). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJItemRandomboxCeilingTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJItemRandomboxCeilingRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column LineNumber (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRandomboxCeiling")
	int32 LineNumber = 0;

	/** Authoritative column Directive (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRandomboxCeiling")
	FString Directive;

	/** Authoritative column Arg1 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRandomboxCeiling")
	int32 Arg1 = 0;

	/** Authoritative column Arg2 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRandomboxCeiling")
	int32 Arg2 = 0;

	/** Authoritative column Arg3 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRandomboxCeiling")
	int32 Arg3 = 0;

	/** Authoritative column Arg4 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRandomboxCeiling")
	int32 Arg4 = 0;
};
