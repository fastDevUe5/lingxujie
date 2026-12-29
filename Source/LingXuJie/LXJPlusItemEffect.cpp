#include "LXJPlusItemEffect.h"

#include "Engine/DataTable.h"
#include "LXJPlusItemEffectTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/PlusItemEffect.bin (LXJ-650).
	const TCHAR* const GLXJPlusItemEffectTablePath =
		TEXT("/Game/Data/DT_PlusItemEffect.DT_PlusItemEffect");

	UDataTable* LXJGetPlusItemEffectTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJPlusItemEffectTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PlusItemEffectTable: %s is missing; the plus item effect catalog stays empty until the table is imported"),
						GLXJPlusItemEffectTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPlusItemEffectDef LXJMakePlusItemEffectDef(const FLXJPlusItemEffectRow& Row)
	{
		FLXJPlusItemEffectDef Def;
		Def.ItemType = Row.ItemType;
		Def.ChxNames.Add(Row.ChxName1);
		Def.ChxNames.Add(Row.ChxName2);
		Def.ChxNames.Add(Row.ChxName3);
		Def.ChxNames.Add(Row.ChxName4);
		Def.ChxNames.Add(Row.ChxName5);
		Def.ChxNames.Add(Row.ChxName6);
		Def.ChxNames.Add(Row.ChxName7);
		Def.ChxNames.Add(Row.ChxName8);
		Def.ChxNames.Add(Row.ChxName9);
		Def.ChxNames.Add(Row.ChxName10);
		Def.ChxNames.Add(Row.ChxName11);
		Def.ChxNames.Add(Row.ChxName12);
		Def.ChxNames.Add(Row.ChxName13);
		Def.ChxNames.Add(Row.ChxName14);
		Def.ChxNames.Add(Row.ChxName15);
		Def.ChxNames.Add(Row.ChxName16);
		Def.ChxNames.Add(Row.ChxName17);
		Def.ChxNames.Add(Row.ChxName18);
		Def.ChxNames.Add(Row.ChxName19);
		Def.ChxNames.Add(Row.ChxName20);
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJPlusItemEffectDef> LXJBuildPlusItemEffectCatalog()
	{
		TArray<FLXJPlusItemEffectDef> Rows;
		UDataTable* Table = LXJGetPlusItemEffectTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJPlusItemEffectRow>. The row map order is not stable, so the catalog is
		// sorted by ItemType to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPlusItemEffectRow* Row = Table->FindRow<FLXJPlusItemEffectRow>(
				Pair.Key, TEXT("LXJPlusItemEffects.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakePlusItemEffectDef(*Row));
			}
		}
		Rows.Sort([](const FLXJPlusItemEffectDef& A, const FLXJPlusItemEffectDef& B)
		{
			return A.ItemType < B.ItemType;
		});
		return Rows;
	}
}

const TArray<FLXJPlusItemEffectDef>& LXJPlusItemEffects::All()
{
	static const TArray<FLXJPlusItemEffectDef> Catalog = LXJBuildPlusItemEffectCatalog();
	return Catalog;
}

const FLXJPlusItemEffectDef* LXJPlusItemEffects::FindByItemType(int32 ItemType)
{
	for (const FLXJPlusItemEffectDef& Def : All())
	{
		if (Def.ItemType == ItemType)
		{
			return &Def;
		}
	}
	return nullptr;
}
