// Rows of the authoritative item mix list table (LXJ-644).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows
// live in /Game/Data/DT_ItemMixList, imported from Assets/Data/ItemMixList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h). The values are the 65312 data rows of
// the fixed CN2025 client's Resource/ItemMixList.bin (CMHFile version base 20230131, mode
// simple, 6143069 decoded bytes): 65312 CRLF lines x 28 tab tokens with no header, comment,
// blank line or trailing newline. The row name is the decimal EntryId (1-based source line
// ordinal 1..65312). An empty material triple (id, name, qty all empty) is normalized to
// 0, '', 0; an empty integer cell is normalized to 0. Column names are candidate labels;
// the meaning of the columns and any consumer are NOT proven and no prototype behaviour
// reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJItemMixListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJItemMixListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Decimal EntryId (1-based source line ordinal 1..65312); duplicates the row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 EntryId = 0;

	/** Candidate label BaseItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 BaseItemId = 0;

	/** Candidate label Flag1 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Flag1 = 0;

	/** Candidate label BaseItemName (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString BaseItemName;

	/** Candidate label BaseCount (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 BaseCount = 0;

	/** Candidate label ResultItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 ResultItemId = 0;

	/** Candidate label ResultItemName (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString ResultItemName;

	/** Candidate label ResultCount (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 ResultCount = 0;

	/** Candidate label Value7 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Value7 = 0;

	/** Candidate label Value8 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Value8 = 0;

	/** Number of non-empty material slots 1..6 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 MaterialCount = 0;

	/** Candidate label Material1Id (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material1Id = 0;

	/** Candidate label Material1Name (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString Material1Name;

	/** Candidate label Material1Qty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material1Qty = 0;

	/** Candidate label Material2Id (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material2Id = 0;

	/** Candidate label Material2Name (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString Material2Name;

	/** Candidate label Material2Qty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material2Qty = 0;

	/** Candidate label Material3Id (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material3Id = 0;

	/** Candidate label Material3Name (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString Material3Name;

	/** Candidate label Material3Qty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material3Qty = 0;

	/** Candidate label Material4Id (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material4Id = 0;

	/** Candidate label Material4Name (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString Material4Name;

	/** Candidate label Material4Qty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material4Qty = 0;

	/** Candidate label Material5Id (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material5Id = 0;

	/** Candidate label Material5Name (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString Material5Name;

	/** Candidate label Material5Qty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material5Qty = 0;

	/** Candidate label Material6Id (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material6Id = 0;

	/** Candidate label Material6Name (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	FString Material6Name;

	/** Candidate label Material6Qty (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemMixList")
	int32 Material6Qty = 0;
};
