#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJCombatComponent.h"
#include "LXJHealthComponent.h"
#include "LXJInventoryComponent.h"
#include "LXJItems.h"
#include "LXJItemTable.h"
#include "Engine/DataTable.h"

namespace
{
	const TCHAR* SwordId = TEXT("iron_sword");
	const TCHAR* BetterSwordId = TEXT("spirit_blade");
	const TCHAR* ArmorId = TEXT("jade_armor");

	int32 FindBagSlot(const ULXJInventoryComponent* Bag, const TCHAR* ItemId)
	{
		for (int32 Index = 0; Index < ULXJInventoryComponent::MaxSlots; ++Index)
		{
			if (Bag->GetStack(Index).ItemId == FName(ItemId))
			{
				return Index;
			}
		}
		return INDEX_NONE;
	}
}

// The catalog is the single source of truth for ids, names and equipment stats.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemCatalogTest, "LingXuJie.Items.Catalog",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemCatalogTest::RunTest(const FString& Parameters)
{
	TestTrue(TEXT("catalog is not empty"), LXJItems::All().Num() > 0);

	TSet<FName> SeenIds;
	for (const FLXJItemDef& Item : LXJItems::All())
	{
		TestFalse(TEXT("item id is set"), Item.Id.IsNone());
		TestFalse(TEXT("item name is set"), Item.DisplayName.IsEmpty());
		if (!TestFalse(FString::Printf(TEXT("item id '%s' is unique"), *Item.Id.ToString()), SeenIds.Contains(Item.Id)))
		{
			continue;
		}
		SeenIds.Add(Item.Id);
	}

	const FLXJItemDef* Stone = LXJItems::Find(LXJItems::SpiritStoneId());
	TestNotNull(TEXT("spirit stone exists"), Stone);
	if (Stone)
	{
		TestEqual(TEXT("spirit stone is a material"), Stone->Type, ELXJItemType::Material);
		TestFalse(TEXT("spirit stone is not equipment"), LXJItems::IsEquipment(Stone->Id));
	}

	const FLXJItemDef* Sword = LXJItems::Find(FName(SwordId));
	TestNotNull(TEXT("iron sword exists"), Sword);
	if (Sword)
	{
		TestEqual(TEXT("iron sword is a weapon"), Sword->Type, ELXJItemType::Weapon);
		TestTrue(TEXT("iron sword adds damage"), Sword->AttackPercent > 0.f);
		TestTrue(TEXT("iron sword counts as equipment"), LXJItems::IsEquipment(Sword->Id));
		// LXJ-664: attack bonus is DT_Item 11000 桃木 (MeleeAttackMin/Max 14/16) / base attack 24.
		TestEqual(TEXT("iron sword attack bonus is DT_Item (14+16)/2/24"), Sword->AttackPercent, 0.625f, 0.001f);
		TestEqual(TEXT("iron sword MeleeAttackMin is the client's 14"), Sword->MeleeAttackMin, 14);
		TestEqual(TEXT("iron sword MeleeAttackMax is the client's 16"), Sword->MeleeAttackMax, 16);
		TestEqual(TEXT("iron sword Life is 0"), Sword->Life, 0);
	}

	const FLXJItemDef* Armor = LXJItems::Find(FName(ArmorId));
	TestNotNull(TEXT("jade armor exists"), Armor);
	if (Armor)
	{
		TestEqual(TEXT("jade armor is armour"), Armor->Type, ELXJItemType::Armor);
		TestTrue(TEXT("jade armor adds health"), Armor->MaxHealth > 0.f);
		// LXJ-664: health bonus is DT_Item 23000 轻罗衣 Life 72; defense is PhyDef 10.
		TestEqual(TEXT("jade armor MaxHealth is DT_Item Life 72"), Armor->MaxHealth, 72.f, 0.001f);
		TestEqual(TEXT("jade armor Life is the client's 72"), Armor->Life, 72);
		TestEqual(TEXT("jade armor PhyDef is the client's 10"), Armor->PhyDef, 10);
	}

	TestNull(TEXT("unknown ids return null"), LXJItems::Find(FName(TEXT("no_such_item"))));

	// LXJ-608: the authoritative ItemList rows drive names, equipment type, prices and model index.
	if (Sword)
	{
		TestTrue(TEXT("iron_sword is bound to the authoritative table"), Sword->bAuthoritative);
		TestEqual(TEXT("iron_sword authoritative id"), Sword->AuthoritativeId, 11000);
		TestEqual(TEXT("iron_sword name is the client's 桃木"), Sword->DisplayName, FString(TEXT("桃木")));
		TestEqual(TEXT("iron_sword Part3DType is the client's 1"), Sword->Part3DType, 1);
		TestEqual(TEXT("iron_sword model index is the client's 0"), Sword->ModelIndex, 0);
		TestEqual(TEXT("iron_sword buy price is the client's 680"), Sword->BuyPrice, int64(680));
		TestEqual(TEXT("iron_sword sell price is the client's 34"), Sword->SellPrice, int64(34));
	}

	const FLXJItemDef* BetterSword = LXJItems::Find(FName(BetterSwordId));
	if (TestNotNull(TEXT("spirit blade exists"), BetterSword))
	{
		TestEqual(TEXT("spirit_blade authoritative id"), BetterSword->AuthoritativeId, 11800);
		TestEqual(TEXT("spirit_blade name is the client's 玄铁"), BetterSword->DisplayName, FString(TEXT("玄铁")));
		TestEqual(TEXT("spirit_blade is a weapon by Part3DType"), BetterSword->Type, ELXJItemType::Weapon);
		TestEqual(TEXT("spirit_blade model index is the client's 16"), BetterSword->ModelIndex, 16);
		TestEqual(TEXT("spirit_blade buy price is the client's 761000"), BetterSword->BuyPrice, int64(761000));
		TestEqual(TEXT("spirit_blade sell price is the client's 38050"), BetterSword->SellPrice, int64(38050));
		TestEqual(TEXT("spirit_blade attack bonus is DT_Item (137+149)/2/24"), BetterSword->AttackPercent, 143.f / 24.f, 0.001f);
		TestEqual(TEXT("spirit_blade MeleeAttackMin is the client's 137"), BetterSword->MeleeAttackMin, 137);
		TestEqual(TEXT("spirit_blade MeleeAttackMax is the client's 149"), BetterSword->MeleeAttackMax, 149);
	}

	const FLXJItemDef* Robe = LXJItems::Find(FName(TEXT("cloud_robe")));
	if (TestNotNull(TEXT("cloud robe exists"), Robe))
	{
		TestEqual(TEXT("cloud_robe authoritative id"), Robe->AuthoritativeId, 24000);
		TestEqual(TEXT("cloud_robe name is the client's 梨花袍"), Robe->DisplayName, FString(TEXT("梨花袍")));
		TestEqual(TEXT("cloud_robe is an armour by Part3DType"), Robe->Type, ELXJItemType::Armor);
		TestEqual(TEXT("cloud_robe model index is the client's 147"), Robe->ModelIndex, 147);
		TestEqual(TEXT("cloud_robe buy price is the client's 404510"), Robe->BuyPrice, int64(404510));
		TestEqual(TEXT("cloud_robe sell price is the client's 20226"), Robe->SellPrice, int64(20226));
		TestEqual(TEXT("cloud_robe MaxHealth is DT_Item Life 1656"), Robe->MaxHealth, 1656.f, 0.001f);
		TestEqual(TEXT("cloud_robe Life is the client's 1656"), Robe->Life, 1656);
		TestEqual(TEXT("cloud_robe PhyDef is the client's 287"), Robe->PhyDef, 287);
	}

	// The client ItemList has no spirit-stone row: it stays a prototype item, never a fake id.
	if (Stone)
	{
		TestEqual(TEXT("spirit stone has no authoritative row"), Stone->AuthoritativeId, 0);
		TestFalse(TEXT("spirit stone is not filled from the table"), Stone->bAuthoritative);
		TestEqual(TEXT("spirit stone keeps its prototype placeholder name"), Stone->DisplayName, FString(TEXT("LING SHI")));
	}

	return true;
}

