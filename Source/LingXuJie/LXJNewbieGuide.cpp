#include "LXJNewbieGuide.h"

#include "Engine/DataTable.h"
#include "LXJNewbieGuideTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/QuestScript/NewbieGuide.bin (LXJ-656).
	const TCHAR* const GLXJNewbieGuideTablePath =
		TEXT("/Game/Data/DT_NewbieGuide.DT_NewbieGuide");

	UDataTable* LXJGetLXJNewbieGuideTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJNewbieGuideTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] NewbieGuideTable: %s is missing; the NewbieGuide catalog stays empty until the table is imported"),
						GLXJNewbieGuideTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJNewbieGuideDef LXJMakeLXJNewbieGuideDef(const FLXJNewbieGuideRow& Row)
	{
		FLXJNewbieGuideDef Def;
		Def.EntryId = Row.EntryId;
		Def.SourceLine = Row.SourceLine;
		Def.Command = Row.Command;
		Def.ArgCount = Row.ArgCount;
		Def.Value1 = Row.Value1;
		Def.Value2 = Row.Value2;
		Def.Section = Row.Section;
		Def.Comment = Row.Comment;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJNewbieGuideDef> LXJBuildLXJNewbieGuideCatalog()
	{
		TArray<FLXJNewbieGuideDef> Rows;
		UDataTable* Table = LXJGetLXJNewbieGuideTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJNewbieGuideRow>. The row map order is not stable, so the catalog is sorted by
		// EntryId to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJNewbieGuideRow* Row = Table->FindRow<FLXJNewbieGuideRow>(
				Pair.Key, TEXT("LXJNewbieGuides.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeLXJNewbieGuideDef(*Row));
			}
		}
		Rows.Sort([](const FLXJNewbieGuideDef& A, const FLXJNewbieGuideDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}
}

const TArray<FLXJNewbieGuideDef>& LXJNewbieGuides::All()
{
	static const TArray<FLXJNewbieGuideDef> Catalog = LXJBuildLXJNewbieGuideCatalog();
	return Catalog;
}

const FLXJNewbieGuideDef* LXJNewbieGuides::FindByEntryId(int32 EntryId)
{
	for (const FLXJNewbieGuideDef& Def : All())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
