#include "LXJUserCommandList.h"

#include "Engine/DataTable.h"
#include "LXJUserCommandListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/UserCommandList.bin (LXJ-652).
	const TCHAR* const GLXJUserCommandListTablePath =
		TEXT("/Game/Data/DT_UserCommandList.DT_UserCommandList");

	UDataTable* LXJGetUserCommandListTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJUserCommandListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] UserCommandListTable: %s is missing; the user command list catalog stays empty until the table is imported"),
						GLXJUserCommandListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJUserCommandListDef LXJMakeUserCommandListDef(const FLXJUserCommandListRow& Row)
	{
		FLXJUserCommandListDef Def;
		Def.ActionNumber = Row.ActionNumber;
		Def.UserAction = Row.UserAction;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJUserCommandListDef> LXJBuildUserCommandListCatalog()
	{
		TArray<FLXJUserCommandListDef> Rows;
		UDataTable* Table = LXJGetUserCommandListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJUserCommandListRow>. The row map order is not stable, so the catalog
		// is sorted by ActionNumber to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJUserCommandListRow* Row = Table->FindRow<FLXJUserCommandListRow>(
				Pair.Key, TEXT("LXJUserCommandLists.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeUserCommandListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJUserCommandListDef& A, const FLXJUserCommandListDef& B)
		{
			return A.ActionNumber < B.ActionNumber;
		});
		return Rows;
	}
}

const TArray<FLXJUserCommandListDef>& LXJUserCommandLists::All()
{
	static const TArray<FLXJUserCommandListDef> Catalog = LXJBuildUserCommandListCatalog();
	return Catalog;
}

const FLXJUserCommandListDef* LXJUserCommandLists::FindByActionNumber(int32 ActionNumber)
{
	for (const FLXJUserCommandListDef& Def : All())
	{
		if (Def.ActionNumber == ActionNumber)
		{
			return &Def;
		}
	}
	return nullptr;
}
