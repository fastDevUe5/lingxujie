// Rows of the authoritative monster catalog (LXJ-609).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_Monster, imported from Assets/Data/Monster.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// MonsterList table (client/Resource/MonsterList.bin, CMHFile version base 20230131, GBK, 659 rows
// x 79 columns). LXJ-609 exposed the 8 evidence-named fields; LXJ-657 adds the 58 columns whose
// order matches the decompiled reference reader CGameResourceManager::LoadMonsterList
// (Saved/scratch/original_render_audit/GameResourceManager.cpp:1372-1575; evidence grade
// reader_order, CN2025 consumption not verified).  Source columns 48..59 and 78 stay
// uninterpreted and are NOT in the CSV/struct.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJMonsterTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJMonsterRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client MonsterList column 0: the monster id, also the decimal row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 MonsterId = 0;

	/** Client MonsterList column 1: the display name (GBK in the source, UTF-8 in the CSV). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString DisplayName;

	/** Client MonsterList column 6: .chx model file name (read as ChxName by _Client_LUNA_MHMap.cpp:163). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString ChxName;

	/** Client MonsterList column 44: first skill id, 0 when the monster has no skill. A SkillList.bin id. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Skill1 = 0;

	/** Client MonsterList column 45: second skill id, 0 together with Skill1 on 87 of 659 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Skill2 = 0;

	/** Client MonsterList column 27: hit effect file name, or "-1" when the client lists none (9 rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString HitEffect;

	/** Client MonsterList column 28: death effect file name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString Die2Effect;

	/** Client MonsterList column 29: death effect file name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	FString DieEffect;

	/** Client MonsterList column 2: decompiled SafeStrCpy(GetString()); token is literal 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 EngName = 0;

	/** Client MonsterList column 3: decompiled GetLevel(); 107 distinct 1..110. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Level = 0;

	/** Client MonsterList column 4: decompiled FindEffectNum(GetString()); constant -1 on 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 MoveDramaNum = 0;

	/** Client MonsterList column 5: decompiled GetDword(); constant 0 on 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 MotionId = 0;

	/** Client MonsterList column 7: decompiled GetFloat(); 30 distinct 0.1..8. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float Scale = 0.0f;

	/** Client MonsterList column 8: decompiled GetDword(); 3 distinct (1/10/20). Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Gravity = 0;

	/** Client MonsterList column 9: decompiled GetFloat(); 27 distinct 0..100. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float Weight = 0.0f;

	/** Client MonsterList column 10: decompiled GetWord(); 37 distinct 0..500. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 MonsterRadius = 0;

	/** Client MonsterList column 11: decompiled GetDword(); 175 distinct 10..2000000000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Life = 0;

	/** Client MonsterList column 12: decompiled GetDword(); 175 distinct 0..2000000000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Shield = 0;

	/** Client MonsterList column 13: decompiled GetExpPoint(); 2 distinct 0/1. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 ExpPoint = 0;

	/** Client MonsterList column 14: decompiled GetWord(); 64 distinct 0..1500. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Tall = 0;

	/** Client MonsterList column 15: decompiled GetWord(); 175 distinct 35..80637. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 AttackPhysicalMin = 0;

	/** Client MonsterList column 16: decompiled GetWord(); 175 distinct 42..96765. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 AttackPhysicalMax = 0;

	/** Client MonsterList column 17: decompiled GetWord(); 3 distinct 0..150. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 CriticalPercent = 0;

	/** Client MonsterList column 18: decompiled GetWord(); 177 distinct 26..1282850. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 PhysicalDefense = 0;

	/** Client MonsterList column 19: decompiled SetElement_Val(ATTR_FIRE, GetFloat()); 177 distinct 2.6..128285. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float AttribResistFire = 0.0f;

	/** Client MonsterList column 20: decompiled SetElement_Val(ATTR_WATER, GetFloat()); 177 distinct. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float AttribResistWater = 0.0f;

	/** Client MonsterList column 21: decompiled SetElement_Val(ATTR_TREE, GetFloat()); 177 distinct. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float AttribResistTree = 0.0f;

	/** Client MonsterList column 22: decompiled SetElement_Val(ATTR_IRON, GetFloat()); 177 distinct. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float AttribResistIron = 0.0f;

	/** Client MonsterList column 23: decompiled SetElement_Val(ATTR_EARTH, GetFloat()); 177 distinct. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float AttribResistEarth = 0.0f;

	/** Client MonsterList column 24: decompiled GetWord(); 67 distinct 0..700. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 WalkMove = 0;

	/** Client MonsterList column 25: decompiled GetWord(); 62 distinct 0..1700. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RunMove = 0;

	/** Client MonsterList column 26: decompiled GetWord(); 62 distinct 0..1700. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RunawayMove = 0;

	/** Client MonsterList column 30: decompiled GetDword(); 21 distinct 0..100000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 StandTime = 0;

	/** Client MonsterList column 31: decompiled GetByte(); 14 distinct 0..100. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 StandRate = 0;

	/** Client MonsterList column 32: decompiled GetByte(); 13 distinct 0..100. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 WalkRate = 0;

	/** Client MonsterList column 33: decompiled GetByte(); 12 distinct 0..100. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RunRate = 0;

	/** Client MonsterList column 34: decompiled GetDword(); 20 distinct 0..10000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 DomainRange = 0;

	/** Client MonsterList column 35: decompiled GetDword(); 18 distinct 0..30000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 PursuitForgiveTime = 0;

	/** Client MonsterList column 36: decompiled GetDword(); 12 distinct 0..30000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 PursuitForgiveDistance = 0;

	/** Client MonsterList column 37: decompiled GetBool(); 2 distinct 0/1. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 ForeAttack = 0;

	/** Client MonsterList column 38: decompiled GetDword(); 10 distinct 0..2000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 SearchPeriodicTime = 0;

	/** Client MonsterList column 39: decompiled GetWord(); 3 distinct 0..2. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 TargetSelect = 0;

	/** Client MonsterList column 40: decompiled GetWord(); 49 distinct 0..4000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 SearchRange = 0;

	/** Client MonsterList column 41: decompiled GetByte(); constant 0 on 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 SearchAngle = 0;

	/** Client MonsterList column 42: decompiled GetWord(); constant 1 on 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 TargetChange = 0;

	/** Client MonsterList column 43: decompiled GetWord(); 2 distinct 0/2. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 AttackNum = 0;

	/** Client MonsterList column 46: decompiled AttackRate[0] = GetWord(); 2 distinct 0/50. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 AttackRate1 = 0;

	/** Client MonsterList column 47: decompiled AttackRate[1] = GetWord(); 2 distinct 0/50. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 AttackRate2 = 0;

	/** Client MonsterList column 60: decompiled GetByte(); 3 distinct 0..3. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 MaxDropItemNum = 0;

	/** Client MonsterList column 61: decompiled fRunawayLifeRate = GetFloat(); 2 distinct 0/1. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	float RunawayLifeRate = 0.0f;

	/** Client MonsterList column 62: decompiled GetWord(); 2 distinct 0/100. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RunawayRate = 0;

	/** Client MonsterList column 63: decompiled GetWord(); 5 distinct 0..100. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RunawayHelpRate = 0;

	/** Client MonsterList column 64: decompiled GetWord(); 3 distinct 0..2500. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RunawayDistance = 0;

	/** Client MonsterList column 65: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Talk1 = 0;

	/** Client MonsterList column 66: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Talk2 = 0;

	/** Client MonsterList column 67: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Talk3 = 0;

	/** Client MonsterList column 68: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 HelpRequestCondition = 0;

	/** Client MonsterList column 69: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 HelpRequestDistance = 0;

	/** Client MonsterList column 70: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 HelpRequestTargetNum = 0;

	/** Client MonsterList column 71: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RecallCondition = 0;

	/** Client MonsterList column 72: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RecallObjectID = 0;

	/** Client MonsterList column 73: decompiled GetWord(); constant 0 on all 659 rows. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 RecallObjectNum = 0;

	/** Client MonsterList column 74: decompiled GetWord(); 5 distinct 0..4. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 InitHelpType = 0;

	/** Client MonsterList column 75: decompiled GetBool(); 2 distinct 0/1. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 Hearing = 0;

	/** Client MonsterList column 76: decompiled GetDword(); 29 distinct 0..3000. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 HearingDistance = 0;

	/** Client MonsterList column 77: decompiled GetWord() (the reference _CHINA_LOCAL_ branch hardcodes 32); 10 distinct 32..41. Evidence: reader_order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Monsters")
	int32 ObjectKind = 0;
};
