// Rows of the authoritative PetMergeList table (LXJ-636).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_PetMergeList, imported from Assets/Data/PetMergeList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/PetMergeList.bin lines (CMHFile version base 20230131, AES-256-ECB zero key, 4558 B ->
// 4530 B, strict CP949): 114 lines x 5 tab-separated tokens, CRLF x 113 with no trailing newline
// and no header: EntryId, SourceName, TargetItemId, TargetName, Value. The row name is the decimal
// EntryId (3..137 ascending, 114 distinct values; the gaps are the source's own). The meaning of
// the columns and any consumer are NOT proven and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPetMergeListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPetMergeListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Column 0 (also the decimal row name): unique EntryId 3..137 ascending, 114 values. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetMergeList")
	int32 EntryId = 0;

	/** Column 1: literal CP949 source name such as "<base>^s(<grade>성)"; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetMergeList")
	FString SourceName;

	/** Column 2: literal TargetItemId 60713..62084 (114 distinct; all present in ItemList.bin). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetMergeList")
	int32 TargetItemId = 0;

	/** Column 3: literal CP949 target name; its grade is the source grade + 1 on all 114 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetMergeList")
	FString TargetName;

	/** Column 4: literal Value, one of 5000/6000/7000/8000/9000 (determined by the source grade). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetMergeList")
	int32 Value = 0;
};
