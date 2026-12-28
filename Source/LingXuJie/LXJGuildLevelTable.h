// Rows of the authoritative guild level table (LXJ-629).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_GuildLevel, imported from Assets/Data/GuildLevel.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/GuildLevel.bin lines (CMHFile version base 20040308, simple decode, 45 B -> 31 B, strict
// UTF-8, 4 lines of one bare decimal integer each, CRLF x 3 with no trailing newline):
// EntryId (= 1-based line number; the source has no id column), Value (the literal line integer).
// The row name is the decimal EntryId. The runtime meaning of the four integers is NOT interpreted
// (no consumer was found in client or lunaref).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJGuildLevelTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJGuildLevelRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 1-based line number of the source row (the file has no id column; 1..4). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildLevel")
	int32 EntryId = 0;

	/** Literal integer on that line: 100000 / 300000 / 500000 / 1000000. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildLevel")
	int32 Value = 0;
};
