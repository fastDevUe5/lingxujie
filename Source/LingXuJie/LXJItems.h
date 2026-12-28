// Item catalog + drop tables for the P0 slice.
//
// LXJ-608: the catalog is driven by the official UDataTable /Game/Data/DT_Item (FLXJItemRow in
// LXJItemTable.h), imported from the fixed CN2025 client's ItemList.bin through
// Tools/authoritative_tables.py.  DisplayName / equipment type / Part3DType / ModelIndex / prices
// come from that table; the attack / health bonuses, colours, drop chances and the spirit-stone
// currency are still prototype values (the client ItemList has no spirit-stone row and the
// suspected stat columns are not interpreted).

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
	/** Damage bonus while equipped, 0.12 == +12%. Prototype value (not from the client table). */
	float AttackPercent = 0.f;
	/** Flat max-health bonus while equipped. Prototype value (not from the client table). */
	float MaxHealth = 0.f;
	FLinearColor Color = FLinearColor::White;
	/** Client ItemList column 5 / 6 (0 when the item has no authoritative row). */
	int64 BuyPrice = 0;
	int64 SellPrice = 0;
	/** Client ItemList column 30 / 32 (0 when the item has no authoritative row). */
	int32 Part3DType = 0;
	int32 ModelIndex = 0;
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
