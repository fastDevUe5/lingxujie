// Rows of the authoritative guild point plus time list table (LXJ-624).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_GuildPointPlusTimeList, imported from Assets/Data/GuildPointPlusTimeList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/GuildPointPlustimeList.bin rows (CMHFile version base 20150413, AES-256-ECB zero key,
// 174 B -> 151 B, strict GBK, 6 lines x 6 tab fields, CRLF, no trailing newline: line 1 is the
// count header 4 + 5 empty fields, line 2 is six empty fields, lines 3..6 are 4 data rows):
//   EntryId, Kind, DisplayName, Value1, Value2, Value3.
// The row name is the decimal EntryId.  The runtime meaning of the six fields is NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJGuildPointPlusTimeListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJGuildPointPlusTimeListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: unique row id, 1..4 consecutive ascending. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildPointPlusTimeList")
	int32 EntryId = 0;

	/** Client line field 1: literal kind 0..3 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildPointPlusTimeList")
	int32 Kind = 0;

	/** Client line field 2: literal GBK display name kept verbatim (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildPointPlusTimeList")
	FString DisplayName;

	/** Client line field 3: literal integer, 60 on all 4 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildPointPlusTimeList")
	int32 Value1 = 0;

	/** Client line field 4: literal integer, 7000/8500/9500 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildPointPlusTimeList")
	int32 Value2 = 0;

	/** Client line field 5: literal integer, 20/20/20/10, equals the digits in DisplayName 4/4 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GuildPointPlusTimeList")
	int32 Value3 = 0;
};
