// Authoritative client QuestScript reader (LXJ-656).
//
// Reads /Game/Data/DT_QuestScript (official UDataTable asset imported from the fixed
// CN2025 client's Resource/QuestScript/QuestScript.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 1133 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJQuestScriptDef
{
	/** Derived EntryId = 1-based order of $SUBQUEST blocks (1..1133) */
	int32 EntryId = 0;

	/** Authoritative QuestId literal from '$QUEST <id>' */
	int32 QuestId = 0;

	/** Authoritative SubQuestId literal from '$SUBQUEST <id>' */
	int32 SubQuestId = 0;

	/** Derived SourceLine = 1-based decoded line of the $SUBQUEST line */
	int32 SourceLine = 0;

	/** Authoritative Comment = text after '{' on the subquest brace line */
	FString Comment = TEXT("");

	/** Derived DirectiveCount = number of directive lines in the subquest */
	int32 DirectiveCount = 0;

	/** Authoritative Directives = '#KIND rest' lines joined with newline (whitespace normalised) */
	FString Directives = TEXT("");

	/** Derived LimitCount = number of #LIMIT directives */
	int32 LimitCount = 0;

	/** Derived TriggerCount = number of #TRIGGER directives */
	int32 TriggerCount = 0;

	/** Derived NpcScriptCount = number of #NPCSCRIPT directives */
	int32 NpcScriptCount = 0;

	/** Derived NpcAddCount = number of #NPCADD directives */
	int32 NpcAddCount = 0;


};

namespace LXJQuestScripts
{
	/**
	 * All 1133 client rows in ascending EntryId order.
	 * Built once from the DT_QuestScript table.
	 */
	const TArray<FLXJQuestScriptDef>& All();

	/** Row with the given pair of keys; nullptr when missing. */
	const FLXJQuestScriptDef* FindByQuestAndSubQuest(int32 QuestId, int32 SubQuestId);

	/** Looks a row up by its EntryId; nullptr when missing or out of range. */
	const FLXJQuestScriptDef* FindByEntryId(int32 EntryId);
}
