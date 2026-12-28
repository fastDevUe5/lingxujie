// Rows of the authoritative pet buff list table (LXJ-623).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_PetBuffList, imported from Assets/Data/PetBuffList.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/PetBuffList.bin rows (CMHFile version base 20230131, AES-256-ECB zero key,
// 11470 B -> 11455 B, strict UTF-8, 565 lines = count header 564 + 5 empty fields then 564 data
// lines x 6 tab fields, CRLF, no trailing newline):
//   EntryId, EntryIdCopy, GroupId, Value1, Value2, Flag.
// The row name is the decimal EntryId.  The runtime meaning of the six fields is NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPetBuffListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPetBuffListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: unique row id, 1..564 consecutive ascending. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetBuffList")
	int32 EntryId = 0;

	/** Client line field 1: equals EntryId on all 564 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetBuffList")
	int32 EntryIdCopy = 0;

	/** Client line field 2: literal group code, 31 distinct values 1..29,32,33 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetBuffList")
	int32 GroupId = 0;

	/** Client line field 3: literal integer 3..100, 25 distinct values, 100 on 493 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetBuffList")
	int32 Value1 = 0;

	/** Client line field 4: literal integer 2..140, 100 distinct values (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetBuffList")
	int32 Value2 = 0;

	/** Client line field 5: literal flag, 0 on all 564 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetBuffList")
	int32 Flag = 0;
};