// LXJ-608: the imported DataTable asset is the contract: all 18075 client ItemList rows, with the
// literal client values on the anchor rows.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemTableTest, "LingXuJie.Items.ItemTable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Item.DT_Item"));
	if (!TestNotNull(TEXT("item table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 18075 client ItemList rows are present"), Table->GetRowMap().Num(), 18075);

	struct FAnchor
	{
		int32 ItemId;
		const TCHAR* Name;
		int32 Part3DType;
		int32 ModelIndex;
		int32 LegacyModelIndex;
		int32 TypeCode;
		int64 BuyPrice;
		int64 SellPrice;
		int32 Life;
		int32 Shield;
		int32 NaeRyuk;
		int32 MeleeAttackMin;
		int32 MeleeAttackMax;
		int32 RangeAttackMin;
		int32 RangeAttackMax;
		int32 CriticalPercent;
		int32 PhyDef;
	};
	const FAnchor Anchors[] = {
		// LXJ-664: the last 9 values are ItemList columns 13/14/15/33/34/35/36/37/46 (reader_order).
		{ 8000, TEXT("肉包"), 10, 0, 242, 512, 100, 5, 3000, 0, 0, 0, 0, 0, 0, 0, 0 },
		{ 11000, TEXT("桃木"), 1, 0, 0, 2049, 680, 34, 0, 0, 0, 14, 16, 0, 0, 0, 0 },
		{ 11800, TEXT("玄铁"), 1, 16, 16, 2049, 761000, 38050, 0, 0, 0, 137, 149, 0, 0, 0, 0 },
		{ 12050, TEXT("定秦"), 1, 21, 21, 2049, 1301000, 65050, 0, 0, 0, 176, 190, 0, 0, 0, 0 },
		{ 22000, TEXT("无相"), 1, 326, 889, 2049, 1181480, 59074, 0, 0, 0, 0, 0, 130, 158, 0, 0 },
		{ 23000, TEXT("轻罗衣"), 2, 127, 127, 2055, 590, 30, 72, 0, 0, 0, 0, 0, 0, 0, 10 },
		{ 24000, TEXT("梨花袍"), 2, 147, 147, 2055, 404510, 20226, 1656, 0, 0, 0, 0, 0, 0, 0, 287 },
		{ 29100, TEXT("丝绸护腕"), 8, 0, 216, 2058, 117140, 5857, 0, 0, 0, 7, 11, 7, 11, 0, 0 },
		{ 36300, TEXT("帝龙冠"), 0, 679, 2160, 2056, 480500, 24025, 114, 171, 342, 0, 0, 0, 0, 0, 235 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.ItemId);
		const FLXJItemRow* Row = Table->FindRow<FLXJItemRow>(FName(*RowName), TEXT("ItemTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.ItemId), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %d"), Anchor.ItemId);
		TestEqual(*FString::Printf(TEXT("%s ItemId"), *Tag), Row->ItemId, Anchor.ItemId);
		TestEqual(*FString::Printf(TEXT("%s DisplayName"), *Tag), Row->DisplayName, FString(Anchor.Name));
		TestEqual(*FString::Printf(TEXT("%s Part3DType"), *Tag), Row->Part3DType, Anchor.Part3DType);
		TestEqual(*FString::Printf(TEXT("%s ModelIndex"), *Tag), Row->ModelIndex, Anchor.ModelIndex);
		TestEqual(*FString::Printf(TEXT("%s LegacyModelIndex"), *Tag), Row->LegacyModelIndex, Anchor.LegacyModelIndex);
		TestEqual(*FString::Printf(TEXT("%s TypeCode"), *Tag), Row->TypeCode, Anchor.TypeCode);
		TestEqual(*FString::Printf(TEXT("%s BuyPrice"), *Tag), Row->BuyPrice, Anchor.BuyPrice);
		TestEqual(*FString::Printf(TEXT("%s SellPrice"), *Tag), Row->SellPrice, Anchor.SellPrice);
		TestEqual(*FString::Printf(TEXT("%s Life"), *Tag), Row->Life, Anchor.Life);
		TestEqual(*FString::Printf(TEXT("%s Shield"), *Tag), Row->Shield, Anchor.Shield);
		TestEqual(*FString::Printf(TEXT("%s NaeRyuk"), *Tag), Row->NaeRyuk, Anchor.NaeRyuk);
		TestEqual(*FString::Printf(TEXT("%s MeleeAttackMin"), *Tag), Row->MeleeAttackMin, Anchor.MeleeAttackMin);
		TestEqual(*FString::Printf(TEXT("%s MeleeAttackMax"), *Tag), Row->MeleeAttackMax, Anchor.MeleeAttackMax);
		TestEqual(*FString::Printf(TEXT("%s RangeAttackMin"), *Tag), Row->RangeAttackMin, Anchor.RangeAttackMin);
		TestEqual(*FString::Printf(TEXT("%s RangeAttackMax"), *Tag), Row->RangeAttackMax, Anchor.RangeAttackMax);
		TestEqual(*FString::Printf(TEXT("%s CriticalPercent"), *Tag), Row->CriticalPercent, Anchor.CriticalPercent);
		TestEqual(*FString::Printf(TEXT("%s PhyDef"), *Tag), Row->PhyDef, Anchor.PhyDef);
	}
	return true;
}

