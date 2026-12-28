#include "LXJItemRareOptionInfo.h"

#include "Engine/DataTable.h"
#include "LXJItemRareOptionInfoTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Item_RareOptionInfo.bin (LXJ-615). Rows are keyed by the kind without '#'.
	const TCHAR* const GItemRareOptionTablePath = TEXT("/Game/Data/DT_ItemRareOptionInfo.DT_ItemRareOptionInfo");

	// Literal header tokens of the client matrix, in column order. The first Max token is spelled
	// "GENGOL(Max)" in the client header; the CSV column (and UPROPERTY) name is GENGOL_Max.
	const TCHAR* const GItemRareOptionStatTokens[] = {
		TEXT("GENGOL"), TEXT("MINCHUB"), TEXT("CHERYUK"), TEXT("SIMMEK"), TEXT("LIFE"),
		TEXT("NAERYUK"), TEXT("SHIELD"), TEXT("PHYATT"), TEXT("PHYDEF"), TEXT("FIRE_AT"),
		TEXT("EARTH_AT"), TEXT("IRON_AT"), TEXT("WATER_AT"), TEXT("TREE_AT"), TEXT("FIRE_DF"),
		TEXT("EATRH_DF"), TEXT("IRON_DF"), TEXT("WATER_DF"), TEXT("TREE_DF"),
	};

	static const int32 GItemRareOptionStatCount = UE_ARRAY_COUNT(GItemRareOptionStatTokens);
	static const int32 GItemRareOptionValueCount = GItemRareOptionStatCount * 2;

	UDataTable* GetItemRareOptionTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetTitanRuleTable in LXJTitanRule.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GItemRareOptionTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemRareOptionInfoTable: %s is missing; the rare option matrix stays empty until the table is imported"),
						GItemRareOptionTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJItemRareOptionInfoDef MakeItemRareOptionInfoDef(const FLXJItemRareOptionInfoRow& Row)
	{
		FLXJItemRareOptionInfoDef Def;
		Def.Kind = Row.Kind;
		Def.Section = Row.Section;
		Def.Values = {
			Row.GENGOL_Min, Row.GENGOL_Max, Row.MINCHUB_Min, Row.MINCHUB_Max,
			Row.CHERYUK_Min, Row.CHERYUK_Max, Row.SIMMEK_Min, Row.SIMMEK_Max,
			Row.LIFE_Min, Row.LIFE_Max, Row.NAERYUK_Min, Row.NAERYUK_Max,
			Row.SHIELD_Min, Row.SHIELD_Max, Row.PHYATT_Min, Row.PHYATT_Max,
			Row.PHYDEF_Min, Row.PHYDEF_Max, Row.FIRE_AT_Min, Row.FIRE_AT_Max,
			Row.EARTH_AT_Min, Row.EARTH_AT_Max, Row.IRON_AT_Min, Row.IRON_AT_Max,
			Row.WATER_AT_Min, Row.WATER_AT_Max, Row.TREE_AT_Min, Row.TREE_AT_Max,
			Row.FIRE_DF_Min, Row.FIRE_DF_Max, Row.EATRH_DF_Min, Row.EATRH_DF_Max,
			Row.IRON_DF_Min, Row.IRON_DF_Max, Row.WATER_DF_Min, Row.WATER_DF_Max,
			Row.TREE_DF_Min, Row.TREE_DF_Max,
		};
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as LXJItems.cpp /
	// LXJMonsters.cpp / LXJMonsterInMap.cpp / LXJSkills.cpp / LXJPreLoad.cpp / LXJJobSkillList.cpp /
	// LXJTitanRule.cpp, whose anonymous-namespace helpers would collide.
	TArray<FLXJItemRareOptionInfoDef> BuildItemRareOptionInfoCatalog()
	{
		TArray<FLXJItemRareOptionInfoDef> Kinds;
		UDataTable* Table = GetItemRareOptionTable();
		if (!Table)
		{
			return Kinds;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJItemRareOptionInfoRow> so the row struct is checked
		// by the engine. The row map order is not stable, so the catalog is sorted by the literal
		// kind name (#AMGI before #SHOES) to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJItemRareOptionInfoRow* Row = Table->FindRow<FLXJItemRareOptionInfoRow>(
				Pair.Key, TEXT("LXJItemRareOptionInfo.All"), false);
			if (Row && Row->Kind.Len() > 0)
			{
				Kinds.Add(MakeItemRareOptionInfoDef(*Row));
			}
		}
		Kinds.Sort([](const FLXJItemRareOptionInfoDef& A, const FLXJItemRareOptionInfoDef& B)
		{
			return A.Kind < B.Kind;
		});
		return Kinds;
	}

	/** All 14 client kinds, sorted by kind name. Built once, on first use, from DT_ItemRareOptionInfo. */
	const TArray<FLXJItemRareOptionInfoDef>& ItemRareOptionInfoCatalog()
	{
		static const TArray<FLXJItemRareOptionInfoDef> Kinds = BuildItemRareOptionInfoCatalog();
		return Kinds;
	}

	FString NormalizeItemRareOptionKind(const FString& Kind)
	{
		FString Normalized = Kind;
		Normalized.TrimStartAndEndInline();
		while (Normalized.StartsWith(TEXT("#")))
		{
			Normalized.RightChopInline(1);
		}
		return Normalized;
	}
}

