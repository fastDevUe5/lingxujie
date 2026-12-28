// Authoritative SuryunMonster reader (LXJ-634).
//
// Reads /Game/Data/DT_SuryunMonster (official UDataTable asset imported from the fixed CN2025
// client's Resource/SuryunMonster.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 100 rows are the source's literal
// 16 integers per row (EntryId is the row key); the meaning of AuxA/AuxB and any consumer are
// not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJSuryunMonsterDef
{
	/** Column 0 (also the row name): 1..100 consecutive ascending. */
	int32 EntryId = 0;

	/** Slot 1 MonsterId: integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	int32 Slot1MonsterId = 0;
	/** Slot 1 AuxA: literal integer; meaning NOT interpreted. */
	int32 Slot1AuxA = 0;
	/** Slot 1 AuxB: literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	int32 Slot1AuxB = 0;

	/** Slot 2 MonsterId: integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	int32 Slot2MonsterId = 0;
	/** Slot 2 AuxA: literal integer; meaning NOT interpreted. */
	int32 Slot2AuxA = 0;
	/** Slot 2 AuxB: literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	int32 Slot2AuxB = 0;

	/** Slot 3 MonsterId: integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	int32 Slot3MonsterId = 0;
	/** Slot 3 AuxA: literal integer; meaning NOT interpreted. */
	int32 Slot3AuxA = 0;
	/** Slot 3 AuxB: literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	int32 Slot3AuxB = 0;

	/** Slot 4 MonsterId: integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	int32 Slot4MonsterId = 0;
	/** Slot 4 AuxA: literal integer; meaning NOT interpreted. */
	int32 Slot4AuxA = 0;
	/** Slot 4 AuxB: literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	int32 Slot4AuxB = 0;

	/** Slot 5 MonsterId: integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	int32 Slot5MonsterId = 0;
	/** Slot 5 AuxA: literal integer; meaning NOT interpreted. */
	int32 Slot5AuxA = 0;
	/** Slot 5 AuxB: literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	int32 Slot5AuxB = 0;
};

namespace LXJSuryunMonsters
{
	/**
	 * All 100 client rows in ascending EntryId order (1..100), built once from DT_SuryunMonster.
	 */
	const TArray<FLXJSuryunMonsterDef>& All();

	/** Looks a row up by its exact EntryId; nullptr when missing. */
	const FLXJSuryunMonsterDef* FindByEntryId(int32 EntryId);
}