// Drops: spirit stones always, equipment sometimes, casters pay better.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJItemDropTableTest, "LingXuJie.Items.DropTable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJItemDropTableTest::RunTest(const FString& Parameters)
{
	FRandomStream Stream(1337);
	const FName Stone = LXJItems::SpiritStoneId();

	int32 RollsWithEquipment = 0;
	int32 MinMeleeStones = MAX_int32;
	int32 MinCasterStones = MAX_int32;

	for (int32 Roll = 0; Roll < 200; ++Roll)
	{
		const bool bCaster = (Roll % 2) == 0;
		const TArray<FLXJDrop> Drops = LXJItems::RollDrops(bCaster, Stream);

		if (!TestTrue(TEXT("every roll has drops"), Drops.Num() > 0))
		{
			return false;
		}

		bool bHasStones = false;
		bool bHasEquipment = false;
		for (const FLXJDrop& Drop : Drops)
		{
			TestNotNull(FString::Printf(TEXT("drop id '%s' is in the catalog"), *Drop.ItemId.ToString()), LXJItems::Find(Drop.ItemId));
			TestTrue(TEXT("drop count is positive"), Drop.Count > 0);

			if (Drop.ItemId == Stone)
			{
				bHasStones = true;
				if (bCaster)
				{
					MinCasterStones = FMath::Min(MinCasterStones, Drop.Count);
				}
				else
				{
					MinMeleeStones = FMath::Min(MinMeleeStones, Drop.Count);
				}
			}
			else if (LXJItems::IsEquipment(Drop.ItemId))
			{
				bHasEquipment = true;
			}
		}

		if (!TestTrue(TEXT("spirit stones are guaranteed"), bHasStones))
		{
			return false;
		}
		if (bHasEquipment)
		{
			++RollsWithEquipment;
		}
	}

	// The table must not be all-or-nothing: over 200 rolls equipment shows up, but not always.
	TestTrue(TEXT("equipment drops sometimes"), RollsWithEquipment > 0);
	TestTrue(TEXT("equipment is not guaranteed"), RollsWithEquipment < 200);
	TestTrue(TEXT("casters carry at least 6 stones"), MinCasterStones >= 6);
	TestTrue(TEXT("melee carries at least 4 stones"), MinMeleeStones >= 4);

	return true;
}

