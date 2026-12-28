// Rows of the authoritative item reinforce list table (LXJ-622).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_ItemReinforceList, imported from Assets/Data/ItemReinforceList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/itemReinforceList.bin lines (CMHFile version base 20150413, AES-256-ECB zero key,
// 926 B -> 905 B, strict UTF-8, 40 lines x 4 tab fields, no header, CRLF, no trailing newline):
//   ItemId, Code, Value1, Value2.
// The row name is the decimal ItemId.  Value1/Value2 are kept as the client's decimal literals
// (the single trailing source space is stripped in CSV); their meaning is NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJItemReinforceListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJItemReinforceListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: unique row item id (40 distinct, 50000..50069 in two runs; 40/40 in DT_Item). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemReinforceList")
	int32 ItemId = 0;

	/** Client line field 1: literal code 1..20, each value on exactly 2 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemReinforceList")
	int32 Code = 0;

	/** Client line field 2: literal decimal text, 15 distinct values (the client's trailing space stripped). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemReinforceList")
	FString Value1;

	/** Client line field 3: literal decimal text, 15 distinct values (the client's trailing space stripped). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemReinforceList")
	FString Value2;
};
