// Rows of the authoritative client item/npc chx filename lists (LXJ-649).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The two tables
// live in /Game/Data/DT_ItemChxList and DT_NpcChxList, imported from Assets/Data/ItemChxList.csv
// and Assets/Data/NpcChxList.csv by Tools/authoritative_tables.py through
// UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the entry lines of the
// fixed CN2025 client's Resource/Client/ItemChxList.bin (CMHFile version base 20040308, simple,
// 47 B -> 33 B, strict CP949) and NpcChxList.bin (893 B -> 879 B, same mode): line 1 is the
// declared entry count ('2' / '87'), lines 2.. are one .chx filename token per line stored
// verbatim including case. Row name = decimal 0-based EntryIndex (0..1 / 0..86). The runtime
// meaning of EntryIndex / FileName is NOT interpreted and no prototype behaviour reads these
// tables.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJChxListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJChxListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 0-based entry index in source order (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ChxList")
	int32 EntryIndex = 0;

	/** Entry .chx file name token, verbatim including case (e.g. item_saleA.chx). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ChxList")
	FString FileName;
};
