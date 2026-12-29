#include "LXJDefaultMotion.h"

#include "Engine/DataTable.h"
#include "LXJDefaultMotionTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/default.bin (LXJ-655).
	const TCHAR* const GLXJDefaultMotionTablePath =
		TEXT("/Game/Data/DT_DefaultMotion.DT_DefaultMotion");

	UDataTable* LXJGetDefaultMotionTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJDefaultMotionTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] DefaultMotionTable: %s is missing; the DefaultMotion catalog stays empty until the table is imported"),
						GLXJDefaultMotionTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJDefaultMotionDef LXJMakeDefaultMotionDef(const FLXJDefaultMotionRow& Row)
	{
		FLXJDefaultMotionDef Def;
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
	TArray<FLXJDefaultMotionDef> LXJBuildDefaultMotionCatalog()
	{
		TArray<FLXJDefaultMotionDef> Rows;
		UDataTable* Table = LXJGetDefaultMotionTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJDefaultMotionRow>. The row map order is not stable, so the catalog is sorted by
		// Group to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJDefaultMotionRow* Row = Table->FindRow<FLXJDefaultMotionRow>(
				Pair.Key, TEXT("LXJDefaultMotions.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeDefaultMotionDef(*Row));
			}
		}
		Rows.Sort([](const FLXJDefaultMotionDef& A, const FLXJDefaultMotionDef& B)
		{
			return A.Group.Compare(B.Group, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}
}

const TArray<FLXJDefaultMotionDef>& LXJDefaultMotions::All()
{
	static const TArray<FLXJDefaultMotionDef> Catalog = LXJBuildDefaultMotionCatalog();
	return Catalog;
}

const FLXJDefaultMotionDef* LXJDefaultMotions::FindByGroup(const FString& Group)
{
	for (const FLXJDefaultMotionDef& Def : All())
	{
		if (Def.Group.Equals(Group, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
