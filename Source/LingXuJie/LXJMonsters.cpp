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

	// Prefix unique names: the unity build can place this file in the same translation unit as
	// LXJItems.cpp / LXJMonsterInMap.cpp, where anonymous-namespace MakeDef/BuildCatalog/Catalog
	// with a different return type would otherwise collide (build failure 2026-12-28).
	FLXJMonsterDef MakeMonsterDef(const FLXJMonsterRow& Row)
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
		Def.EngName = Row.EngName;
		Def.Level = Row.Level;
		Def.MoveDramaNum = Row.MoveDramaNum;
		Def.MotionId = Row.MotionId;
		Def.Scale = Row.Scale;
		Def.Gravity = Row.Gravity;
		Def.Weight = Row.Weight;
		Def.MonsterRadius = Row.MonsterRadius;
		Def.Life = Row.Life;
		Def.Shield = Row.Shield;
		Def.ExpPoint = Row.ExpPoint;
		Def.Tall = Row.Tall;
		Def.AttackPhysicalMin = Row.AttackPhysicalMin;
		Def.AttackPhysicalMax = Row.AttackPhysicalMax;
		Def.CriticalPercent = Row.CriticalPercent;
		Def.PhysicalDefense = Row.PhysicalDefense;
		Def.AttribResistFire = Row.AttribResistFire;
		Def.AttribResistWater = Row.AttribResistWater;
		Def.AttribResistTree = Row.AttribResistTree;
		Def.AttribResistIron = Row.AttribResistIron;
		Def.AttribResistEarth = Row.AttribResistEarth;
		Def.WalkMove = Row.WalkMove;
		Def.RunMove = Row.RunMove;
		Def.RunawayMove = Row.RunawayMove;
		Def.StandTime = Row.StandTime;
		Def.StandRate = Row.StandRate;
		Def.WalkRate = Row.WalkRate;
		Def.RunRate = Row.RunRate;
		Def.DomainRange = Row.DomainRange;
		Def.PursuitForgiveTime = Row.PursuitForgiveTime;
		Def.PursuitForgiveDistance = Row.PursuitForgiveDistance;
		Def.ForeAttack = Row.ForeAttack;
		Def.SearchPeriodicTime = Row.SearchPeriodicTime;
		Def.TargetSelect = Row.TargetSelect;
		Def.SearchRange = Row.SearchRange;
		Def.SearchAngle = Row.SearchAngle;
		Def.TargetChange = Row.TargetChange;
		Def.AttackNum = Row.AttackNum;
		Def.AttackRate1 = Row.AttackRate1;
		Def.AttackRate2 = Row.AttackRate2;
		Def.MaxDropItemNum = Row.MaxDropItemNum;
		Def.RunawayLifeRate = Row.RunawayLifeRate;
		Def.RunawayRate = Row.RunawayRate;
		Def.RunawayHelpRate = Row.RunawayHelpRate;
		Def.RunawayDistance = Row.RunawayDistance;
		Def.Talk1 = Row.Talk1;
		Def.Talk2 = Row.Talk2;
		Def.Talk3 = Row.Talk3;
		Def.HelpRequestCondition = Row.HelpRequestCondition;
		Def.HelpRequestDistance = Row.HelpRequestDistance;
		Def.HelpRequestTargetNum = Row.HelpRequestTargetNum;
		Def.RecallCondition = Row.RecallCondition;
		Def.RecallObjectID = Row.RecallObjectID;
		Def.RecallObjectNum = Row.RecallObjectNum;
		Def.InitHelpType = Row.InitHelpType;
		Def.Hearing = Row.Hearing;
		Def.HearingDistance = Row.HearingDistance;
		Def.ObjectKind = Row.ObjectKind;
		return Def;
	}

	TArray<FLXJMonsterDef> BuildMonsterCatalog()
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
				Monsters.Add(MakeMonsterDef(*Row));
			}
		}
		Monsters.Sort([](const FLXJMonsterDef& A, const FLXJMonsterDef& B)
		{
			return A.MonsterId < B.MonsterId;
		});
		return Monsters;
	}

	/** The whole catalog. Built once, on first use, from DT_Monster. */
	const TArray<FLXJMonsterDef>& MonsterCatalog()
	{
		static const TArray<FLXJMonsterDef> Monsters = BuildMonsterCatalog();
		return Monsters;
	}
}

const TArray<FLXJMonsterDef>& LXJMonsters::All()
{
	return MonsterCatalog();
}

const FLXJMonsterDef* LXJMonsters::FindMonster(int32 MonsterId)
{
	for (const FLXJMonsterDef& Monster : MonsterCatalog())
	{
		if (Monster.MonsterId == MonsterId)
		{
			return &Monster;
		}
	}
	return nullptr;
}