const TArray<FString>& LXJItemRareOptionInfo::StatNames()
{
	static const TArray<FString> StatNames = []()
	{
		TArray<FString> Names;
		for (const TCHAR* const Token : GItemRareOptionStatTokens)
		{
			Names.Add(FString(Token));
		}
		return Names;
	}();
	return StatNames;
}

const TArray<FLXJItemRareOptionInfoDef>& LXJItemRareOptionInfo::All()
{
	return ItemRareOptionInfoCatalog();
}

const FLXJItemRareOptionInfoDef* LXJItemRareOptionInfo::FindKind(const FString& Kind)
{
	const FString Wanted = NormalizeItemRareOptionKind(Kind);
	if (Wanted.IsEmpty())
	{
		return nullptr;
	}
	for (const FLXJItemRareOptionInfoDef& Def : ItemRareOptionInfoCatalog())
	{
		if (NormalizeItemRareOptionKind(Def.Kind).Equals(Wanted, ESearchCase::IgnoreCase))
		{
			return &Def;
		}
	}
	return nullptr;
}

bool LXJItemRareOptionInfo::FindStat(const FLXJItemRareOptionInfoDef& Def, const FString& StatName,
	int32& OutMin, int32& OutMax)
{
	if (Def.Values.Num() != GItemRareOptionValueCount)
	{
		return false;
	}
	FString Wanted = StatName;
	Wanted.TrimStartAndEndInline();
	if (Wanted.IsEmpty())
	{
		return false;
	}
	for (int32 Index = 0; Index < GItemRareOptionStatCount; ++Index)
	{
		if (Wanted.Equals(GItemRareOptionStatTokens[Index], ESearchCase::IgnoreCase))
		{
			OutMin = Def.Values[Index * 2];
			OutMax = Def.Values[Index * 2 + 1];
			return true;
		}
	}
	return false;
}

int32 LXJItemRareOptionInfo::GetMin(const FString& Kind, const FString& StatName, int32 DefaultValue)
{
	const FLXJItemRareOptionInfoDef* Def = FindKind(Kind);
	int32 Min = 0;
	int32 Max = 0;
	if (Def && FindStat(*Def, StatName, Min, Max))
	{
		return Min;
	}
	return DefaultValue;
}

int32 LXJItemRareOptionInfo::GetMax(const FString& Kind, const FString& StatName, int32 DefaultValue)
{
	const FLXJItemRareOptionInfoDef* Def = FindKind(Kind);
	int32 Min = 0;
	int32 Max = 0;
	if (Def && FindStat(*Def, StatName, Min, Max))
	{
		return Max;
	}
	return DefaultValue;
}
