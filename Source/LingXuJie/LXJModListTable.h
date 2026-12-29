// Rows of the authoritative client mod list tables (LXJ-647).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The three tables
// live in /Game/Data/DT_ModListM, /Game/Data/DT_ModListW and /Game/Data/DT_ModListT, imported from
// Assets/Data/ModListM.csv, ModListW.csv and ModListT.csv by Tools/authoritative_tables.py through
// UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the entry lines of the fixed
// CN2025 client's Resource/Client/ModList_M.bin, ModList_W.bin (CMHFile version base 20230131,
// aes-256-ecb-zero-key, 13310 B -> 13290 B / 13710 B -> 13681 B, strict CP949) and ModList_T.bin
// (version base 20040308, simple, 660 B -> 646 B): line 1 is a .chx header (man.chx / woman.chx /
// titan_a1.chx), line 2 is the declared entry count (855 / 855 / 42), and every following line is
// one entry token stored verbatim in ModFile. Row name = decimal 0-based EntryIndex (0..854 for
// M/W, 0..41 for T). The runtime meaning of EntryIndex / ModFile is NOT interpreted and no
// prototype behaviour reads these tables.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJModListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJModListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 0-based entry index in source order (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ModList")
	int32 EntryIndex = 0;

	/** Entry file name token, verbatim including case (e.g. 11000.mod, m_509.mod). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ModList")
	FString ModFile;
};