// Bag: stacking into one line, spilling into the next, and refusing when full.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJInventoryStackingTest, "LingXuJie.Inventory.Stacking",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJInventoryStackingTest::RunTest(const FString& Parameters)
{
	const FName Stone = LXJItems::SpiritStoneId();
	ULXJInventoryComponent* Bag = NewObject<ULXJInventoryComponent>(GetTransientPackage());

	TestEqual(TEXT("starts empty"), Bag->GetUsedSlots(), 0);

	TestTrue(TEXT("adding works"), Bag->AddItem(Stone, 5));
	TestEqual(TEXT("five in one stack"), Bag->GetItemCount(Stone), 5);
	TestEqual(TEXT("one slot used"), Bag->GetUsedSlots(), 1);
	TestEqual(TEXT("stack count readable"), Bag->GetStack(0).Count, 5);

	// Crossing the stack cap spills into a second slot instead of overflowing.
	TestTrue(TEXT("bulk add works"), Bag->AddItem(Stone, ULXJInventoryComponent::MaxStack));
	TestEqual(TEXT("total is stacked"), Bag->GetItemCount(Stone), 5 + ULXJInventoryComponent::MaxStack);
	TestEqual(TEXT("two slots used"), Bag->GetUsedSlots(), 2);

	// A second item type gets its own line.
	TestTrue(TEXT("equipment add works"), Bag->AddItem(FName(SwordId), 1));
	TestEqual(TEXT("three slots used"), Bag->GetUsedSlots(), 3);

	// Unknown ids are rejected instead of making junk entries.
	TestFalse(TEXT("unknown item rejected"), Bag->AddItem(FName(TEXT("ghost_item")), 1));

	// Fill the bag completely and check the refusal is clean.
	for (int32 Index = Bag->GetUsedSlots(); Index < ULXJInventoryComponent::MaxSlots; ++Index)
	{
		Bag->AddItem(Stone, ULXJInventoryComponent::MaxStack);
	}
	TestEqual(TEXT("bag is full"), Bag->GetUsedSlots(), ULXJInventoryComponent::MaxSlots);
	TestFalse(TEXT("full bag refuses a new item"), Bag->AddItem(FName(BetterSwordId), 1));

	return true;
}

