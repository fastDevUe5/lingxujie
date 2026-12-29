#include "LXJChxList.h"

#include "Engine/DataTable.h"
#include "LXJChxListTable.h"

namespace
{
	// Official UDataTable assets imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/ItemChxList.bin and NpcChxList.bin (LXJ-649).
	const TCHAR* const GLXJChxListTablePaths[] = {
		TEXT("/Game/Data/DT_ItemChxList.DT_ItemChxList"),
		TEXT("/Game/Data/DT_NpcChxList.DT_NpcChxList"),
	};

	int32 LXJToChxListKindIndex(ELXJChxListKind Kind)
	{
		switch (Kind)
		{
		case ELXJChxListKind::Item:
			return 0;
		case ELXJChxListKind::Npc:
			return 1;
		default:
			break;
		}
		return INDEX_NONE;
	}

	UDataTable* LXJGetChxListTable(ELXJChxListKind Kind)
	{
		const int32 KindIndex = LXJToChxListKindIndex(Kind);
		if (KindIndex == INDEX_NONE)
		{
			return nullptr;
		}
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTables[UE_ARRAY_COUNT(GLXJChxListTablePaths)];
		if (!CachedTables[KindIndex].IsValid())
		{
			CachedTables[KindIndex] = LoadObject<UDataTable>(nullptr, GLXJChxListTablePaths[KindIndex]);
			if (!CachedTables[KindIndex].IsValid())
			{
				static bool bMissingReported[UE_ARRAY_COUNT(GLXJChxListTablePaths)] = {};
				if (!bMissingReported[KindIndex])
				{
					bMissingReported[KindIndex] = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ChxListTable: %s is missing; the chx filename list catalog stays empty until the table is imported"),
						GLXJChxListTablePaths[KindIndex]);
				}
			}
		}
		return CachedTables[KindIndex].Get();
	}

	FLXJChxListDef LXJMakeChxListDef(const FLXJChxListRow& Row)
	{
		FLXJChxListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.FileName = Row.FileName;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJChxListDef> LXJBuildChxListCatalog(ELXJChxListKind Kind)
	{
		TArray<FLXJChxListDef> Rows;
		UDataTable* Table = LXJGetChxListTable(Kind);
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJChxListRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJChxListRow* Row = Table->FindRow<FLXJChxListRow>(
				Pair.Key, TEXT("LXJChxLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeChxListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJChxListDef& A, const FLXJChxListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}

	const TArray<FLXJChxListDef>& LXJGetChxListCatalog(ELXJChxListKind Kind)
	{
		static const TArray<FLXJChxListDef> Catalogs[] = {
			LXJBuildChxListCatalog(ELXJChxListKind::Item),
			LXJBuildChxListCatalog(ELXJChxListKind::Npc),
		};
		const int32 KindIndex = LXJToChxListKindIndex(Kind);
		if (KindIndex == INDEX_NONE || KindIndex >= UE_ARRAY_COUNT(Catalogs))
		{
			static const TArray<FLXJChxListDef> Empty;
			return Empty;
		}
		return Catalogs[KindIndex];
	}
}

const TArray<FLXJChxListDef>& LXJChxLists::All(ELXJChxListKind Kind)
{
	return LXJGetChxListCatalog(Kind);
}

const FLXJChxListDef* LXJChxLists::FindByIndex(ELXJChxListKind Kind, int32 EntryIndex)
{
	for (const FLXJChxListDef& Def : LXJGetChxListCatalog(Kind))
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
