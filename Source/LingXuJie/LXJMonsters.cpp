#include "LXJMonsters.h"

#include "Engine/DataTable.h"
#include "LXJMonsterTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's MonsterList.bin (LXJ-609).  Rows are keyed by the decimal monster id.
	const TCHAR* const GMonsterTablePath = TEXT("/Game/Data/DT_Monster.DT_Monster");

	UDataTable* GetMonsterTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetItemTable in LXJItems.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GMonsterTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] MonsterTable: %s is missing; monsters keep their prototype identity until the table is imported"),
						GMonsterTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJMonsterDef MakeDef(const FLXJMonsterRow& Row)
	{
		FLXJMonsterDef Def;
		Def.MonsterId = Row.MonsterId;
		Def.DisplayName = Row.DisplayName;
		Def.ChxName = Row.ChxName;
		Def.Skill1 = Row.Skill1;
		Def.Skill2 = Row.Skill2;
		Def.HitEffect = Row.HitEffect;
		Def.Die2Effect = Row.Die2Effect;
		Def.DieEffect = Row.DieEffect;
		return Def;
	}

	TArray<FLXJMonsterDef> BuildCatalog()
	{
		TArray<FLXJMonsterDef> Monsters;
		UDataTable* Table = GetMonsterTable();
		if (!Table)
		{
			return Monsters;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h:108);
		// each row is read through FindRow<FLXJMonsterRow> so the row struct is checked by the engine.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJMonsterRow* Row = Table->FindRow<FLXJMonsterRow>(Pair.Key, TEXT("LXJMonsters.All"), false);
			if (Row)
			{
				Monsters.Add(MakeDef(*Row));
			}
		}
		Monsters.Sort([](const FLXJMonsterDef& A, const FLXJMonsterDef& B)
		{
			return A.MonsterId < B.MonsterId;
		});
		return Monsters;
	}

	/** The whole catalog. Built once, on first use, from DT_Monster. */
	const TArray<FLXJMonsterDef>& Catalog()
	{
		static const TArray<FLXJMonsterDef> Monsters = BuildCatalog();
		return Monsters;
	}
}

const TArray<FLXJMonsterDef>& LXJMonsters::All()
{
	return Catalog();
}

const FLXJMonsterDef* LXJMonsters::FindMonster(int32 MonsterId)
{
	for (const FLXJMonsterDef& Monster : Catalog())
	{
		if (Monster.MonsterId == MonsterId)
		{
			return &Monster;
		}
	}
	return nullptr;
}