// Equipment: wearing pushes the delta into health/combat, unwearing takes it back.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJInventoryEquipTest, "LingXuJie.Inventory.Equip",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJInventoryEquipTest::RunTest(const FString& Parameters)
{
	ULXJHealthComponent* Health = NewObject<ULXJHealthComponent>(GetTransientPackage());
	ULXJCombatComponent* Combat = NewObject<ULXJCombatComponent>(GetTransientPackage());
	ULXJInventoryComponent* Bag = NewObject<ULXJInventoryComponent>(GetTransientPackage());
	Health->MaxHealth = 300.f;
	Health->ResetHealth();
	Bag->SetStatTargets(Health, Combat);

	Bag->AddItem(FName(SwordId), 1);
	const int32 SwordSlot = 0;
	TestTrue(TEXT("equipping the sword works"), Bag->EquipFromSlot(SwordSlot));
	TestEqual(TEXT("sword is worn"), Bag->GetEquippedId(ELXJItemType::Weapon), FName(SwordId));
	TestEqual(TEXT("sword left the bag"), Bag->GetItemCount(FName(SwordId)), 0);
	TestTrue(TEXT("damage bonus applied"), Combat->GetAttackPercent() > 0.f);
	TestEqual(TEXT("health untouched by a weapon"), Health->GetMaxHealth(), 300.f);

	// Wearing armour raises the health cap and tops up by the same amount.
	Bag->AddItem(FName(ArmorId), 1);
	const int32 ArmorSlot = Bag->GetUsedSlots() - 1;
	TestTrue(TEXT("equipping the armour works"), Bag->EquipFromSlot(ArmorSlot));
	TestEqual(TEXT("armour is worn"), Bag->GetEquippedId(ELXJItemType::Armor), FName(ArmorId));
	// LXJ-664: jade_armor 23000 轻罗衣 Life=72 (DT_Item) replaces the old prototype 60.
	TestEqual(TEXT("health cap grew"), Health->GetMaxHealth(), 372.f);
	TestEqual(TEXT("current health followed the cap"), Health->GetHealth(), 300.f);
	TestEqual(TEXT("armour adds its authoritative PhyDef"), Bag->GetDefenseBonus(), 10.f);

	// Upgrading swaps the pieces: the old sword goes back into the bag.
	const float AttackWithSword = Combat->GetAttackPercent();
	Bag->AddItem(FName(BetterSwordId), 1);
	const int32 BetterSlot = Bag->GetUsedSlots() - 1;
	TestTrue(TEXT("upgrade works"), Bag->EquipFromSlot(BetterSlot));
	TestEqual(TEXT("better sword worn"), Bag->GetEquippedId(ELXJItemType::Weapon), FName(BetterSwordId));
	TestEqual(TEXT("old sword returned to the bag"), Bag->GetItemCount(FName(SwordId)), 1);
	TestTrue(TEXT("attack grew with the upgrade"), Combat->GetAttackPercent() > AttackWithSword);

	// Unequipping removes the bonus again (and keeps the item).
	Bag->Unequip(ELXJItemType::Armor);
	TestTrue(TEXT("armour removed"), Bag->GetEquippedId(ELXJItemType::Armor).IsNone());
	TestEqual(TEXT("health cap back to base"), Health->GetMaxHealth(), 300.f);
	TestEqual(TEXT("armour is in the bag"), Bag->GetItemCount(FName(ArmorId)), 1);
	TestEqual(TEXT("defense bonus gone"), Bag->GetDefenseBonus(), 0.f);

	Bag->Unequip(ELXJItemType::Weapon);
	TestEqual(TEXT("attack bonus gone"), Combat->GetAttackPercent(), 0.f);
	TestEqual(TEXT("sword is back"), Bag->GetItemCount(FName(BetterSwordId)), 1);

	return true;
}

