// Authoritative flag npc info reader (LXJ-645).
//
// Reads /Game/Data/DT_FlagNpcInfo (official UDataTable asset imported from the fixed CN2025
// client's Resource/FlagNpcInfo.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 2 rows are the source's literal
// #block keys (Key without the leading '#' is the row key) with 7 single-integer values each;
// the meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJFlagNpcInfoDef
{
	/** Block header without the leading '#': GTDAY_FLG / SGDAY_FLG (row name). */
	FString Key;

	/** The 7 single-integer lines of the block in source order. Meaning NOT interpreted. */
	int32 Value1 = 0;
	int32 Value2 = 0;
	int32 Value3 = 0;
	int32 Value4 = 0;
	int32 Value5 = 0;
	int32 Value6 = 0;
	int32 Value7 = 0;
};

namespace LXJFlagNpcInfos
{
	/**
	 * All 2 client rows in source file order (GTDAY_FLG, SGDAY_FLG), built once from
	 * DT_FlagNpcInfo.
	 */
	const TArray<FLXJFlagNpcInfoDef>& All();

	/**
	 * Looks a row up by its exact Key (no leading '#', compared with ESearchCase::CaseSensitive);
	 * nullptr when missing.
	 */
	const FLXJFlagNpcInfoDef* FindByKey(const FString& Key);
}
