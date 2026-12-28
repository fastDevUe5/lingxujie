// Authoritative quest regen reader (LXJ-630).
//
// Reads /Game/Data/DT_QuestRegen (official UDataTable asset imported from the fixed CN2025
// client's Resource/QuestScript/QuestRegen.bin by Tools/authoritative_tables.py).  A missing
// table is reported once and returns an empty catalog / null.  The 16 rows are the source's
// literal directive values (Regentype 1..16 is the row key); the directive semantics are not
// interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJQuestRegenDef
{
	/** Block header Regentype (1..16), row name in decimal. */
	int32 Regentype = 0;

	/** `#CONDITION` token 1 (1 on all 16 blocks). */
	int32 Condition = 0;

	/** `#MONSTER` token 1 (1 on all 16 blocks). */
	int32 MonsterArg = 0;

	/** `#MONSTER` token 2: MonsterList MonsterId (8 distinct ids, 16 references). */
	int32 MonsterId = 0;

	/** `#RADIUS` token 1: 10 on Regentype 1-8, 5 on Regentype 9-16. */
	int32 Radius = 0;

	/** `#ONEPOS` token 1: literal two-decimal source string. */
	FString OnePosX;

	/** `#ONEPOS` token 2: literal two-decimal source string. */
	FString OnePosY;

	/** `#POSITION` token 1 (0 on all 16 blocks). */
	int32 PosType = 0;

	/** `#POSITION` token 2 (literal 12499.63 on all 16 blocks). */
	FString PosX;

	/** `#POSITION` token 3 (literal 5933.75 on all 16 blocks). */
	FString PosY;

	/** `#POSITION` token 4 (10 on all 16 blocks). */
	int32 PosTail = 0;
};

namespace LXJQuestRegens
{
	/** All 16 client rows sorted by Regentype ascending. Built once from DT_QuestRegen. */
	const TArray<FLXJQuestRegenDef>& All();

	/** Looks a row up by its Regentype; nullptr when missing. */
	const FLXJQuestRegenDef* FindByRegentype(int32 Regentype);
}
