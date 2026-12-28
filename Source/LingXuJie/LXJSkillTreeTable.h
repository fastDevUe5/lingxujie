// Rows of the authoritative skill tree base/true skill pairs (LXJ-616).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_SkillTree, imported from Assets/Data/SkillTree.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/skillTree.bin lines (CMHFile version base 20040308, simple transform, CP949, 30 lines x
// 6 tab fields): "<korean tree name><TAB><skill id><TAB><true skill id><TAB>0<TAB>0<TAB>0".
// Every row pairs a base skill with its "true" variant: in SkillList.bin the DisplayName of the
// true skill is exactly U+771F + the DisplayName of the base skill (30/30).  The korean tree name
// is kept literally and its meaning is deliberately NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSkillTreeTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSkillTreeRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: the literal CP949 korean name of the pair (kept as stored). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillTree")
	FString TreeName;

	/** Client line field 1: the base skill id; the row name is its decimal form. Resolves in DT_Skill. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillTree")
	int32 SkillId = 0;

	/** Client line field 2: the paired "true" skill id (U+771F + base DisplayName in DT_Skill). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillTree")
	int32 TrueSkillId = 0;
};
