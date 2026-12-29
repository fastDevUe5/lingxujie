#include "LXJKyungGongInfo.h"

#include "Engine/DataTable.h"
#include "LXJKyungGongInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/KyungGongInfo.bin (LXJ-654).
	const TCHAR* const GLXJKyungGongInfoTablePath =
		TEXT("/Game/Data/DT_KyungGongInfo.DT_KyungGongInfo");

	UDataTable* LXJGetKyungGongInfoTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJKyungGongInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] KyungGongInfoTable: %s is missing; the KyungGongInfo catalog stays empty until the table is imported"),
						GLXJKyungGongInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJKyungGongInfoDef LXJMakeKyungGongInfoDef(const FLXJKyungGongInfoRow& Row)
	{
		FLXJKyungGongInfoDef Def;
		Def.EntryId = Row.EntryId;
		Def.DisplayName = Row.DisplayName;
		Def.Value2 = Row.Value2;
		Def.Value3 = Row.Value3;
		Def.Value4 = Row.Value4;
		Def.Value5 = Row.Value5;
		Def.Value6 = Row.Value6;
		Def.Value7 = Row.Value7;
		Def.Value8 = Row.Value8;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJKyungGongInfoDef> LXJBuildKyungGongInfoCatalog()
	{
		TArray<FLXJKyungGongInfoDef> Rows;
		UDataTable* Table = LXJGetKyungGongInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJKyungGongInfoRow>. The row map order is not stable, so the catalog is sorted by
		// EntryId to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJKyungGongInfoRow* Row = Table->FindRow<FLXJKyungGongInfoRow>(
				Pair.Key, TEXT("LXJKyungGongInfos.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeKyungGongInfoDef(*Row));
			}
		}
		Rows.Sort([](const FLXJKyungGongInfoDef& A, const FLXJKyungGongInfoDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}
}

const TArray<FLXJKyungGongInfoDef>& LXJKyungGongInfos::All()
{
	static const TArray<FLXJKyungGongInfoDef> Catalog = LXJBuildKyungGongInfoCatalog();
	return Catalog;
}

const FLXJKyungGongInfoDef* LXJKyungGongInfos::FindByEntryId(int32 EntryId)
{
	for (const FLXJKyungGongInfoDef& Def : All())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
