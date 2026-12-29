#include "LXJItemDragonBlessingOptionInfo.h"

#include "Engine/DataTable.h"
#include "LXJItemDragonBlessingOptionInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/Item_DragonBlessingOptionInfo.bin (LXJ-654).
	const TCHAR* const GLXJItemDragonBlessingOptionInfoTablePath =
		TEXT("/Game/Data/DT_ItemDragonBlessingOptionInfo.DT_ItemDragonBlessingOptionInfo");

	UDataTable* LXJGetItemDragonBlessingOptionInfoTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJItemDragonBlessingOptionInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemDragonBlessingOptionInfoTable: %s is missing; the Item_DragonBlessingOptionInfo catalog stays empty until the table is imported"),
						GLXJItemDragonBlessingOptionInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJItemDragonBlessingOptionInfoDef LXJMakeItemDragonBlessingOptionInfoDef(const FLXJItemDragonBlessingOptionInfoRow& Row)
	{
		FLXJItemDragonBlessingOptionInfoDef Def;
		Def.Kind = Row.Kind;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		Def.Value4 = Row.Value4;
		Def.Value5 = Row.Value5;
		Def.Value6 = Row.Value6;
		Def.Value7 = Row.Value7;
		Def.Value8 = Row.Value8;
		Def.Value9 = Row.Value9;
		Def.Value10 = Row.Value10;
		Def.Value11 = Row.Value11;
		Def.Value12 = Row.Value12;
		Def.Value13 = Row.Value13;
		Def.Value14 = Row.Value14;
		Def.Value15 = Row.Value15;
		Def.Value16 = Row.Value16;
		Def.Value17 = Row.Value17;
		Def.Value18 = Row.Value18;
		Def.Value19 = Row.Value19;
		Def.Value20 = Row.Value20;
		Def.Value21 = Row.Value21;
		Def.Value22 = Row.Value22;
		Def.Value23 = Row.Value23;
		Def.Value24 = Row.Value24;
		Def.Value25 = Row.Value25;
		Def.Value26 = Row.Value26;
		Def.Value27 = Row.Value27;
		Def.Value28 = Row.Value28;
		Def.Value29 = Row.Value29;
		Def.Value30 = Row.Value30;
		Def.Value31 = Row.Value31;
		Def.Value32 = Row.Value32;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJItemDragonBlessingOptionInfoDef> LXJBuildItemDragonBlessingOptionInfoCatalog()
	{
		TArray<FLXJItemDragonBlessingOptionInfoDef> Rows;
		UDataTable* Table = LXJGetItemDragonBlessingOptionInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJItemDragonBlessingOptionInfoRow>. The row map order is not stable, so the catalog is sorted by
		// Kind to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJItemDragonBlessingOptionInfoRow* Row = Table->FindRow<FLXJItemDragonBlessingOptionInfoRow>(
				Pair.Key, TEXT("LXJItemDragonBlessingOptionInfos.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeItemDragonBlessingOptionInfoDef(*Row));
			}
		}
		Rows.Sort([](const FLXJItemDragonBlessingOptionInfoDef& A, const FLXJItemDragonBlessingOptionInfoDef& B)
		{
			return A.Kind.Compare(B.Kind, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}
}

const TArray<FLXJItemDragonBlessingOptionInfoDef>& LXJItemDragonBlessingOptionInfos::All()
{
	static const TArray<FLXJItemDragonBlessingOptionInfoDef> Catalog = LXJBuildItemDragonBlessingOptionInfoCatalog();
	return Catalog;
}

const FLXJItemDragonBlessingOptionInfoDef* LXJItemDragonBlessingOptionInfos::FindByKind(const FString& Kind)
{
	for (const FLXJItemDragonBlessingOptionInfoDef& Def : All())
	{
		if (Def.Kind.Equals(Kind, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
