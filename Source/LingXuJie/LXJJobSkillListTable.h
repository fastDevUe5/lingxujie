// Rows of the authoritative job skill keyword groups (LXJ-613).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_JobSkillList, imported from Assets/Data/JobSkillList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/JobSkillList.bin lines (CMHFile version base 20150413, AES-256-ECB zero key, UTF-8,
// 2 lines): "#HWAKUNG" and "#GEUKMA", 42 skill ids each. Every id resolves in SkillList.bin.
// The keyword meaning is deliberately NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJJobSkillListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJJobSkillListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: the literal keyword including its leading '#', e.g. "#HWAKUNG". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkillList")
	FString Keyword;

	/** Client line field 1: number of skill ids listed on the line (42 on both rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkillList")
	int32 SkillCount = 0;

	/** Client line fields 2..n: space-separated skill ids; each resolves in DT_Skill. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkillList")
	FString SkillIds;
};
