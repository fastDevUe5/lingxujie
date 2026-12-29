#include "LXJModList.h"

#include "Engine/DataTable.h"
#include "LXJModListTable.h"

namespace
{
	// Official UDataTable assets imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/ModList_M.bin, ModList_W.bin and ModList_T.bin (LXJ-647).
	const TCHAR* const GModListTablePaths[] = {
		TEXT("/Game/Data/DT_ModListM.DT_ModListM"),
		TEXT("/Game/Data/DT_ModListW.DT_ModListW"),
		TEXT("/Game/Data/DT_ModListT.DT_ModListT"),
	};

	int32 ToModListKindIndex(ELXJModListKind Kind)
	{
		switch (Kind)
		{
		case ELXJModListKind::Male:
			return 0;
		case ELXJModListKind::Female:
			return 1;
		case ELXJModListKind::Titan:
			return 2;
		default:
			break;
		}
		return INDEX_NONE;
	}

	UDataTable* GetModListTable(ELXJModListKind Kind)
	{
		const int32 KindIndex = ToModListKindIndex(Kind);
		if (KindIndex == INDEX_NONE)
		{
			return nullptr;
		}
		// Same shape as GetItemMixListTable in LXJItemMixList.cpp: a weak cache only avoids
		// repeating the object lookup; a collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTables[UE_ARRAY_COUNT(GModListTablePaths)];
		if (!CachedTables[KindIndex].IsValid())
		{
			CachedTables[KindIndex] = LoadObject<UDataTable>(nullptr, GModListTablePaths[KindIndex]);
			if (!CachedTables[KindIndex].IsValid())
			{
				static bool bMissingReported[UE_ARRAY_COUNT(GModListTablePaths)] = {};
				if (!bMissingReported[KindIndex])
				{
					bMissingReported[KindIndex] = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ModListTable: %s is missing; the mod list catalog stays empty until the table is imported"),
						GModListTablePaths[KindIndex]);
				}
			}
		}
		return CachedTables[KindIndex].Get();
	}

	FLXJModListDef MakeModListDef(const FLXJModListRow& Row)
	{
		FLXJModListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.ModFile = Row.ModFile;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJModListDef> BuildModListCatalog(ELXJModListKind Kind)
	{
		TArray<FLXJModListDef> Rows;
		UDataTable* Table = GetModListTable(Kind);
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h);
		// each row is read through FindRow<FLXJModListRow> so the row struct is checked by the
		// engine. The row map order is not stable, so the catalog is sorted by EntryIndex to
		// give All() the deterministic source order (ascending).
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJModListRow* Row = Table->FindRow<FLXJModListRow>(
				Pair.Key, TEXT("LXJModLists.All"), false);
			if (Row)
			{
				Rows.Add(MakeModListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJModListDef& A, const FLXJModListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}

	const TArray<FLXJModListDef>& GetModListCatalog(ELXJModListKind Kind)
	{
		static const TArray<FLXJModListDef> Catalogs[] = {
			BuildModListCatalog(ELXJModListKind::Male),
			BuildModListCatalog(ELXJModListKind::Female),
			BuildModListCatalog(ELXJModListKind::Titan),
		};
		const int32 KindIndex = ToModListKindIndex(Kind);
		if (KindIndex == INDEX_NONE || KindIndex >= UE_ARRAY_COUNT(Catalogs))
		{
			static const TArray<FLXJModListDef> Empty;
			return Empty;
		}
		return Catalogs[KindIndex];
	}
}

const TArray<FLXJModListDef>& LXJModLists::All(ELXJModListKind Kind)
{
	return GetModListCatalog(Kind);
}

const FLXJModListDef* LXJModLists::FindByIndex(ELXJModListKind Kind, int32 EntryIndex)
{
	for (const FLXJModListDef& Def : GetModListCatalog(Kind))
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
