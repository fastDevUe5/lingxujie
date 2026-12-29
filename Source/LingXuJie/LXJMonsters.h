// Authoritative monster catalog reader (LXJ-609).
//
// Reads /Game/Data/DT_Monster (official UDataTable asset imported from the fixed CN2025 client's
// MonsterList.bin by Tools/authoritative_tables.py).  A missing table or row is reported once and
// returns empty / null: the prototype monster numbers and names stay untouched.

#pragma once

#include "CoreMinimal.h"

struct FLXJMonsterDef
{
	/** Client MonsterList column 0 (also the row name). */
	int32 MonsterId = 0;

	/** Client MonsterList column 1. */
	FString DisplayName;

	/** Client MonsterList column 6: .chx model file name. */
	FString ChxName;

	/** Client MonsterList column 44. */
	int32 Skill1 = 0;

	/** Client MonsterList column 45. */
	int32 Skill2 = 0;

	/** Client MonsterList column 27. */
	FString HitEffect;

	/** Client MonsterList column 28. */
	FString Die2Effect;

	/** Client MonsterList column 29. */
	FString DieEffect;

	/** Client MonsterList column 2 (reader_order). */
	int32 EngName = 0;

	/** Client MonsterList column 3 (reader_order). */
	int32 Level = 0;

	/** Client MonsterList column 4 (reader_order). */
	int32 MoveDramaNum = 0;

	/** Client MonsterList column 5 (reader_order). */
	int32 MotionId = 0;

	/** Client MonsterList column 7 (reader_order). */
	float Scale = 0.0f;

	/** Client MonsterList column 8 (reader_order). */
	int32 Gravity = 0;

	/** Client MonsterList column 9 (reader_order). */
	float Weight = 0.0f;

	/** Client MonsterList column 10 (reader_order). */
	int32 MonsterRadius = 0;

	/** Client MonsterList column 11 (reader_order). */
	int32 Life = 0;

	/** Client MonsterList column 12 (reader_order). */
	int32 Shield = 0;

	/** Client MonsterList column 13 (reader_order). */
	int32 ExpPoint = 0;

	/** Client MonsterList column 14 (reader_order). */
	int32 Tall = 0;

	/** Client MonsterList column 15 (reader_order). */
	int32 AttackPhysicalMin = 0;

	/** Client MonsterList column 16 (reader_order). */
	int32 AttackPhysicalMax = 0;

	/** Client MonsterList column 17 (reader_order). */
	int32 CriticalPercent = 0;

	/** Client MonsterList column 18 (reader_order). */
	int32 PhysicalDefense = 0;

	/** Client MonsterList column 19 (reader_order). */
	float AttribResistFire = 0.0f;

	/** Client MonsterList column 20 (reader_order). */
	float AttribResistWater = 0.0f;

	/** Client MonsterList column 21 (reader_order). */
	float AttribResistTree = 0.0f;

	/** Client MonsterList column 22 (reader_order). */
	float AttribResistIron = 0.0f;

	/** Client MonsterList column 23 (reader_order). */
	float AttribResistEarth = 0.0f;

	/** Client MonsterList column 24 (reader_order). */
	int32 WalkMove = 0;

	/** Client MonsterList column 25 (reader_order). */
	int32 RunMove = 0;

	/** Client MonsterList column 26 (reader_order). */
	int32 RunawayMove = 0;

	/** Client MonsterList column 30 (reader_order). */
	int32 StandTime = 0;

	/** Client MonsterList column 31 (reader_order). */
	int32 StandRate = 0;

	/** Client MonsterList column 32 (reader_order). */
	int32 WalkRate = 0;

	/** Client MonsterList column 33 (reader_order). */
	int32 RunRate = 0;

	/** Client MonsterList column 34 (reader_order). */
	int32 DomainRange = 0;

	/** Client MonsterList column 35 (reader_order). */
	int32 PursuitForgiveTime = 0;

	/** Client MonsterList column 36 (reader_order). */
	int32 PursuitForgiveDistance = 0;

	/** Client MonsterList column 37 (reader_order). */
	int32 ForeAttack = 0;

	/** Client MonsterList column 38 (reader_order). */
	int32 SearchPeriodicTime = 0;

	/** Client MonsterList column 39 (reader_order). */
	int32 TargetSelect = 0;

	/** Client MonsterList column 40 (reader_order). */
	int32 SearchRange = 0;

	/** Client MonsterList column 41 (reader_order). */
	int32 SearchAngle = 0;

	/** Client MonsterList column 42 (reader_order). */
	int32 TargetChange = 0;

	/** Client MonsterList column 43 (reader_order). */
	int32 AttackNum = 0;

	/** Client MonsterList column 46 (reader_order). */
	int32 AttackRate1 = 0;

	/** Client MonsterList column 47 (reader_order). */
	int32 AttackRate2 = 0;

	/** Client MonsterList column 60 (reader_order). */
	int32 MaxDropItemNum = 0;

	/** Client MonsterList column 61 (reader_order). */
	float RunawayLifeRate = 0.0f;

	/** Client MonsterList column 62 (reader_order). */
	int32 RunawayRate = 0;

	/** Client MonsterList column 63 (reader_order). */
	int32 RunawayHelpRate = 0;

	/** Client MonsterList column 64 (reader_order). */
	int32 RunawayDistance = 0;

	/** Client MonsterList column 65 (reader_order). */
	int32 Talk1 = 0;

	/** Client MonsterList column 66 (reader_order). */
	int32 Talk2 = 0;

	/** Client MonsterList column 67 (reader_order). */
	int32 Talk3 = 0;

	/** Client MonsterList column 68 (reader_order). */
	int32 HelpRequestCondition = 0;

	/** Client MonsterList column 69 (reader_order). */
	int32 HelpRequestDistance = 0;

	/** Client MonsterList column 70 (reader_order). */
	int32 HelpRequestTargetNum = 0;

	/** Client MonsterList column 71 (reader_order). */
	int32 RecallCondition = 0;

	/** Client MonsterList column 72 (reader_order). */
	int32 RecallObjectID = 0;

	/** Client MonsterList column 73 (reader_order). */
	int32 RecallObjectNum = 0;

	/** Client MonsterList column 74 (reader_order). */
	int32 InitHelpType = 0;

	/** Client MonsterList column 75 (reader_order). */
	int32 Hearing = 0;

	/** Client MonsterList column 76 (reader_order). */
	int32 HearingDistance = 0;

	/** Client MonsterList column 77 (reader_order). */
	int32 ObjectKind = 0;
};

namespace LXJMonsters
{
	/** The whole DT_Monster catalog (659 rows), built once from the DataTable. Empty when missing. */
	const TArray<FLXJMonsterDef>& All();

	/** Looks a monster up by its client id; nullptr when the row or the table is missing. */
	const FLXJMonsterDef* FindMonster(int32 MonsterId);
}
