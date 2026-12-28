// Authoritative TitanList reader (LXJ-640).
//
// Reads /Game/Data/DT_TitanList (official UDataTable asset imported from the fixed CN2025
// client's Resource/TitanList.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 20 rows carry EntryId (the row name),
// the Korean DisplayName, the constant model file names ChxName / ModName and the literal
// integers Value1..Value90 whose meaning is not proven. No prototype behaviour reads this
// catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTitanListDef
{
	/** Column 0 (also the row name): EntryId 1..20. */
	int32 EntryId = 0;
	/** Column 1: Korean name in CP949, 20 distinct. */
	FString DisplayName;
	/** Column 2: constant titan_b.chx. */
	FString ChxName;
	/** Column 3: constant t_bone_h01_lod2.mod. */
	FString ModName;
	/** Columns 5..34, 36..65, 67..96: literal integer tokens; meaning NOT interpreted. */
	int32 Value1 = 0;
	int32 Value2 = 0;
	int32 Value3 = 0;
	int32 Value4 = 0;
	int32 Value5 = 0;
	int32 Value6 = 0;
	int32 Value7 = 0;
	int32 Value8 = 0;
	int32 Value9 = 0;
	int32 Value10 = 0;
	int32 Value11 = 0;
	int32 Value12 = 0;
	int32 Value13 = 0;
	int32 Value14 = 0;
	int32 Value15 = 0;
	int32 Value16 = 0;
	int32 Value17 = 0;
	int32 Value18 = 0;
	int32 Value19 = 0;
	int32 Value20 = 0;
	int32 Value21 = 0;
	int32 Value22 = 0;
	int32 Value23 = 0;
	int32 Value24 = 0;
	int32 Value25 = 0;
	int32 Value26 = 0;
	int32 Value27 = 0;
	int32 Value28 = 0;
	int32 Value29 = 0;
	int32 Value30 = 0;
	int32 Value31 = 0;
	int32 Value32 = 0;
	int32 Value33 = 0;
	int32 Value34 = 0;
	int32 Value35 = 0;
	int32 Value36 = 0;
	int32 Value37 = 0;
	int32 Value38 = 0;
	int32 Value39 = 0;
	int32 Value40 = 0;
	int32 Value41 = 0;
	int32 Value42 = 0;
	int32 Value43 = 0;
	int32 Value44 = 0;
	int32 Value45 = 0;
	int32 Value46 = 0;
	int32 Value47 = 0;
	int32 Value48 = 0;
	int32 Value49 = 0;
	int32 Value50 = 0;
	int32 Value51 = 0;
	int32 Value52 = 0;
	int32 Value53 = 0;
	int32 Value54 = 0;
	int32 Value55 = 0;
	int32 Value56 = 0;
	int32 Value57 = 0;
	int32 Value58 = 0;
	int32 Value59 = 0;
	int32 Value60 = 0;
	int32 Value61 = 0;
	int32 Value62 = 0;
	int32 Value63 = 0;
	int32 Value64 = 0;
	int32 Value65 = 0;
	int32 Value66 = 0;
	int32 Value67 = 0;
	int32 Value68 = 0;
	int32 Value69 = 0;
	int32 Value70 = 0;
	int32 Value71 = 0;
	int32 Value72 = 0;
	int32 Value73 = 0;
	int32 Value74 = 0;
	int32 Value75 = 0;
	int32 Value76 = 0;
	int32 Value77 = 0;
	int32 Value78 = 0;
	int32 Value79 = 0;
	int32 Value80 = 0;
	int32 Value81 = 0;
	int32 Value82 = 0;
	int32 Value83 = 0;
	int32 Value84 = 0;
	int32 Value85 = 0;
	int32 Value86 = 0;
	int32 Value87 = 0;
	int32 Value88 = 0;
	int32 Value89 = 0;
	int32 Value90 = 0;
};

namespace LXJTitanLists
{
	/**
	 * All 20 client rows in ascending EntryId order (1..20), built once from DT_TitanList.
	 */
	const TArray<FLXJTitanListDef>& All();

	/** Looks a row up by its exact EntryId; nullptr when missing. */
	const FLXJTitanListDef* FindByEntryId(int32 EntryId);
}
