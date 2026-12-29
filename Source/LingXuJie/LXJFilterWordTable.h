// Rows of the authoritative client FilterWord (LXJ-656).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_FilterWord, imported from Assets/Data/FilterWord.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 9872 entries of
// the fixed CN2025 client's Resource/FilterWord.bin (CMHFile version base 20230131, aes-256-ecb-zero-key, decoded 82286 B, strict GB18030, first line '#GM' then 9872 word lines).
//
// Column meaning is NOT interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJFilterWordTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJFilterWordRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Derived EntryIndex = 0-based line order (0..9871) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FilterWord")
	int32 EntryIndex = 0;

	/** Authoritative Word = word line verbatim (not stripped) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "FilterWord")
	FString Word = TEXT("");
};
