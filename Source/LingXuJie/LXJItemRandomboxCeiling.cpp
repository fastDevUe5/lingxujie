#include "LXJItemRandomboxCeiling.h"

#include "Engine/DataTable.h"
#include "LXJItemRandomboxCeilingTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/ItemRandomboxCeiling.bin (LXJ-654).
	const TCHAR* const GLXJItemRandomboxCeilingTablePath =
		TEXT("/Game/Data/DT_ItemRandomboxCeiling.DT_ItemRandomboxCeiling");

	UDataTable* LXJGetItemRandomboxCeilingTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJItemRandomboxCeilingTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemRandomboxCeilingTable: %s is missing; the ItemRandomboxCeiling catalog stays empty until the table is imported"),
						GLXJItemRandomboxCeilingTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJItemRandomboxCeilingDef LXJMakeItemRandomboxCeilingDef(const FLXJItemRandomboxCeilingRow& Row)
	{
		FLXJItemRandomboxCeilingDef Def;
		Def.LineNumber = Row.LineNumber;
		Def.Directive = Row.Directive;
		Def.Arg1 = Row.Arg1;
		Def.Arg2 = Row.Arg2;
		Def.Arg3 = Row.Arg3;
		Def.Arg4 = Row.Arg4;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJItemRandomboxCeilingDef> LXJBuildItemRandomboxCeilingCatalog()
	{
		TArray<FLXJItemRandomboxCeilingDef> Rows;
		UDataTable* Table = LXJGetItemRandomboxCeilingTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJItemRandomboxCeilingRow>. The row map order is not stable, so the catalog is sorted by
		// LineNumber to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJItemRandomboxCeilingRow* Row = Table->FindRow<FLXJItemRandomboxCeilingRow>(
				Pair.Key, TEXT("LXJItemRandomboxCeilings.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeItemRandomboxCeilingDef(*Row));
			}
		}
		Rows.Sort([](const FLXJItemRandomboxCeilingDef& A, const FLXJItemRandomboxCeilingDef& B)
		{
			return A.LineNumber < B.LineNumber;
		});
		return Rows;
	}
}

const TArray<FLXJItemRandomboxCeilingDef>& LXJItemRandomboxCeilings::All()
{
	static const TArray<FLXJItemRandomboxCeilingDef> Catalog = LXJBuildItemRandomboxCeilingCatalog();
	return Catalog;
}

const FLXJItemRandomboxCeilingDef* LXJItemRandomboxCeilings::FindByLineNumber(int32 LineNumber)
{
	for (const FLXJItemRandomboxCeilingDef& Def : All())
	{
		if (Def.LineNumber == LineNumber)
		{
			return &Def;
		}
	}
	return nullptr;
}
