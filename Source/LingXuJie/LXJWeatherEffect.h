// Authoritative client WeatherEffect reader (LXJ-653).
//
// Reads /Game/Data/DT_WeatherEffect (official UDataTable asset imported from the fixed
// CN2025 client's Resource/Client/WeatherEffect.bin by Tools/authoritative_tables.py).
// A missing table is reported once and returns an empty catalog / null. The table has
// 2 rows; column meaning is not interpreted and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJWeatherEffectDef
{
	/** Source column 0 (derived): 0-based source line index 0..1 (also the row name). Meaning NOT interpreted. */
	int32 EntryIndex = 0;

	/** Source line literal text: one weather effect file name (Snow.chx / flower.chx). Meaning NOT interpreted. */
	FString EffectFile;
};

namespace LXJWeatherEffects
{
	/**
	 * All 2 client rows in ascending EntryIndex order (source order).
	 * Built once from the DT_WeatherEffect table.
	 */
	const TArray<FLXJWeatherEffectDef>& All();

	/** Looks a row up by its EntryIndex; nullptr when missing or out of range. */
	const FLXJWeatherEffectDef* FindByEntryIndex(int32 EntryIndex);
}
