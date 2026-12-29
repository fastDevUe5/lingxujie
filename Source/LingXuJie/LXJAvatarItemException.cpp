#include "LXJAvatarItemException.h"

#include "Engine/DataTable.h"
#include "LXJAvatarItemExceptionTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/AvatarItemException.bin (LXJ-650).
	const TCHAR* const GLXJAvatarItemExceptionTablePath =
		TEXT("/Game/Data/DT_AvatarItemException.DT_AvatarItemException");

	UDataTable* LXJGetAvatarItemExceptionTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJAvatarItemExceptionTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] AvatarItemExceptionTable: %s is missing; the avatar item exception catalog stays empty until the table is imported"),
						GLXJAvatarItemExceptionTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJAvatarItemExceptionDef LXJMakeAvatarItemExceptionDef(
		const FLXJAvatarItemExceptionRow& Row)
	{
		FLXJAvatarItemExceptionDef Def;
		Def.ItemIndex = Row.ItemIndex;
		Def.Kind = Row.Kind;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJAvatarItemExceptionDef> LXJBuildAvatarItemExceptionCatalog()
	{
		TArray<FLXJAvatarItemExceptionDef> Rows;
		UDataTable* Table = LXJGetAvatarItemExceptionTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJAvatarItemExceptionRow>. The row map order is not stable, so the catalog
		// is sorted by ItemIndex to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJAvatarItemExceptionRow* Row = Table->FindRow<FLXJAvatarItemExceptionRow>(
				Pair.Key, TEXT("LXJAvatarItemExceptions.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeAvatarItemExceptionDef(*Row));
			}
		}
		Rows.Sort([](const FLXJAvatarItemExceptionDef& A, const FLXJAvatarItemExceptionDef& B)
		{
			return A.ItemIndex < B.ItemIndex;
		});
		return Rows;
	}
}

const TArray<FLXJAvatarItemExceptionDef>& LXJAvatarItemExceptions::All()
{
	static const TArray<FLXJAvatarItemExceptionDef> Catalog =
		LXJBuildAvatarItemExceptionCatalog();
	return Catalog;
}

const FLXJAvatarItemExceptionDef* LXJAvatarItemExceptions::FindByItemIndex(int32 ItemIndex)
{
	for (const FLXJAvatarItemExceptionDef& Def : All())
	{
		if (Def.ItemIndex == ItemIndex)
		{
			return &Def;
		}
	}
	return nullptr;
}
