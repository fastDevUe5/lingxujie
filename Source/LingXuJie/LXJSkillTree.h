// Authoritative skill tree reader (LXJ-616).
//
// Reads /Game/Data/DT_SkillTree (official UDataTable asset imported from the fixed CN2025
// client's Resource/skillTree.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The 30 rows are literal base-skill ->
// true-skill pairs; the korean tree name is kept literally, its meaning is not interpreted and
// no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSkillTreeDef
{
	/** Client line field 0: the literal CP949 korean name of the pair. */
	FString TreeName;

	/** Client line field 1: the base skill id. */
	int32 SkillId = 0;

	/** Client line field 2: the paired "true" variant skill id. */
	int32 TrueSkillId = 0;
};

namespace LXJSkillTree
{
	/** All 30 client rows sorted by SkillId, built once from DT_SkillTree. */
	const TArray<FLXJSkillTreeDef>& All();

	/** Looks a row up by its base skill id; nullptr when the row or the table is missing. */
	const FLXJSkillTreeDef* FindBySkillId(int32 SkillId);

	/** Looks a row up by its paired true-variant skill id; nullptr when missing. */
	const FLXJSkillTreeDef* FindByTrueSkillId(int32 TrueSkillId);
}
