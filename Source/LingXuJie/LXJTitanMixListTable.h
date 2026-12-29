// Rows of the authoritative titan mix list table (LXJ-643).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows
// live in /Game/Data/DT_TitanMixList, imported from Assets/Data/TitanMixList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h). The values are the 1404 data rows of
// the fixed CN2025 client's Resource/TitanMixList.bin (CMHFile version base 20040308, mode
// simple, 235981 B -> 235967 B, strict CP949): 1404 CRLF lines x 27 tab tokens with no header,
// comment, blank line or trailing newline; columns 21..26 are empty on all rows and are not
// emitted. The row name is the decimal EntryId (1-based source line ordinal 1..1404); the file
// has 40 exact duplicate row groups (128 rows, max 6) and no unique key. An empty material
// triple (id, name, qty all empty) is normalized to 0, '', 0. Column names are candidate
// labels; the meaning of the columns and any consumer are NOT proven and no prototype
// behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTitanMixListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTitanMixListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Decimal EntryId (1-based source line ordinal 1..1404); duplicates the row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 EntryId = 0;

	/** Candidate label BaseItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 BaseItemId = 0;

	/** Candidate label BaseItemName (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	FString BaseItemName;

	/** Candidate label BaseCount (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 BaseCount = 0;

	/** Candidate label ResultItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 ResultItemId = 0;

	/** Candidate label ResultItemName (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	FString ResultItemName;

	/** Candidate label ResultCount (literal 5 on all rows; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 ResultCount = 0;

	/** Candidate label Value6 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Value6 = 0;

	/** Candidate label Value7 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Value7 = 0;

	/** Number of non-empty material slots 1..4 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 MaterialCount = 0;

	/** Candidate label Material1Id; 0 when slot 1 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material1Id = 0;

	/** Candidate label Material1Name; empty when slot 1 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	FString Material1Name;

	/** Candidate label Material1Qty; 0 when slot 1 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material1Qty = 0;

	/** Candidate label Material2Id; 0 when slot 2 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material2Id = 0;

	/** Candidate label Material2Name; empty when slot 2 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	FString Material2Name;

	/** Candidate label Material2Qty; 0 when slot 2 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material2Qty = 0;

	/** Candidate label Material3Id; 0 when slot 3 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material3Id = 0;

	/** Candidate label Material3Name; empty when slot 3 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	FString Material3Name;

	/** Candidate label Material3Qty; 0 when slot 3 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material3Qty = 0;

	/** Candidate label Material4Id; 0 when slot 4 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material4Id = 0;

	/** Candidate label Material4Name; empty when slot 4 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	FString Material4Name;

	/** Candidate label Material4Qty; 0 when slot 4 is empty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanMixList")
	int32 Material4Qty = 0;
};
