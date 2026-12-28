// Rows of the authoritative skill catalog (LXJ-611).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_Skill, imported from Assets/Data/Skill.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// SkillList table (client/Resource/SkillList.bin, CMHFile version base 20230131, GBK, 1907 rows
// x 151 columns). Only the columns with evidence are exposed here (Assets/Data/skill_schema.json):
// SkillId, DisplayName and the three .beff file-name columns 24/25/28. The candidate level column
// 3 and the candidate numeric/growth blocks are deliberately NOT interpreted or exposed.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSkillTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSkillRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client SkillList column 0: the skill id, also the decimal row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skills")
	int32 SkillId = 0;

	/** Client SkillList column 1: the display name (GBK in the source, UTF-8 in the CSV). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skills")
	FString DisplayName;

	/** Client SkillList column 24: .beff effect script name, or "0" when the client lists none (1602 rows). Field role NOT proven. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skills")
	FString EffectScript1;

	/** Client SkillList column 25: .beff effect script name, or "0" when the client lists none (252 rows). Field role NOT proven. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skills")
	FString EffectScript2;

	/** Client SkillList column 28: .beff effect script name, or "0" when the client lists none (1627 rows). Field role NOT proven. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skills")
	FString EffectScript3;
};
