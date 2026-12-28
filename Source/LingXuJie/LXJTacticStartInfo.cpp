#include "LXJTacticStartInfo.h"

#include "Engine/DataTable.h"
#include "LXJTacticStartInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/tacticstartinfo.bin (LXJ-639).  Rows are keyed by the decimal TacticId.
	const TCHAR* const GTacticStartInfoTablePath =
		TEXT("/Game/Data/DT_TacticStartInfo.DT_TacticStartInfo");

	UDataTable* GetTacticStartInfoTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetQuestRegenTable in LXJQuestRegen.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GTacticStartInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TacticStartInfoTable: %s is missing; the tactic start info catalog stays empty until the table is imported"),
						GTacticStartInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTacticStartInfoDef MakeTacticStartInfoDef(const FLXJTacticStartInfoRow& Row)
	{
		FLXJTacticStartInfoDef Def;
		Def.TacticId = Row.TacticId;
		Def.DisplayName = Row.DisplayName;
		Def.MemberCount = Row.MemberCount;
		Def.Value3 = Row.Value3;
		Def.Value4 = Row.Value4;
		Def.Value5 = Row.Value5;
		Def.StartEffect = Row.StartEffect;
		Def.TacticIdCopy = Row.TacticIdCopy;
		Def.PosX1 = Row.PosX1;
		Def.PosY1 = Row.PosY1;
		Def.PosX2 = Row.PosX2;
		Def.PosY2 = Row.PosY2;
		Def.PosX3 = Row.PosX3;
		Def.PosY3 = Row.PosY3;
		Def.PosX4 = Row.PosX4;
		Def.PosY4 = Row.PosY4;
		Def.PosX5 = Row.PosX5;
		Def.PosY5 = Row.PosY5;
		Def.PosX6 = Row.PosX6;
		Def.PosY6 = Row.PosY6;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// table readers (LXJItems.cpp ... LXJAvatarEquip.cpp), whose anonymous-namespace helpers
	// would collide.
	TArray<FLXJTacticStartInfoDef> BuildTacticStartInfoCatalog()
	{
		TArray<FLXJTacticStartInfoDef> Rows;
		UDataTable* Table = GetTacticStartInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJTacticStartInfoRow> so the row struct is checked
		// by the engine.  The row map order is not stable, so the catalog is sorted by
		// TacticId to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTacticStartInfoRow* Row = Table->FindRow<FLXJTacticStartInfoRow>(
				Pair.Key, TEXT("LXJTacticStartInfos.All"), false);
			if (Row)
			{
				Rows.Add(MakeTacticStartInfoDef(*Row));
			}
		}
		Rows.Sort([](const FLXJTacticStartInfoDef& A, const FLXJTacticStartInfoDef& B)
		{
			return A.TacticId < B.TacticId;
		});
		return Rows;
	}

	/** All 17 client rows, sorted by TacticId. Built once, on first use, from DT_TacticStartInfo. */
	const TArray<FLXJTacticStartInfoDef>& TacticStartInfoCatalog()
	{
		static const TArray<FLXJTacticStartInfoDef> Rows = BuildTacticStartInfoCatalog();
		return Rows;
	}
}

const TArray<FLXJTacticStartInfoDef>& LXJTacticStartInfos::All()
{
	return TacticStartInfoCatalog();
}

const FLXJTacticStartInfoDef* LXJTacticStartInfos::FindByTacticId(int32 TacticId)
{
	for (const FLXJTacticStartInfoDef& Def : TacticStartInfoCatalog())
	{
		if (Def.TacticId == TacticId)
		{
			return &Def;
		}
	}
	return nullptr;
}
