// Rows of the authoritative skill area list table (LXJ-628).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_SkillAreaList, imported from Assets/Data/SkillAreaList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/SkillAreaList.bin rows (CMHFile version base 20040308, simple decode,
// 137 B -> 123 B, strict UTF-8, 3 lines x 2 space-separated fields, CRLF with no trailing
// newline): SkillAreaId, FilePath.
// The row name is the decimal SkillAreaId.  FilePath is the literal source text (including its
// letter case); the runtime meaning of the columns is NOT interpreted (no consumer was found in
// client or lunaref).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSkillAreaListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSkillAreaListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: row id, 1..3 ascending, 3 distinct. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillAreaList")
	int32 SkillAreaId = 0;

	/** Client line field 1: literal Resource/SkillArea/<name>.bsad path (3 distinct). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillAreaList")
	FString FilePath;
};