// LXJ-664: equipment bonuses are the DT_Item authoritative values (Life / attack min-max / PhyDef)
// and follow equip, swap and unequip steps exactly.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJInventoryAuthoritativeStatsTest, "LingXuJie.Inventory.AuthoritativeStats",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJInventoryAuthoritativeStatsTest::RunTest(const FString& Parameters)
{
	ULXJHealthComponent* Health = NewObject<ULXJHealthComponent>(GetTransientPackage());
	ULXJCombatComponent* Combat = NewObject<ULXJCombatComponent>(GetTransientPackage());
	ULXJInventoryComponent* Bag = NewObject<ULXJInventoryComponent>(GetTransientPackage());
	Health->MaxHealth = 300.f;
	Health->ResetHealth();
	Bag->SetStatTargets(Health, Combat);

	// DT_Item 11000 桃木 MeleeAttackMin/Max 14/16 -> (14+16)/2/24 = 0.625
	const float IronSwordAttack = 15.f / LXJItems::BaseWeaponAttack;
	// DT_Item 11800 玄铁 MeleeAttackMin/Max 137/149 -> (137+149)/2/24 = 5.958333...
	const float SpiritBladeAttack = 143.f / LXJItems::BaseWeaponAttack;

	// Baseline: nothing equipped, no bonus pushed.
	TestEqual(TEXT("no equipment attack"), Bag->GetAttackBonus(), 0.f);
	TestEqual(TEXT("no equipment health"), Bag->GetMaxHealthBonus(), 0.f);
	TestEqual(TEXT("no equipment defense"), Bag->GetDefenseBonus(), 0.f);
	TestEqual(TEXT("base max health"), Health->GetMaxHealth(), 300.f);

	// Equip 11000 桃木: attack bonus comes from the table; Life/PhyDef are 0 on that row.
	Bag->AddItem(FName(SwordId), 1);
	TestTrue(TEXT("equip iron_sword"), Bag->EquipFromSlot(FindBagSlot(Bag, SwordId)));
	TestEqual(TEXT("iron_sword attack bonus from DT_Item 14/16"), Bag->GetAttackBonus(), IronSwordAttack, 0.001f);
	TestEqual(TEXT("iron_sword attack pushed to combat"), Combat->GetAttackPercent(), IronSwordAttack, 0.001f);
	TestEqual(TEXT("iron_sword adds no health"), Bag->GetMaxHealthBonus(), 0.f, 0.001f);
	TestEqual(TEXT("iron_sword adds no defense"), Bag->GetDefenseBonus(), 0.f, 0.001f);
	TestEqual(TEXT("health cap unchanged by weapon"), Health->GetMaxHealth(), 300.f, 0.001f);

	// Equip 23000 轻罗衣: Life 72 -> +72 max health; PhyDef 10 -> +10 defense.
	Bag->AddItem(FName(ArmorId), 1);
	TestTrue(TEXT("equip jade_armor"), Bag->EquipFromSlot(FindBagSlot(Bag, ArmorId)));
	TestEqual(TEXT("jade_armor health bonus from Life 72"), Bag->GetMaxHealthBonus(), 72.f, 0.001f);
	TestEqual(TEXT("health cap grew by 72"), Health->GetMaxHealth(), 372.f, 0.001f);
	TestEqual(TEXT("jade_armor defense bonus from PhyDef 10"), Bag->GetDefenseBonus(), 10.f, 0.001f);
	TestEqual(TEXT("armour does not change attack"), Bag->GetAttackBonus(), IronSwordAttack, 0.001f);

	// Swap to 11800 玄铁 (137/149): the attack bonus follows the new row.
	Bag->AddItem(FName(BetterSwordId), 1);
	TestTrue(TEXT("swap to spirit_blade"), Bag->EquipFromSlot(FindBagSlot(Bag, BetterSwordId)));
	TestEqual(TEXT("spirit_blade attack bonus from DT_Item 137/149"), Bag->GetAttackBonus(), SpiritBladeAttack, 0.001f);
	TestEqual(TEXT("spirit_blade attack pushed to combat"), Combat->GetAttackPercent(), SpiritBladeAttack, 0.001f);
	TestEqual(TEXT("iron_sword returned to the bag"), Bag->GetItemCount(FName(SwordId)), 1);

	// Swap to 24000 梨花袍: Life 1656, PhyDef 287.
	Bag->AddItem(FName(TEXT("cloud_robe")), 1);
	TestTrue(TEXT("swap to cloud_robe"), Bag->EquipFromSlot(FindBagSlot(Bag, TEXT("cloud_robe"))));
	TestEqual(TEXT("cloud_robe health bonus from Life 1656"), Bag->GetMaxHealthBonus(), 1656.f, 0.001f);
	TestEqual(TEXT("health cap follows the swap"), Health->GetMaxHealth(), 1956.f, 0.001f);
	TestEqual(TEXT("cloud_robe defense bonus from PhyDef 287"), Bag->GetDefenseBonus(), 287.f, 0.001f);
	TestEqual(TEXT("jade_armor returned to the bag"), Bag->GetItemCount(FName(ArmorId)), 1);

	// Unequip removes each bonus again (weapon first: defense stays while armour is worn).
	Bag->Unequip(ELXJItemType::Weapon);
	TestEqual(TEXT("attack bonus gone after unequip"), Bag->GetAttackBonus(), 0.f, 0.001f);
	TestEqual(TEXT("combat attack back to zero"), Combat->GetAttackPercent(), 0.f, 0.001f);
	TestEqual(TEXT("defense kept while armour is worn"), Bag->GetDefenseBonus(), 287.f, 0.001f);
	Bag->Unequip(ELXJItemType::Armor);
	TestEqual(TEXT("health bonus gone after unequip"), Bag->GetMaxHealthBonus(), 0.f, 0.001f);
	TestEqual(TEXT("health cap back to base"), Health->GetMaxHealth(), 300.f, 0.001f);
	TestEqual(TEXT("defense bonus gone after unequip"), Bag->GetDefenseBonus(), 0.f, 0.001f);

	return true;
}

