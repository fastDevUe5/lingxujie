// Authoritative skill area list reader (LXJ-628).
//
// Reads /Game/Data/DT_SkillAreaList (official UDataTable asset imported from the fixed CN2025
// client's Resource/SkillAreaList.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 3 data rows are literal 2-field lines
// (SkillAreaId + FilePath); the column meanings are not interpreted and no prototype behaviour
// reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSkillAreaDef
{
	/** Client line field 0: row id, 1..3 ascending. */
	int32 SkillAreaId = 0;

	/** Client line field 1: literal Resource/SkillArea/<name>.bsad path. */
	FString FilePath;
};

namespace LXJSkillAreas
{
	/** All 3 client rows sorted by SkillAreaId ascending. Built once from DT_SkillAreaList. */
	const TArray<FLXJSkillAreaDef>& All();

	/** Looks a row up by its SkillAreaId; nullptr when missing. */
	const FLXJSkillAreaDef* FindBySkillAreaId(int32 SkillAreaId);
}
