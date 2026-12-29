#include "LXJGameDesc.h"

#include "Engine/DataTable.h"
#include "LXJGameDescTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Ini/GameDesc.bin (LXJ-662).
	const TCHAR* const GLXJGameDescTablePath =
		TEXT("/Game/Data/DT_GameDesc.DT_GameDesc");

	UDataTable* LXJGetLXJGameDescTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJGameDescTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] GameDescTable: %s is missing; the GameDesc catalog stays empty until the table is imported"),
						GLXJGameDescTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJGameDescDef> LXJBuildLXJGameDescCatalog()
	{
		TArray<FLXJGameDescDef> Rows;
		UDataTable* Table = LXJGetLXJGameDescTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJGameDescRow>. The row map order is not stable, so the catalog is sorted by
		// Name to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJGameDescRow* Row = Table->FindRow<FLXJGameDescRow>(
				Pair.Key, TEXT("LXJGameDescs.All"), false);
			if (Row)
			{
				FLXJGameDescDef Def;
				Def.Name = Pair.Key.ToString();
				Def.Directive = Row->Directive;
				Def.ValueType = Row->ValueType;
				Def.TextValue = Row->TextValue;
				Def.IntValue = Row->IntValue;
				Def.FloatValue = Row->FloatValue;
				Def.FloatValue2 = Row->FloatValue2;
				Rows.Add(Def);
			}
		}
		Rows.Sort([](const FLXJGameDescDef& A, const FLXJGameDescDef& B)
		{
			return A.Name.Compare(B.Name, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}
}

const TArray<FLXJGameDescDef>& LXJGameDescs::All()
{
	static const TArray<FLXJGameDescDef> Catalog = LXJBuildLXJGameDescCatalog();
	return Catalog;
}

const FLXJGameDescDef* LXJGameDescs::FindByName(const FString& Name)
{
	for (const FLXJGameDescDef& Def : LXJGameDescs::All())
	{
		if (Def.Name.Equals(Name, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
