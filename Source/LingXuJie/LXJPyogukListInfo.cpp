#include "LXJPyogukListInfo.h"

#include "Engine/DataTable.h"
#include "LXJPyogukListInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/PyogukListInfo.bin (LXJ-653).
	const TCHAR* const GLXJPyogukListInfoTablePath =
		TEXT("/Game/Data/DT_PyogukListInfo.DT_PyogukListInfo");

	UDataTable* LXJGetPyogukListInfoTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJPyogukListInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PyogukListInfoTable: %s is missing; the PyogukListInfo catalog stays empty until the table is imported"),
						GLXJPyogukListInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPyogukListInfoDef LXJMakePyogukListInfoDef(const FLXJPyogukListInfoRow& Row)
	{
		FLXJPyogukListInfoDef Def;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJPyogukListInfoDef> LXJBuildPyogukListInfoCatalog()
	{
		TArray<FLXJPyogukListInfoDef> Rows;
		UDataTable* Table = LXJGetPyogukListInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJPyogukListInfoRow>. The row map order is not stable, so the catalog
		// is sorted by Value1 to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPyogukListInfoRow* Row = Table->FindRow<FLXJPyogukListInfoRow>(
				Pair.Key, TEXT("LXJPyogukListInfos.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakePyogukListInfoDef(*Row));
			}
		}
		Rows.Sort([](const FLXJPyogukListInfoDef& A, const FLXJPyogukListInfoDef& B)
		{
			return A.Value1 < B.Value1;
		});
		return Rows;
	}
}

const TArray<FLXJPyogukListInfoDef>& LXJPyogukListInfos::All()
{
	static const TArray<FLXJPyogukListInfoDef> Catalog = LXJBuildPyogukListInfoCatalog();
	return Catalog;
}

const FLXJPyogukListInfoDef* LXJPyogukListInfos::FindByValue1(int64 Value1)
{
	for (const FLXJPyogukListInfoDef& Def : All())
	{
		if (Def.Value1 == Value1)
		{
			return &Def;
		}
	}
	return nullptr;
}
