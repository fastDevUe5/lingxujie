#include "LXJHideItemLock.h"

#include "Engine/DataTable.h"
#include "LXJHideItemLockTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/hideitemlock.bin (LXJ-653).
	const TCHAR* const GLXJHideItemLockTablePath =
		TEXT("/Game/Data/DT_HideItemLock.DT_HideItemLock");

	UDataTable* LXJGetHideItemLockTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJHideItemLockTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] HideItemLockTable: %s is missing; the hideitemlock catalog stays empty until the table is imported"),
						GLXJHideItemLockTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJHideItemLockDef LXJMakeHideItemLockDef(const FLXJHideItemLockRow& Row)
	{
		FLXJHideItemLockDef Def;
		Def.ItemId = Row.ItemId;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJHideItemLockDef> LXJBuildHideItemLockCatalog()
	{
		TArray<FLXJHideItemLockDef> Rows;
		UDataTable* Table = LXJGetHideItemLockTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJHideItemLockRow>. The row map order is not stable, so the catalog
		// is sorted by ItemId to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJHideItemLockRow* Row = Table->FindRow<FLXJHideItemLockRow>(
				Pair.Key, TEXT("LXJHideItemLocks.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeHideItemLockDef(*Row));
			}
		}
		Rows.Sort([](const FLXJHideItemLockDef& A, const FLXJHideItemLockDef& B)
		{
			return A.ItemId < B.ItemId;
		});
		return Rows;
	}
}

const TArray<FLXJHideItemLockDef>& LXJHideItemLocks::All()
{
	static const TArray<FLXJHideItemLockDef> Catalog = LXJBuildHideItemLockCatalog();
	return Catalog;
}

const FLXJHideItemLockDef* LXJHideItemLocks::FindByItemId(int32 ItemId)
{
	for (const FLXJHideItemLockDef& Def : All())
	{
		if (Def.ItemId == ItemId)
		{
			return &Def;
		}
	}
	return nullptr;
}
