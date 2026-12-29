#include "LXJServerList.h"

#include "Engine/DataTable.h"
#include "LXJServerListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Ini/ServerList.bin (LXJ-662).
	const TCHAR* const GLXJServerListTablePath =
		TEXT("/Game/Data/DT_ServerList.DT_ServerList");

	UDataTable* LXJGetLXJServerListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJServerListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ServerListTable: %s is missing; the ServerList catalog stays empty until the table is imported"),
						GLXJServerListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJServerListDef> LXJBuildLXJServerListCatalog()
	{
		TArray<FLXJServerListDef> Rows;
		UDataTable* Table = LXJGetLXJServerListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJServerListRow>. The row map order is not stable, so the catalog is sorted by
		// EntryIndex to give All() the deterministic source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJServerListRow* Row = Table->FindRow<FLXJServerListRow>(
				Pair.Key, TEXT("LXJServerLists.All"), false);
			if (Row)
			{
				FLXJServerListDef Def;
				Def.Name = Pair.Key.ToString();
				Def.EntryIndex = Row->EntryIndex;
				Def.ServerNo = Row->ServerNo;
				Def.Enter = Row->Enter;
				Def.DistributeIP = Row->DistributeIP;
				Def.DistributePort = Row->DistributePort;
				Def.ServerName = Row->ServerName;
				Rows.Add(Def);
			}
		}
		Rows.Sort([](const FLXJServerListDef& A, const FLXJServerListDef& B)
		{
			return A.EntryIndex < B.EntryIndex;
		});
		return Rows;
	}
}

const TArray<FLXJServerListDef>& LXJServerLists::All()
{
	static const TArray<FLXJServerListDef> Catalog = LXJBuildLXJServerListCatalog();
	return Catalog;
}

const FLXJServerListDef* LXJServerLists::FindByServerNo(int32 ServerNo)
{
	for (const FLXJServerListDef& Def : LXJServerLists::All())
	{
		if (Def.ServerNo == ServerNo)
		{
			return &Def;
		}
	}
	return nullptr;
}
