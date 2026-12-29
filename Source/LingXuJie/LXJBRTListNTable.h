// Rows of the authoritative client BRTList_N (LXJ-653).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_BRTList_N, imported from Assets/Data/BRTList_N.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 5 data lines of
// the fixed CN2025 client's Resource/Client/BRTList_N.bin (CMHFile version base 20150413, aes-256-ecb-zero-key, decoded 28 B, strict GBK). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJBRTListNTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJBRTListNRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source column 0 (derived): 0-based source line index 0..4 (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BRTList_N")
	int32 EntryIndex = 0;

	/** Source line literal text: one of 5 simplified-Chinese labels (GBK). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "BRTList_N")
	FString Label;
};
