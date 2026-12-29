// Authoritative client CharMake_SelectOption reader (LXJ-651).
//
// Reads /Game/Data/DT_CharMakeSelectOption (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/CharMake_SelectOption.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has 8 rows
// (option categories: SexType, ManHairType, WomanHairType, ManFaceType, WomanFaceType,
// ClothType, BootType, WeaponType), each with 8 (name, Value1, Value2) slots. The column
// meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJCharMakeSelectOptionDef
{
	/** Source column 0: option category key (e.g. CMID_SexType), also the row name. */
	FString OptionKey;

	/** Source column 1: declared option slot count (1, 2, 6 or 8). Meaning NOT interpreted. */
	int32 OptionCount = 0;

	/** 8 option slot names in source order; unused slots are the empty string. */
	TArray<FString> OptionNames;

	/** 8 option slot Value1 literals in source order; unused slots are 0. */
	TArray<int32> OptionValue1;

	/** 8 option slot Value2 literals in source order; unused slots are 0. */
	TArray<int32> OptionValue2;
};

namespace LXJCharMakeSelectOptions
{
	/**
	 * All 8 client rows ordered by OptionKey (the deterministic row order).
	 * Built once from the DT_CharMakeSelectOption table.
	 */
	const TArray<FLXJCharMakeSelectOptionDef>& All();

	/** Looks a row up by its option key (case-sensitive); nullptr when missing. */
	const FLXJCharMakeSelectOptionDef* FindByOptionKey(const FString& OptionKey);
}
