#include "LXJCharMakeList.h"

#include "Engine/DataTable.h"
#include "LXJCharMakeListTable.h"

namespace
{
	// Official UDataTable assets imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/FaceList_M.bin, FaceList_W.bin, HairList_M.bin and HairList_W.bin
	// (LXJ-648).
	const TCHAR* const GCharMakeListTablePaths[] = {
		TEXT("/Game/Data/DT_FaceListM.DT_FaceListM"),
		TEXT("/Game/Data/DT_FaceListW.DT_FaceListW"),
		TEXT("/Game/Data/DT_HairListM.DT_HairListM"),
		TEXT("/Game/Data/DT_HairListW.DT_HairListW"),
	};

	int32 ToCharMakeListKindIndex(ELXJCharMakeListKind Kind)
	{
		switch (Kind)
		{
		case ELXJCharMakeListKind::FaceMale:
			return 0;
		case ELXJCharMakeListKind::FaceFemale:
			return 1;
		case ELXJCharMakeListKind::HairMale:
			return 2;
		case ELXJCharMakeListKind::HairFemale:
			return 3;
		default:
			break;
		}
		return INDEX_NONE;
	}

	UDataTable* GetCharMakeListTable(ELXJCharMakeListKind Kind)
	{
		const int32 KindIndex = ToCharMakeListKindIndex(Kind);
		if (KindIndex == INDEX_NONE)
		{
			return nullptr;
		}
		// Same shape as GetModListTable in LXJModList.cpp: a weak cache only avoids repeating
		// the object lookup; a collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTables[UE_ARRAY_COUNT(GCharMakeListTablePaths)];
		if (!CachedTables[KindIndex].IsValid())
		{
			CachedTables[KindIndex] = LoadObject<UDataTable>(nullptr, GCharMakeListTablePaths[KindIndex]);
			if (!CachedTables[KindIndex].IsValid())
			{
				static bool bMissingReported[UE_ARRAY_COUNT(GCharMakeListTablePaths)] = {};
				if (!bMissingReported[KindIndex])
				{
					bMissingReported[KindIndex] = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] CharMakeListTable: %s is missing; the model list catalog stays empty until the table is imported"),
						GCharMakeListTablePaths[KindIndex]);
				}
			}
		}
		return CachedTables[KindIndex].Get();
	}

	FLXJCharMakeListDef MakeCharMakeListDef(const FLXJCharMakeListRow& Row)
	{
		FLXJCharMakeListDef Def;
		Def.EntryIndex = Row.EntryIndex;
		Def.ModFile = Row.ModFile;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJCharMakeListDef> BuildCharMakeListCatalog(ELXJCharMakeListKind Kind)
	{
		TArray<FLXJCharMakeListDef> Rows;
		UDataTable* Table = GetCharMakeListTable(Kind);
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJCharMakeListRow>. The row map order is not stable, so the catalog is
		// sorted by EntryIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJCharMakeListRow* Row = Table->FindRow<FLXJCharMakeListRow>(
				Pair.Key, TEXT("LXJCharMakeLists.All"), false);
			if (Row)
			{
				Rows.Add(MakeCharMakeListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJCharMakeListDef& A, const FLXJCharMakeListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}

	const TArray<FLXJCharMakeListDef>& GetCharMakeListCatalog(ELXJCharMakeListKind Kind)
	{
		static const TArray<FLXJCharMakeListDef> Catalogs[] = {
			BuildCharMakeListCatalog(ELXJCharMakeListKind::FaceMale),
			BuildCharMakeListCatalog(ELXJCharMakeListKind::FaceFemale),
			BuildCharMakeListCatalog(ELXJCharMakeListKind::HairMale),
			BuildCharMakeListCatalog(ELXJCharMakeListKind::HairFemale),
		};
		const int32 KindIndex = ToCharMakeListKindIndex(Kind);
		if (KindIndex == INDEX_NONE || KindIndex >= UE_ARRAY_COUNT(Catalogs))
		{
			static const TArray<FLXJCharMakeListDef> Empty;
			return Empty;
		}
		return Catalogs[KindIndex];
	}
}

const TArray<FLXJCharMakeListDef>& LXJCharMakeLists::All(ELXJCharMakeListKind Kind)
{
	return GetCharMakeListCatalog(Kind);
}

const FLXJCharMakeListDef* LXJCharMakeLists::FindByIndex(ELXJCharMakeListKind Kind, int32 EntryIndex)
{
	for (const FLXJCharMakeListDef& Def : GetCharMakeListCatalog(Kind))
	{
		if (Def.EntryIndex == EntryIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
