#include "LXJItems.h"

#include "Engine/DataTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's ItemList.bin (LXJ-608).  Rows are keyed by the decimal item id.
	const TCHAR* const GItemTablePath = TEXT("/Game/Data/DT_Item.DT_Item");

	/**
	 * Prototype-only part of each catalogue entry.  AuthoritativeId binds the entry to its
	 * ItemList row (the four equipment ids were chosen by the role and price tier of the
	 * prototype item, see Docs/AUTHORITATIVE-TABLES.md); 0 means the client has no such row and
	 * the placeholder name stays.  AttackPercent/MaxHealth are only the no-table fallback since
	 * LXJ-664 (authoritative rows derive them from Life and the attack columns); Color/drop rules
	 * stay prototype values.
	 */
	struct FLXJItemSeed
	{
		const TCHAR* Id;
		int32 AuthoritativeId;
		const TCHAR* PlaceholderName;
		ELXJItemType Type;
		float AttackPercent;
		float MaxHealth;
		FLinearColor Color;
	};

	const TArray<FLXJItemSeed>& Seeds()
	{
		static const TArray<FLXJItemSeed> Items = {
			{ TEXT("spirit_stone"), 0, TEXT("LING SHI"), ELXJItemType::Material, 0.f, 0.f, FLinearColor(0.75f, 0.95f, 1.0f) },
			{ TEXT("iron_sword"), 11000, TEXT("XUAN TIE JIAN"), ELXJItemType::Weapon, 0.12f, 0.f, FLinearColor(0.70f, 0.74f, 0.82f) },
			{ TEXT("jade_armor"), 23000, TEXT("YU LING JIA"), ELXJItemType::Armor, 0.f, 60.f, FLinearColor(0.35f, 0.85f, 0.70f) },
			{ TEXT("spirit_blade"), 11800, TEXT("LING XU JIAN"), ELXJItemType::Weapon, 0.22f, 0.f, FLinearColor(0.55f, 0.80f, 1.0f) },
			{ TEXT("cloud_robe"), 24000, TEXT("LIU YUN PAO"), ELXJItemType::Armor, 0.f, 120.f, FLinearColor(0.80f, 0.72f, 1.0f) },
		};
		return Items;
	}

	UDataTable* GetItemTable()
	{
		// The weak cache only avoids repeating the object lookup; a collected asset is loaded
		// again on demand (same shape as GetLevelExpTable in LXJProgressComponent.cpp).
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GItemTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemTable: %s is missing; item names/types/prices keep the prototype placeholders until the table is imported"),
						GItemTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	ELXJItemType TypeFromPart3DType(int32 Part3DType)
	{
		// ItemList column 30 (Part3DType): 1 = weapon; 2 cloth / 3 shoes / 4..9 the other wearable
		// parts; anything else (10 consumable, ...) is not equipment.
		if (Part3DType == 1)
		{
			return ELXJItemType::Weapon;
		}
		if (Part3DType >= 2 && Part3DType <= 9)
		{
			return ELXJItemType::Armor;
		}
		return ELXJItemType::Material;
	}

	TArray<FLXJItemDef> BuildCatalog()
	{
		TArray<FLXJItemDef> Items;
		UDataTable* Table = GetItemTable();
		for (const FLXJItemSeed& Seed : Seeds())
		{
			FLXJItemDef Def;
			Def.Id = FName(Seed.Id);
			Def.AuthoritativeId = Seed.AuthoritativeId;
			Def.DisplayName = Seed.PlaceholderName;
			Def.Type = Seed.Type;
			Def.AttackPercent = Seed.AttackPercent;
			Def.MaxHealth = Seed.MaxHealth;
			Def.Color = Seed.Color;

			if (Table && Seed.AuthoritativeId != 0)
			{
				const FLXJItemRow* Row = Table->FindRow<FLXJItemRow>(
					FName(*FString::FromInt(Seed.AuthoritativeId)), TEXT("LXJItems.Catalog"), false);
				if (Row)
				{
					Def.DisplayName = Row->DisplayName;
					Def.Type = TypeFromPart3DType(Row->Part3DType);
					Def.BuyPrice = Row->BuyPrice;
					Def.SellPrice = Row->SellPrice;
					Def.Part3DType = Row->Part3DType;
					Def.ModelIndex = Row->ModelIndex;
					// LXJ-664: equipment bonuses come from the reader-aligned ItemList columns
					// (Assets/Data/item_schema.json, evidence reader_order). Life is the flat
					// max-health bonus; the flat weapon attack is converted into the prototype's
					// percent channel through the basic-attack base (see BaseWeaponAttack).
					Def.Life = Row->Life;
					Def.Shield = Row->Shield;
					Def.NaeRyuk = Row->NaeRyuk;
					Def.MeleeAttackMin = Row->MeleeAttackMin;
					Def.MeleeAttackMax = Row->MeleeAttackMax;
					Def.RangeAttackMin = Row->RangeAttackMin;
					Def.RangeAttackMax = Row->RangeAttackMax;
					Def.CriticalPercent = Row->CriticalPercent;
					Def.PhyDef = Row->PhyDef;
					const float MeleeAverage = 0.5f * (Row->MeleeAttackMin + Row->MeleeAttackMax);
					const float RangeAverage = 0.5f * (Row->RangeAttackMin + Row->RangeAttackMax);
					const bool bHasMelee = Row->MeleeAttackMin > 0 || Row->MeleeAttackMax > 0;
					const bool bHasRange = Row->RangeAttackMin > 0 || Row->RangeAttackMax > 0;
					const float AttackAverage = bHasMelee ? MeleeAverage : (bHasRange ? RangeAverage : 0.f);
					Def.AttackPercent = AttackAverage / LXJItems::BaseWeaponAttack;
					Def.MaxHealth = static_cast<float>(Row->Life);
					Def.bAuthoritative = true;
				}
				else
				{
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] ItemTable: row %d (%s) missing from %s"),
						Seed.AuthoritativeId, Seed.Id, GItemTablePath);
				}
			}
			Items.Add(MoveTemp(Def));
		}
		return Items;
	}

	/** The whole catalogue. Built once, on first use, from the prototype seeds + DT_Item. */
	const TArray<FLXJItemDef>& Catalog()
	{
		static const TArray<FLXJItemDef> Items = BuildCatalog();
		return Items;
	}
}

