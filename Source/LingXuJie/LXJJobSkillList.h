// Authoritative job skill keyword group reader (LXJ-613).
//
// Reads /Game/Data/DT_JobSkillList (official UDataTable asset imported from the fixed CN2025
// client's Resource/JobSkillList.bin by Tools/authoritative_tables.py).  A missing table is
// reported once and returns an empty catalog / null.  The two rows are literal keyword groups
// (#HWAKUNG / #GEUKMA, 42 skill ids each); the keyword meaning is not interpreted and no
// prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJJobSkillListDef
{
	/** Client line field 0: the literal keyword including its leading '#'. */
	FString Keyword;

	/** Client line field 1: number of skill ids listed on the line. */
	int32 SkillCount = 0;

	/** Client line fields 2..n parsed from the space-separated SkillIds string. */
	TArray<int32> SkillIds;
};

namespace LXJJobSkillList
{
	/** Both client rows sorted by keyword (#GEUKMA, #HWAKUNG), built once from DT_JobSkillList. */
	const TArray<FLXJJobSkillListDef>& All();

	/**
	 * Looks a keyword up by name; the leading '#' is optional and the comparison ignores case
	 * (so "HWAKUNG", "#hwakung" and "#HWAKUNG" all resolve).  nullptr when missing.
	 */
	const FLXJJobSkillListDef* FindKeyword(const FString& Keyword);
}
