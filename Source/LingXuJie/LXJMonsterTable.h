// Rows of the authoritative monster catalog (LXJ-609).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_Monster, imported from Assets/Data/Monster.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// MonsterList table (client/Resource/MonsterList.bin, CMHFile version base 20230131, GBK, 659 rows
// x 79 columns). Only the columns with evidence are exposed here (Assets/Data/monster_schema.json):
// the candidate level column 3 and the candidate stat columns 11/12/15/16/18-23 are deliberately
// NOT interpreted or exposed.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJMonsterTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJMonsterRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client MonsterList column 0: the monster id, also the decimal row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 MonsterId = 0;

	/** Client MonsterList column 1: the display name (GBK in the source, UTF-8 in the CSV). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString DisplayName;

	/** Client MonsterList column 6: .chx model file name (read as ChxName by _Client_LUNA_MHMap.cpp:163). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString ChxName;

	/** Client MonsterList column 44: first skill id, 0 when the monster has no skill. A SkillList.bin id. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Skill1 = 0;

	/** Client MonsterList column 45: second skill id, 0 together with Skill1 on 87 of 659 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Skill2 = 0;

	/** Client MonsterList column 27: hit effect file name, or "-1" when the client lists none (9 rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString HitEffect;

	/** Client MonsterList column 28: death effect file name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString Die2Effect;

	/** Client MonsterList column 29: death effect file name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString DieEffect;
};
