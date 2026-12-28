#include "LXJAutoHuntingInfo.h"

#include "Engine/DataTable.h"
#include "LXJAutoHuntingInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/AutoHuntingInfo.bin (LXJ-641). Rows are keyed by Kind + '_' + SkillIdx.
	const TCHAR* const GAutoHuntingInfoTablePath =
		TEXT("/Game/Data/DT_AutoHuntingInfo.DT_AutoHuntingInfo");

	UDataTable* GetAutoHuntingInfoTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTacticStartInfoTable in LXJTacticStartInfo.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GAutoHuntingInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] AutoHuntingInfoTable: %s is missing; the auto hunting info catalog stays empty until the table is imported"),
						GAutoHuntingInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJAutoHuntingInfoDef MakeAutoHuntingInfoDef(const FName RowName,
		const FLXJAutoHuntingInfoRow& Row)
	{
		FLXJAutoHuntingInfoDef Def;
		Def.RowName = RowName.ToString();
		Def.Kind = Row.Kind;
		Def.SkillIdx = Row.SkillIdx;
		Def.JinSkillIdx = Row.JinSkillIdx;
		Def.SelfTarget = Row.SelfTarget;
		Def.DisplayName = Row.DisplayName;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// table readers (LXJItems.cpp ... LXJTitanList.cpp), whose anonymous-namespace helpers
	// would collide.
	TArray<FLXJAutoHuntingInfoDef> BuildAutoHuntingInfoCatalog()
	{
		TArray<FLXJAutoHuntingInfoDef> Rows;
		UDataTable* Table = GetAutoHuntingInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJAutoHuntingInfoRow> so the row struct is checked
		// by the engine. The row map order is not stable, so the catalog is sorted (HEALING
		// before BUFF, then SkillIdx ascending) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJAutoHuntingInfoRow* Row = Table->FindRow<FLXJAutoHuntingInfoRow>(
				Pair.Key, TEXT("LXJAutoHuntingInfos.All"), false);
			if (Row)
			{
				Rows.Add(MakeAutoHuntingInfoDef(Pair.Key, *Row));
			}
		}
		Rows.Sort([](const FLXJAutoHuntingInfoDef& A, const FLXJAutoHuntingInfoDef& B)
		{
			const bool bAIsBuff = A.Kind == TEXT("BUFF_SKILL");
			const bool bBIsBuff = B.Kind == TEXT("BUFF_SKILL");
			if (bAIsBuff != bBIsBuff)
			{
				return !bAIsBuff;
			}
			if (A.SkillIdx != B.SkillIdx)
			{
				return A.SkillIdx < B.SkillIdx;
			}
			// Same SkillIdx twice (HEALING_SKILL_900 / BUFF_SKILL_900) is separated by Kind above;
			// the remaining tie is only for completeness.
			return A.RowName.Compare(B.RowName, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}

	/** All 18 active client rows: HEALING first, then BUFF by ascending SkillIdx. */
	const TArray<FLXJAutoHuntingInfoDef>& AutoHuntingInfoCatalog()
	{
		static const TArray<FLXJAutoHuntingInfoDef> Rows = BuildAutoHuntingInfoCatalog();
		return Rows;
	}
}

const TArray<FLXJAutoHuntingInfoDef>& LXJAutoHuntingInfos::All()
{
	return AutoHuntingInfoCatalog();
}

const FLXJAutoHuntingInfoDef* LXJAutoHuntingInfos::FindByRowName(const FString& RowName)
{
	for (const FLXJAutoHuntingInfoDef& Def : AutoHuntingInfoCatalog())
	{
		// FString == is case-insensitive by default and UDataTable row names are FNames (also
		// case-insensitive); use explicit case-sensitive equality so the API keeps the literal
		// row-name contract (lesson L176 / LXJ-632).
		if (Def.RowName.Equals(RowName, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
