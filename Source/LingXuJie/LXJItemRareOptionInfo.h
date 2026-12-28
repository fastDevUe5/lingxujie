// Authoritative item rare option reader (LXJ-615).
//
// Reads /Game/Data/DT_ItemRareOptionInfo (official UDataTable asset imported from the fixed CN2025
// client's Resource/Item_RareOptionInfo.bin by Tools/authoritative_tables.py). A missing table is
// reported once and returns an empty catalog / null. The 14 rows are the literal #KIND rows of
// the client matrix (19 Min/Max stat pairs); the stat meanings and units are not interpreted and
// no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJItemRareOptionInfoDef
{
	/** Client row field 0: the literal kind key including its leading '#', e.g. "#GUM". */
	FString Kind;

	/** Nearest preceding '@' group row, e.g. "@WEAPONS". Literal token, not interpreted. */
	FString Section;

	/**
	 * The 38 literal integers in client column order: values[2i] is the Min token of stat i and
	 * values[2i+1] its Max token, for the 19 stat codes in LXJItemRareOptionInfo::StatNames().
	 */
	TArray<int32> Values;
};

namespace LXJItemRareOptionInfo
{
	/** The 19 literal stat header tokens, in client column order ("GENGOL" .. "TREE_DF"). */
	const TArray<FString>& StatNames();

	/**
	 * All 14 client kinds sorted by kind name (#AMGI .. #SHOES), built once from
	 * DT_ItemRareOptionInfo.
	 */
	const TArray<FLXJItemRareOptionInfoDef>& All();

	/**
	 * Looks a kind up by name; the leading '#' is optional and the comparison ignores case
	 * (so "GUM", "#gum" and "#GUM" all resolve). nullptr when missing.
	 */
	const FLXJItemRareOptionInfoDef* FindKind(const FString& Kind);

	/**
	 * Looks a stat up by its literal header token (case-insensitive; "EATRH_DF" keeps the client
	 * spelling). On success writes the Min/Max pair of that stat and returns true.
	 */
	bool FindStat(const FLXJItemRareOptionInfoDef& Def, const FString& StatName,
		int32& OutMin, int32& OutMax);

	/** Returns the kind's literal Min value for a stat, or DefaultValue when either is missing. */
	int32 GetMin(const FString& Kind, const FString& StatName, int32 DefaultValue);

	/** Returns the kind's literal Max value for a stat, or DefaultValue when either is missing. */
	int32 GetMax(const FString& Kind, const FString& StatName, int32 DefaultValue);
}
