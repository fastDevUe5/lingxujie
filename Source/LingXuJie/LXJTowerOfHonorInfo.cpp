#include "LXJTowerOfHonorInfo.h"

#include "Engine/DataTable.h"
#include "LXJTowerOfHonorInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/TowerOfHonorInfo.bin (LXJ-642).
	const TCHAR* const GTowerOfHonorInfoTablePath =
		TEXT("/Game/Data/DT_TowerOfHonorInfo.DT_TowerOfHonorInfo");

	UDataTable* GetTowerOfHonorInfoTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetAutoHuntingInfoTable in LXJAutoHuntingInfo.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GTowerOfHonorInfoTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] TowerOfHonorInfoTable: %s is missing; the tower of honor info catalog stays empty until the table is imported"),
						GTowerOfHonorInfoTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJTowerOfHonorInfoDef MakeTowerOfHonorInfoDef(const FName RowName,
		const FLXJTowerOfHonorInfoRow& Row)
	{
		FLXJTowerOfHonorInfoDef Def;
		Def.RowName = RowName.ToString();
		Def.Section = Row.Section;
		Def.FloorMax = Row.FloorMax;
		Def.PlayerMaxPerFloor = Row.PlayerMaxPerFloor;
		Def.PrepMinutes = Row.PrepMinutes;
		Def.BattleMinutes = Row.BattleMinutes;
		Def.ResultMinutes = Row.ResultMinutes;
		Def.EarlyEndMinutes = Row.EarlyEndMinutes;
		Def.StartDay = Row.StartDay;
		Def.StartHour = Row.StartHour;
		Def.StartMinute = Row.StartMinute;
		Def.GroupNo = Row.GroupNo;
		Def.MapNo = Row.MapNo;
		Def.EntryMapMoveNo = Row.EntryMapMoveNo;
		Def.Floor1 = Row.Floor1;
		Def.Floor2 = Row.Floor2;
		Def.Floor3 = Row.Floor3;
		Def.Floor4 = Row.Floor4;
		Def.Floor5 = Row.Floor5;
		Def.Floor6 = Row.Floor6;
		Def.Floor7 = Row.Floor7;
		Def.Floor8 = Row.Floor8;
		Def.Floor9 = Row.Floor9;
		Def.Floor10 = Row.Floor10;
		Def.Floor11 = Row.Floor11;
		Def.Floor12 = Row.Floor12;
		Def.Floor13 = Row.Floor13;
		Def.Floor14 = Row.Floor14;
		Def.Floor15 = Row.Floor15;
		Def.Floor16 = Row.Floor16;
		Def.Floor17 = Row.Floor17;
		Def.Floor18 = Row.Floor18;
		Def.Floor19 = Row.Floor19;
		Def.Floor20 = Row.Floor20;
		Def.RevivalX = Row.RevivalX;
		Def.RevivalZ = Row.RevivalZ;
		Def.Floor = Row.Floor;
		Def.KeyRewardItemId = Row.KeyRewardItemId;
		Def.KeyRewardItemCount = Row.KeyRewardItemCount;
		Def.KillRewardItemId = Row.KillRewardItemId;
		Def.KillRewardItemCount = Row.KillRewardItemCount;
		Def.JoinRewardItemId = Row.JoinRewardItemId;
		Def.JoinRewardItemCount = Row.JoinRewardItemCount;
		Def.Rank1ItemId = Row.Rank1ItemId;
		Def.Rank1Count = Row.Rank1Count;
		Def.Rank2ItemId = Row.Rank2ItemId;
		Def.Rank2Count = Row.Rank2Count;
		Def.Rank3ItemId = Row.Rank3ItemId;
		Def.Rank3Count = Row.Rank3Count;
		Def.Rank4ItemId = Row.Rank4ItemId;
		Def.Rank4Count = Row.Rank4Count;
		Def.Rank5ItemId = Row.Rank5ItemId;
		Def.Rank5Count = Row.Rank5Count;
		Def.Rank6ItemId = Row.Rank6ItemId;
		Def.Rank6Count = Row.Rank6Count;
		Def.Rank7ItemId = Row.Rank7ItemId;
		Def.Rank7Count = Row.Rank7Count;
		Def.Rank8ItemId = Row.Rank8ItemId;
		Def.Rank8Count = Row.Rank8Count;
		Def.Rank9ItemId = Row.Rank9ItemId;
		Def.Rank9Count = Row.Rank9Count;
		Def.Rank10ItemId = Row.Rank10ItemId;
		Def.Rank10Count = Row.Rank10Count;
		Def.Rank11ItemId = Row.Rank11ItemId;
		Def.Rank11Count = Row.Rank11Count;
		Def.Rank12ItemId = Row.Rank12ItemId;
		Def.Rank12Count = Row.Rank12Count;
		Def.Rank13ItemId = Row.Rank13ItemId;
		Def.Rank13Count = Row.Rank13Count;
		Def.Rank14ItemId = Row.Rank14ItemId;
		Def.Rank14Count = Row.Rank14Count;
		Def.Rank15ItemId = Row.Rank15ItemId;
		Def.Rank15Count = Row.Rank15Count;
		Def.Rank16ItemId = Row.Rank16ItemId;
		Def.Rank16Count = Row.Rank16Count;
		Def.Rank17ItemId = Row.Rank17ItemId;
		Def.Rank17Count = Row.Rank17Count;
		Def.Rank18ItemId = Row.Rank18ItemId;
		Def.Rank18Count = Row.Rank18Count;
		Def.Rank19ItemId = Row.Rank19ItemId;
		Def.Rank19Count = Row.Rank19Count;
		Def.Rank20ItemId = Row.Rank20ItemId;
		Def.Rank20Count = Row.Rank20Count;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// table readers (LXJItems.cpp ... LXJAutoHuntingInfo.cpp), whose anonymous-namespace helpers
	// would collide.
	int32 TowerOfHonorInfoSectionRank(const FString& Section)
	{
		static const TCHAR* const Names[] = {
			TEXT("FLOOR_MAX"), TEXT("PLAYER_MAX_PER_FLOOR"), TEXT("TIMES"), TEXT("START_TIME"),
			TEXT("GROUP"), TEXT("REVIVAL_POINT"), TEXT("RESULT_REWARD"), TEXT("RANKING_REWARD") };
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(Names); ++Index)
		{
			if (Section.Equals(Names[Index], ESearchCase::CaseSensitive))
			{
				return Index;
			}
		}
		return UE_ARRAY_COUNT(Names);
	}

	int32 TowerOfHonorInfoRowNumber(const FString& RowName)
	{
		int32 Index = INDEX_NONE;
		if (RowName.FindLastChar(TEXT('_'), Index))
		{
			return FCString::Atoi(*RowName.Mid(Index + 1));
		}
		return 0;
	}

	TArray<FLXJTowerOfHonorInfoDef> BuildTowerOfHonorInfoCatalog()
	{
		TArray<FLXJTowerOfHonorInfoDef> Rows;
		UDataTable* Table = GetTowerOfHonorInfoTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h);
		// each row is read through FindRow<FLXJTowerOfHonorInfoRow> so the row struct is checked
		// by the engine. The row map order is not stable, so the catalog is sorted by directive
		// order and then by the numeric suffix of the row name to give All() a deterministic
		// source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJTowerOfHonorInfoRow* Row = Table->FindRow<FLXJTowerOfHonorInfoRow>(
				Pair.Key, TEXT("LXJTowerOfHonorInfos.All"), false);
			if (Row)
			{
				Rows.Add(MakeTowerOfHonorInfoDef(Pair.Key, *Row));
			}
		}
		Rows.Sort([](const FLXJTowerOfHonorInfoDef& A, const FLXJTowerOfHonorInfoDef& B)
		{
			const int32 RankA = TowerOfHonorInfoSectionRank(A.Section);
			const int32 RankB = TowerOfHonorInfoSectionRank(B.Section);
			if (RankA != RankB)
			{
				return RankA < RankB;
			}
			const int32 NumberA = TowerOfHonorInfoRowNumber(A.RowName);
			const int32 NumberB = TowerOfHonorInfoRowNumber(B.RowName);
			if (NumberA != NumberB)
			{
				return NumberA < NumberB;
			}
			return A.RowName.Compare(B.RowName, ESearchCase::CaseSensitive) < 0;
		});
		return Rows;
	}

	/** All 120 client rows in directive order, each section by numeric row suffix. */
	const TArray<FLXJTowerOfHonorInfoDef>& TowerOfHonorInfoCatalog()
	{
		static const TArray<FLXJTowerOfHonorInfoDef> Rows = BuildTowerOfHonorInfoCatalog();
		return Rows;
	}
}

const TArray<FLXJTowerOfHonorInfoDef>& LXJTowerOfHonorInfos::All()
{
	return TowerOfHonorInfoCatalog();
}

const FLXJTowerOfHonorInfoDef* LXJTowerOfHonorInfos::FindByRowName(const FString& RowName)
{
	for (const FLXJTowerOfHonorInfoDef& Def : TowerOfHonorInfoCatalog())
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
