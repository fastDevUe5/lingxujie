// Rows of the authoritative client char-make face/hair model lists (LXJ-648).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The four tables
// live in /Game/Data/DT_FaceListM, DT_FaceListW, DT_HairListM and DT_HairListW, imported from
// Assets/Data/FaceListM.csv, FaceListW.csv, HairListM.csv and HairListW.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the entry lines of the
// fixed CN2025 client's Resource/Client/FaceList_M.bin, FaceList_W.bin (CMHFile version base
// 20040308, simple, 131 B -> 117 B each, strict CP949) and HairList_M.bin, HairList_W.bin
// (same mode, 132 B -> 118 B each): line 1 is the declared entry count '8', lines 2..9 are the
// entry tokens stored verbatim in ModFile (case preserved). Row name = decimal 0-based
// EntryIndex (0..7). FaceList_M/W end with a trailing blank line (source: 10 CRLF lines);
// HairList_M/W end with a single CRLF (9 CRLF lines); the blank line is kept in the schema
// only, never a DataTable row. The runtime meaning of EntryIndex / ModFile is NOT interpreted
// and no prototype behaviour reads these tables.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJCharMakeListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJCharMakeListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 0-based entry index in source order (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeList")
	int32 EntryIndex = 0;

	/** Entry .MOD file name token, verbatim including case (e.g. M_hair01.MOD). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeList")
	FString ModFile;
};
