// Rows of the authoritative client NewbieGuide (LXJ-656).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_NewbieGuide, imported from Assets/Data/NewbieGuide.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 72 entries of
// the fixed CN2025 client's Resource/QuestScript/NewbieGuide.bin (CMHFile version base 20040308, simple, decoded 1662 B, strict CP949, 84 lines: $NEWBIEGUIDE / { / tab-indented #id &CMD args lines / }).
//
// Column meaning is NOT interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJNewbieGuideTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJNewbieGuideRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative EntryId literal after '#' (0..91, not sequential) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	int32 EntryId = 0;

	/** Derived SourceLine = 1-based decoded line number of the data line */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	int32 SourceLine = 0;

	/** Authoritative Command = first token of the command field (&NAME) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	FString Command = TEXT("");

	/** Derived ArgCount = number of argument tokens after Command (1..2) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	int32 ArgCount = 0;

	/** Derived Value1 = first argument token, 0 when absent */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	int32 Value1 = 0;

	/** Derived Value2 = second argument token, 0 when absent */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	int32 Value2 = 0;

	/** Derived Section = last '// <text>' section header above the row */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	FString Section = TEXT("");

	/** Authoritative Comment = text after '//' on the data line (trimmed) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NewbieGuide")
	FString Comment = TEXT("");
};
