// Authoritative skill catalog reader (LXJ-611).
//
// Reads /Game/Data/DT_Skill (official UDataTable asset imported from the fixed CN2025 client's
// Resource/SkillList.bin by Tools/authoritative_tables.py).  A missing table is reported once and
// returns an empty catalog / null: no prototype behaviour is touched.  Only SkillId, DisplayName
// and the three .beff file-name columns are exposed; the numeric columns are candidates only.

#pragma once

#include "CoreMinimal.h"

struct FLXJSkillDef
{
	/** Client SkillList column 0 (also the row name). */
	int32 SkillId = 0;

	/** Client SkillList column 1: the GBK display name, kept as stored (some are literal '?'). */
	FString DisplayName;

	/** Client SkillList column 24: effect script file name, "0" when none. */
	FString EffectScript1;

	/** Client SkillList column 25: effect script file name, "0" when none. */
	FString EffectScript2;

	/** Client SkillList column 28: effect script file name, "0" when none. */
	FString EffectScript3;
};

namespace LXJSkills
{
	/** The whole DT_Skill catalog (1907 rows), built once from the DataTable. Empty when missing. */
	const TArray<FLXJSkillDef>& All();

	/** Looks a skill up by its client skill id; nullptr when the row or the table is missing. */
	const FLXJSkillDef* FindSkill(int32 SkillId);
}
