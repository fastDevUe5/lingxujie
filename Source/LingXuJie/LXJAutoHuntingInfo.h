// Authoritative auto hunting info reader (LXJ-641).
//
// Reads /Game/Data/DT_AutoHuntingInfo (official UDataTable asset imported from the fixed CN2025
// client's Resource/AutoHuntingInfo.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 18 rows are the active lines of the
// source file (1 HEALING_SKILL + 17 BUFF_SKILL; 3 commented-out lines are not rows). The column
// semantics are not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJAutoHuntingInfoDef
{
	/** Row name: Kind + '_' + decimal SkillIdx (e.g. HEALING_SKILL_900, BUFF_SKILL_1100). */
	FString RowName;

	/** "HEALING_SKILL" (1 row) or "BUFF_SKILL" (17 rows). */
	FString Kind;

	/** Source token 2: SkillIdx, 17 distinct values; 900 is shared by HEALING_SKILL_900 and BUFF_SKILL_900. */
	int32 SkillIdx = 0;

	/** Source token 3: JinSkillIdx; 0 on 8 BUFF rows, non-zero on 10 rows. */
	int32 JinSkillIdx = 0;

	/** Source token 4: SelfTarget (0 or 1); -1 marks the absent cell of HEALING_SKILL_900. */
	int32 SelfTarget = 0;

	/** Source token 5: Korean CP949 DisplayName, 17 distinct values. */
	FString DisplayName;
};

namespace LXJAutoHuntingInfos
{
	/**
	 * All 18 active client rows: HEALING_SKILL first, then BUFF_SKILL rows in ascending SkillIdx
	 * order (118, 218, ..., 1203). Built once from DT_AutoHuntingInfo.
	 */
	const TArray<FLXJAutoHuntingInfoDef>& All();

	/** Looks a row up by its exact row name (case-sensitive FString equality); nullptr when missing. */
	const FLXJAutoHuntingInfoDef* FindByRowName(const FString& RowName);
}
