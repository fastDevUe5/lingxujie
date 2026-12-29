// Rows of the authoritative client PyogukListInfo (LXJ-653).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_PyogukListInfo, imported from Assets/Data/PyogukListInfo.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 5 data lines of
// the fixed CN2025 client's Resource/PyogukListInfo.bin (CMHFile version base 20150413, aes-256-ecb-zero-key, decoded 72 B, strict UTF-8). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPyogukListInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPyogukListInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source line token 0: literal canonical decimal (also the row name). Needs int64; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PyogukListInfo")
	int64 Value1 = 0;

	/** Source line token 1: literal canonical decimal. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PyogukListInfo")
	int32 Value2 = 0;
};
