// Item catalog + drop tables for the P0 slice.
//
// LXJ-608 / LXJ-664: the catalog is driven by the official UDataTable /Game/Data/DT_Item
// (FLXJItemRow in LXJItemTable.h), imported from the fixed CN2025 client's ItemList.bin through
// Tools/authoritative_tables.py.  DisplayName / equipment type / Part3DType / ModelIndex / prices
// come from that table, and since LXJ-664 the equipment bonuses do too: AttackPercent is derived
// from the reader-aligned Melee/RangeAttackMin/Max columns and MaxHealth is the Life column (the
// original prototype constants stay only as the fallback when the table or row is unavailable).
// Colours, drop chances and the spirit-stone currency remain prototype values (the client
// ItemList has no spirit-stone row).

#pragma once

#include "CoreMinimal.h"
#include "LXJItemTable.h"
#include "LXJItems.generated.h"

UENUM()
enum class ELXJItemType : uint8
{
	/** 灵石 and other stackable material. */
	Material,
	/** Goes into the weapon slot. */
	Weapon,
	/** Goes into the armour slot. */
	Armor,
};

/** One inventory line: an id plus how many of it. */
USTRUCT()
struct FLXJItemStack
{
	GENERATED_BODY()

	UPROPERTY()
	FName ItemId;

	UPROPERTY()
	int32 Count = 0;

	bool IsEmpty() const { return ItemId.IsNone() || Count <= 0; }
};

/** Static definition of an item (not reflected: only the stack is saved/exposed). */
struct FLXJItemDef
{
	FName Id;
	/** Row id in /Game/Data/DT_Item (ItemList column 0); 0 = no authoritative row (prototype-only). */
	int32 AuthoritativeId = 0;
	FString DisplayName;
	ELXJItemType Type = ELXJItemType::Material;
	/**
	 * Damage bonus while equipped, 0.12 == +12%. For an authoritative row it is derived from
	 * DT_Item: average of MeleeAttackMin/Max (or RangeAttackMin/Max when melee is empty) divided
	 * by LXJItems::BaseWeaponAttack. The seed value is only the no-table fallback.
	 */
	float AttackPercent = 0.f;
	/** Flat max-health bonus while equipped. Authoritative row: ItemList Life (column 13); seed fallback otherwise. */
	float MaxHealth = 0.f;
	FLinearColor Color = FLinearColor::White;
	/** Client ItemList column 5 / 6 (0 when the item has no authoritative row). */
	int64 BuyPrice = 0;
	int64 SellPrice = 0;
	/** Client ItemList column 30 / 32 (0 when the item has no authoritative row). */
	int32 Part3DType = 0;
	int32 ModelIndex = 0;
	/** LXJ-664 reader-aligned ItemList columns (0 when the item has no authoritative row). */
	int32 Life = 0;
	int32 Shield = 0;
	int32 NaeRyuk = 0;
	int32 MeleeAttackMin = 0;
	int32 MeleeAttackMax = 0;
	int32 RangeAttackMin = 0;
	int32 RangeAttackMax = 0;
	int32 CriticalPercent = 0;
	int32 PhyDef = 0;
	/** True when the catalogue entry was filled from /Game/Data/DT_Item. */
	bool bAuthoritative = false;
};

/** One roll of a monster's drop table. */
struct FLXJDrop
{
	FName ItemId;
	int32 Count = 0;
};

namespace LXJItems
{
	/**
	 * Base damage of the prototype's basic attack: LXJCombatComponent.cpp BasicAttack() calls
	 * ScaleDamage(24.f). A flat weapon attack A from DT_Item is fed into the existing percent
	 * channel as A / BaseWeaponAttack, so 24 * (1 + AttackPercent) == 24 + A for the basic attack.
	 * Keep in sync if BasicAttack's base damage changes.
	 */
	inline constexpr float BaseWeaponAttack = 24.f;

	/** Every item known to the game (prototype ids bound to the authoritative DT_Item rows). */
	const TArray<FLXJItemDef>& All();

	/** nullptr when the id is unknown. */
	const FLXJItemDef* Find(FName ItemId);

	/** 灵石, the currency-ish material every monster drops. */
	FName SpiritStoneId();

	/** True for ids that can be worn. */
	bool IsEquipment(FName ItemId);

	/**
	 * Rolls a monster's loot: spirit stones always, equipment sometimes.
	 * Pure (stream in, drops out) so the table can be tested without spawning anything.
	 */
	TArray<FLXJDrop> RollDrops(bool bRangedCaster, FRandomStream& Stream);
}
