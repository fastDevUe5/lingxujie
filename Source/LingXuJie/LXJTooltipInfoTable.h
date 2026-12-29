// Rows of the authoritative client Tooltipinfo (LXJ-656).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_TooltipInfo, imported from Assets/Data/TooltipInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 4155 entries of
// the fixed CN2025 client's Resource/Client/Tooltipinfo.bin (CMHFile version base 20230131, aes-256-ecb-zero-key, decoded 492634 B, strict GBK, 26120 lines; #Msg <id> / { / body / } blocks, 4155 entries).
//
// Column meaning is NOT interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTooltipInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTooltipInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative EntryIndex = 1-based block order (1..4155) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TooltipInfo")
	int32 EntryIndex = 0;

	/** Authoritative MsgId literal from '#Msg <id>' */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TooltipInfo")
	int32 MsgId = 0;

	/** Authoritative Body = block lines joined with newline (raw text kept) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TooltipInfo")
	FString Body = TEXT("");

	/** Derived LineCount = number of Body lines */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TooltipInfo")
	int32 LineCount = 0;

	/** Derived Closed = 1 when the block has its closing '}', else 0 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TooltipInfo")
	int32 Closed = 0;
};