// Auto-equip (the stand-in for a bag UI) only upgrades, never downgrades.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJInventoryAutoEquipTest, "LingXuJie.Inventory.AutoEquip",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJInventoryAutoEquipTest::RunTest(const FString& Parameters)
{
	ULXJHealthComponent* Health = NewObject<ULXJHealthComponent>(GetTransientPackage());
	ULXJCombatComponent* Combat = NewObject<ULXJCombatComponent>(GetTransientPackage());
	ULXJInventoryComponent* Bag = NewObject<ULXJInventoryComponent>(GetTransientPackage());
	Health->MaxHealth = 300.f;
	Health->ResetHealth();
	Bag->SetStatTargets(Health, Combat);

	Bag->AddItem(FName(SwordId), 1);
	TestTrue(TEXT("wears an empty weapon slot"), Bag->TryAutoEquip(FName(SwordId)));

	Bag->AddItem(FName(BetterSwordId), 1);
	TestTrue(TEXT("upgrades to the better sword"), Bag->TryAutoEquip(FName(BetterSwordId)));

	Bag->AddItem(FName(SwordId), 1);
	TestFalse(TEXT("refuses to downgrade"), Bag->TryAutoEquip(FName(SwordId)));
	TestEqual(TEXT("better sword still worn"), Bag->GetEquippedId(ELXJItemType::Weapon), FName(BetterSwordId));

	TestFalse(TEXT("materials are never worn"), Bag->TryAutoEquip(LXJItems::SpiritStoneId()));
	TestFalse(TEXT("unknown ids are refused"), Bag->TryAutoEquip(FName(TEXT("ghost_item"))));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