const TArray<FLXJItemDef>& LXJItems::All()
{
	return Catalog();
}

const FLXJItemDef* LXJItems::Find(FName ItemId)
{
	for (const FLXJItemDef& Item : Catalog())
	{
		if (Item.Id == ItemId)
		{
			return &Item;
		}
	}
	return nullptr;
}

FName LXJItems::SpiritStoneId()
{
	return FName(TEXT("spirit_stone"));
}

bool LXJItems::IsEquipment(FName ItemId)
{
	const FLXJItemDef* Item = Find(ItemId);
	return Item && Item->Type != ELXJItemType::Material;
}

TArray<FLXJDrop> LXJItems::RollDrops(bool bRangedCaster, FRandomStream& Stream)
{
	TArray<FLXJDrop> Drops;

	// Spirit stones are the guaranteed part: casters carry a richer purse.
	const int32 MinStones = bRangedCaster ? 6 : 4;
	const int32 MaxStones = bRangedCaster ? 12 : 8;
	Drops.Add({ SpiritStoneId(), Stream.RandRange(MinStones, MaxStones) });

	// Equipment is the interesting part; melee brutes drop the cheap set, casters the good one.
	const float EquipmentChance = bRangedCaster ? 0.35f : 0.25f;
	if (Stream.FRand() <= EquipmentChance)
	{
		const FName EquipmentId = bRangedCaster
			? FName(TEXT("spirit_blade"))
			: FName(TEXT("iron_sword"));
		Drops.Add({ EquipmentId, 1 });

		// A rarer armour drop on top of the weapon, so pickups are not all swords.
		if (Stream.FRand() <= 0.5f)
		{
			const FName ArmorId = bRangedCaster ? FName(TEXT("cloud_robe")) : FName(TEXT("jade_armor"));
			Drops.Add({ ArmorId, 1 });
		}
	}

	return Drops;
}
