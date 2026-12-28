// Authoritative monster catalog reader (LXJ-609).
//
// Reads /Game/Data/DT_Monster (official UDataTable asset imported from the fixed CN2025 client's
// MonsterList.bin by Tools/authoritative_tables.py).  A missing table or row is reported once and
// returns empty / null: the prototype monster numbers and names stay untouched.

#pragma once

#include "CoreMinimal.h"

struct FLXJMonsterDef
{
	/** Client MonsterList column 0 (also the row name). */
	int32 MonsterId = 0;

	/** Client MonsterList column 1. */
	FString DisplayName;

	/** Client MonsterList column 6: .chx model file name. */
	FString ChxName;

	/** Client MonsterList column 44. */
	int32 Skill1 = 0;

	/** Client MonsterList column 45. */
	int32 Skill2 = 0;

	/** Client MonsterList column 27. */
	FString HitEffect;

	/** Client MonsterList column 28. */
	FString Die2Effect;

	/** Client MonsterList column 29. */
	FString DieEffect;
};

namespace LXJMonsters
{
	/** The whole DT_Monster catalog (659 rows), built once from the DataTable. Empty when missing. */
	const TArray<FLXJMonsterDef>& All();

	/** Looks a monster up by its client id; nullptr when the row or the table is missing. */
	const FLXJMonsterDef* FindMonster(int32 MonsterId);
}
