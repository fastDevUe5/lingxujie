#include "LXJShadowGhostMotion.h"

#include "Engine/DataTable.h"
#include "LXJShadowGhostMotionTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/shadowGhost.bin (LXJ-655).
	const TCHAR* const GLXJShadowGhostMotionTablePath =
		TEXT("/Game/Data/DT_ShadowGhostMotion.DT_ShadowGhostMotion");

	UDataTable* LXJGetShadowGhostMotionTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJShadowGhostMotionTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ShadowGhostMotionTable: %s is missing; the ShadowGhostMotion catalog stays empty until the table is imported"),
						GLXJShadowGhostMotionTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJShadowGhostMotionDef LXJMakeShadowGhostMotionDef(const FLXJShadowGhostMotionRow& Row)
	{
		FLXJShadowGhostMotionDef Def;
		Def.Group = Row.Group;
		Def.MotionId = Row.MotionId;
		Def.GroupIndex = Row.GroupIndex;
		Def.GroupCount = Row.GroupCount;
		Def.MotionCount = Row.MotionCount;
		Def.MotionIds = Row.MotionIds;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJShadowGhostMotionDef> LXJBuildShadowGhostMotionCatalog()
	{
		TArray<FLXJShadowGhostMotionDef> Rows;
		UDataTable* Table = LXJGetShadowGhostMotionTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJShadowGhostMotionRow>. The row map order is not stable, so the catalog is sorted by
		// Group to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJShadowGhostMotionRow* Row = Table->FindRow<FLXJShadowGhostMotionRow>(
				Pair.Key, TEXT("LXJShadowGhostMotions.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeShadowGhostMotionDef(*Row));
			}
		}
		Rows.Sort([](const FLXJShadowGhostMotionDef& A, const FLXJShadowGhostMotionDef& B)
		{
			return A.Group.Compare(B.Group, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}
}

const TArray<FLXJShadowGhostMotionDef>& LXJShadowGhostMotions::All()
{
	static const TArray<FLXJShadowGhostMotionDef> Catalog = LXJBuildShadowGhostMotionCatalog();
	return Catalog;
}

const FLXJShadowGhostMotionDef* LXJShadowGhostMotions::FindByGroup(const FString& Group)
{
	for (const FLXJShadowGhostMotionDef& Def : All())
	{
		if (Def.Group.Equals(Group, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
