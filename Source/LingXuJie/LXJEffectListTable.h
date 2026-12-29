// Rows of the authoritative client EffectList (LXJ-654).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_EffectList, imported from Assets/Data/EffectList.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 130 data lines of
// the fixed CN2025 client's Resource/Client/EffectList.bin (CMHFile version base 20040308, simple, decoded 2591 B, strict UTF-8, 131 physical lines (last empty)). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJEffectListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJEffectListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column EntryIndex (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "EffectList")
	int32 EntryIndex = 0;

	/** Authoritative column EffectFile (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "EffectList")
	FString EffectFile;
};
