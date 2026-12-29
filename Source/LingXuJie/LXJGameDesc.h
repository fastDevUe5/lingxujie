// Authoritative client GameDesc reader (LXJ-662).
//
// Reads /Game/Data/DT_GameDesc (official UDataTable asset imported from the fixed CN2025
// client's Ini/GameDesc.bin by Tools/authoritative_tables.py). A missing table is reported once
// and returns an empty catalog / null. The table has 16 directives; no prototype behaviour reads
// this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJGameDescDef
{
	/** Row name = directive name without the leading '*' (e.g. DISPWIDTH) */
	FString Name = TEXT("");

	/** Authoritative Directive = literal directive token including '*' (e.g. *DISPWIDTH) */
	FString Directive = TEXT("");

	/** Reference reader accessor (dword/bool/byte/string/float/float2) */
	FString ValueType = TEXT("");

	/** Authoritative TextValue = GetString payload for string directives; empty otherwise */
	FString TextValue = TEXT("");

	/** Authoritative IntValue = GetDword/GetBool/GetByte payload; 0 otherwise */
	int32 IntValue = 0;

	/** Authoritative FloatValue = first GetFloat payload (float / float2); 0.0 otherwise */
	float FloatValue = 0.0f;

	/** Authoritative FloatValue2 = second GetFloat payload (float2); 0.0 otherwise */
	float FloatValue2 = 0.0f;
};

namespace LXJGameDescs
{
	/**
	 * All 16 client directives in ascending Name order.
	 * Built once from the DT_GameDesc table.
	 */
	const TArray<FLXJGameDescDef>& All();

	/** Looks a directive up by row name (case sensitive); nullptr when missing. */
	const FLXJGameDescDef* FindByName(const FString& Name);
}
