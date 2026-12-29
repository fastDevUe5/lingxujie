#include "LXJWeatherEffect.h"

#include "Engine/DataTable.h"
#include "LXJWeatherEffectTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/WeatherEffect.bin (LXJ-653).
	const TCHAR* const GLXJWeatherEffectTablePath =
		TEXT("/Game/Data/DT_WeatherEffect.DT_WeatherEffect");

	UDataTable* LXJGetWeatherEffectTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJWeatherEffectTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] WeatherEffectTable: %s is missing; the WeatherEffect catalog stays empty until the table is imported"),
						GLXJWeatherEffectTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJWeatherEffectDef LXJMakeWeatherEffectDef(const FLXJWeatherEffectRow& Row)
	{
		FLXJWeatherEffectDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.EffectFile = Row.EffectFile;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJWeatherEffectDef> LXJBuildWeatherEffectCatalog()
	{
		TArray<FLXJWeatherEffectDef> Rows;
		UDataTable* Table = LXJGetWeatherEffectTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJWeatherEffectRow>. The row map order is not stable, so the catalog
		// is sorted by EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJWeatherEffectRow* Row = Table->FindRow<FLXJWeatherEffectRow>(
				Pair.Key, TEXT("LXJWeatherEffects.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeWeatherEffectDef(*Row));
			}
		}
		Rows.Sort([](const FLXJWeatherEffectDef& A, const FLXJWeatherEffectDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJWeatherEffectDef>& LXJWeatherEffects::All()
{
	static const TArray<FLXJWeatherEffectDef> Catalog = LXJBuildWeatherEffectCatalog();
	return Catalog;
}

const FLXJWeatherEffectDef* LXJWeatherEffects::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJWeatherEffectDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
