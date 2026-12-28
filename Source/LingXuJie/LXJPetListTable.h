// Rows of the authoritative PetList table (LXJ-637).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_PetList, imported from Assets/Data/PetList.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/PetList.bin lines (CMHFile version base 20230131, AES-256-ECB zero key, 31550 B ->
// 31530 B, strict GBK): 138 lines x 51 tab-separated tokens, CRLF x 137 with no trailing newline
// and no header. Only the 9 evidence-backed columns are exposed (EntryId, DisplayName, Grade,
// ChxName1..3 from columns 5..7, DieEffect1..3 from columns 27..29); the remaining 42 columns are
// listed as uninterpreted in Assets/Data/pet_list_schema.json. The row name is the decimal
// EntryId (1..138 contiguous). The meaning of the columns and any consumer are NOT proven and no
// prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPetListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPetListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Column 0 (also the decimal row name): unique EntryId 1..138 contiguous ascending. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	int32 EntryId = 0;

	/** Column 1: literal GBK display name (138 distinct). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	FString DisplayName;

	/** Column 2: literal Grade 0..7 (0:6, 1:18, 2..7:19 each); meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	int32 Grade = 0;

	/** Column 5: literal "*.chx" file name slot 1 (23 distinct in this column). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	FString ChxName1;

	/** Column 6: literal "*.chx" file name slot 2 (23 distinct in this column). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	FString ChxName2;

	/** Column 7: literal "*.chx" file name slot 3 (23 distinct in this column). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	FString ChxName3;

	/** Column 27: literal "*_die.beff" file name slot 1 (11 distinct in this column). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	FString DieEffect1;

	/** Column 28: literal "*_die.beff" file name slot 2 (11 distinct in this column). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	FString DieEffect2;

	/** Column 29: literal "*_die.beff" file name slot 3 (11 distinct in this column). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetList")
	FString DieEffect3;
};
