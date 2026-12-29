// Rows of the authoritative flag npc info table (LXJ-645).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_FlagNpcInfo, imported from Assets/Data/FlagNpcInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/FlagNpcInfo.bin lines (CMHFile version base 20040308, simple decode, 80 B -> 66 B,
// strict UTF-8, 17 lines, CRLF x 16 with no trailing newline): two '#' blocks (GTDAY_FLG,
// SGDAY_FLG) each followed by 7 single-integer lines, separated by one empty line. Key is the
// block header without its leading '#' (also the row name); Value1..Value7 are the 7 integers in
// source order. The meaning of the keys and values is NOT interpreted (no consumer was found in
// client or lunaref) and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJFlagNpcInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJFlagNpcInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Block header without the leading '#': GTDAY_FLG / SGDAY_FLG (also the row name). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	FString Key;

	/** First single-integer line of the block. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	int32 Value1 = 0;

	/** Second single-integer line of the block. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	int32 Value2 = 0;

	/** Third single-integer line of the block. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	int32 Value3 = 0;

	/** Fourth single-integer line of the block. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	int32 Value4 = 0;

	/** Fifth single-integer line of the block. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	int32 Value5 = 0;

	/** Sixth single-integer line of the block. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	int32 Value6 = 0;

	/** Seventh single-integer line of the block. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FlagNpcInfo")
	int32 Value7 = 0;
};
