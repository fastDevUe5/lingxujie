// Rows of the authoritative client UserCommandList (LXJ-652).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_UserCommandList, imported from Assets/Data/UserCommandList.csv
// by Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 3 data lines of
// the fixed CN2025 client's Resource/Client/UserCommandList.bin (CMHFile version base
// 20150413, aes-256-ecb-zero-key, decoded 34 B, strict GBK): ActionNumber (1..3, also the row
// name) and UserAction (three simplified-Chinese labels, literal text). The decompiled client
// loader GameResourceManager.cpp:975-1002 reads (GetInt, GetString) per row but stores only
// the string. The runtime meaning of the columns is NOT interpreted and no prototype
// behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJUserCommandListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJUserCommandListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source column 0: action number 1..3 (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UserCommandList")
	int32 ActionNumber = 0;

	/** Source column 1: simplified-Chinese action label literal (GBK). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UserCommandList")
	FString UserAction;
};
