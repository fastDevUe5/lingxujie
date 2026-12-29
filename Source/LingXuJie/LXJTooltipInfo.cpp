#include "LXJTooltipInfo.h"

#include "Engine/DataTable.h"
#include "LXJTooltipInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/Tooltipinfo.bin (LXJ-656).
	const TCHAR* const GLXJTooltipInfoTablePath =
		TEXT("/Game/Data/DT_TooltipInfo.DT_TooltipInfo");

	UDataTable* LXJGetLXJTooltipInfoTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJTooltipInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TooltipInfoTable: %s is missing; the Tooltipinfo catalog stays empty until the table is imported"),
						GLXJTooltipInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTooltipInfoDef LXJMakeLXJTooltipInfoDef(const FLXJTooltipInfoRow& Row)
	{
		FLXJTooltipInfoDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.MsgId = Row.MsgId;
		Def.Body = Row.Body;
		Def.LineCount = Row.LineCount;
		Def.Closed = Row.Closed;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJTooltipInfoDef> LXJBuildLXJTooltipInfoCatalog()
	{
		TArray<FLXJTooltipInfoDef> Rows;
		UDataTable* Table = LXJGetLXJTooltipInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJTooltipInfoRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTooltipInfoRow* Row = Table->FindRow<FLXJTooltipInfoRow>(
				Pair.Key, TEXT("LXJTooltipInfos.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeLXJTooltipInfoDef(*Row));
			}
		}
		Rows.Sort([](const FLXJTooltipInfoDef& A, const FLXJTooltipInfoDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJTooltipInfoDef>& LXJTooltipInfos::All()
{
	static const TArray<FLXJTooltipInfoDef> Catalog = LXJBuildLXJTooltipInfoCatalog();
	return Catalog;
}

const FLXJTooltipInfoDef* LXJTooltipInfos::FindByEntryIndex(int32 EntryIndex)
{
	for (const FLXJTooltipInfoDef& Def : All())
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}


const FLXJTooltipInfoDef* LXJTooltipInfos::FindByMsgId(int32 MsgId)
{
	for (const FLXJTooltipInfoDef& Def : All())
	{
		if (Def.MsgId == MsgId)
		{
			return &Def;
		}
	}
	return nullptr;
}
