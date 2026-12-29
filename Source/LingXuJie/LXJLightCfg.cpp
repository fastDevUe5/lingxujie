#include "LXJLightCfg.h"

#include "Engine/DataTable.h"
#include "LXJLightCfgTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/light.cfg (LXJ-662).
	const TCHAR* const GLXJLightCfgTablePath =
		TEXT("/Game/Data/DT_LightCfg.DT_LightCfg");

	UDataTable* LXJGetLXJLightCfgTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJLightCfgTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] LightCfgTable: %s is missing; the LightCfg catalog stays empty until the table is imported"),
						GLXJLightCfgTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJLightCfgDef> LXJBuildLXJLightCfgCatalog()
	{
		TArray<FLXJLightCfgDef> Rows;
		UDataTable* Table = LXJGetLXJLightCfgTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJLightCfgRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJLightCfgRow* Row = Table->FindRow<FLXJLightCfgRow>(
				Pair.Key, TEXT("LXJLightCfgs.All"), false);
			if (Row)
			{
				FLXJLightCfgDef Def;
				Def.Name = Pair.Key.ToString();
				Def.EntryIndex = Row->EntryIndex;
				Def.Value1 = Row->Value1;
				Def.Value2 = Row->Value2;
				Def.Value3 = Row->Value3;
				Def.Value4 = Row->Value4;
				Rows.Add(Def);
			}
		}
		Rows.Sort([](const FLXJLightCfgDef& A, const FLXJLightCfgDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJLightCfgDef>& LXJLightCfgs::All()
{
	static const TArray<FLXJLightCfgDef> Catalog = LXJBuildLXJLightCfgCatalog();
	return Catalog;
}

const FLXJLightCfgDef* LXJLightCfgs::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJLightCfgDef& Def : LXJLightCfgs::All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
