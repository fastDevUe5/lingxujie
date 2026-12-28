// Authoritative titan rule reader (LXJ-614).
//
// Reads /Game/Data/DT_TitanRule (official UDataTable asset imported from the fixed CN2025
// client's Resource/TitanRule.bin by Tools/authoritative_tables.py).  A missing table is reported
// once and returns an empty catalog / null.  The 14 rows are literal #NAME<TAB>integer pairs;
// the rule meaning and unit are not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJTitanRuleDef
{
	/** Client line field 0: the literal rule key including its leading '#'. */
	FString RuleName;

	/** Client line field 1: the literal integer value. */
	int32 Value = 0;
};

namespace LXJTitanRule
{
	/**
	 * All 14 client rules sorted by rule name (FUEL_CONVERTRATE_FROM_TITANVAMP ..
	 * TITAN_VAMP_VALID_TIME), built once from DT_TitanRule.
	 */
	const TArray<FLXJTitanRuleDef>& All();

	/**
	 * Looks a rule up by name; the leading '#' is optional and the comparison ignores case
	 * (so "TITAN_MAINTAIN_TIME", "#titan_maintain_time" and "#TITAN_MAINTAIN_TIME" all resolve).
	 * nullptr when missing.
	 */
	const FLXJTitanRuleDef* FindRule(const FString& RuleName);

	/** Returns the rule's literal value, or DefaultValue when the rule is missing. */
	int32 GetValue(const FString& RuleName, int32 DefaultValue);
}
