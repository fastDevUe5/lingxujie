#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/DataTable.h"
#include "LXJCharMakeTable.h"
#include "LXJCharacterDef.h"
#include "LXJCreationWidget.h"
#include "LXJProgressComponent.h"

// The imported table is the contract between the panel, preview and new-character handoff.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationOptionTableTest, "LingXuJie.Creation.OptionTable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationOptionTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/UI/DT_CharMakeOptions.DT_CharMakeOptions"));
	if (!TestNotNull(TEXT("creation option table loads"), Table))
	{
		return false;
	}

	TMap<FName, int32> Counts;
	for (const TPair<FName, uint8*>& Entry : Table->GetRowMap())
	{
		const FCharMakeOptionRow* Row = Table->FindRow<FCharMakeOptionRow>(Entry.Key, TEXT("CreationOptionTableTest"), false);
		if (TestNotNull(TEXT("row uses FCharMakeOptionRow"), Row))
		{
			Counts.FindOrAdd(Row->Group)++;
		}
	}

	TestEqual(TEXT("all 42 client options are present"), Table->GetRowMap().Num(), 42);
	TestEqual(TEXT("all eight client groups are present"), Counts.Num(), 8);
	for (const FName Group : { FName(TEXT("man_hair")), FName(TEXT("woman_hair")),
		FName(TEXT("man_face")), FName(TEXT("woman_face")) })
	{
		TestEqual(FString::Printf(TEXT("%s has eight options"), *Group.ToString()), Counts.FindRef(Group), 8);
	}
	TestEqual(TEXT("two sexes"), Counts.FindRef(FName(TEXT("sex"))), 2);
	TestEqual(TEXT("six starting weapons"), Counts.FindRef(FName(TEXT("weapon"))), 6);
	TestEqual(TEXT("one fixed cloth option"), Counts.FindRef(FName(TEXT("cloth"))), 1);
	TestEqual(TEXT("one fixed boot option"), Counts.FindRef(FName(TEXT("boot"))), 1);

	const FCharMakeOptionRow* WomanHair = Table->FindRow<FCharMakeOptionRow>(FName(TEXT("woman_hair_00")), TEXT("CreationOptionTableTest"), false);
	TestNotNull(TEXT("female hair row exists"), WomanHair);
	if (WomanHair)
	{
		TestEqual(TEXT("female labels come from the client table"), WomanHair->Label, FString(TEXT("双办甜甜1")));
		TestTrue(TEXT("unimported female meshes do not claim an asset"), WomanHair->AssetPath.IsEmpty());
	}
	const FCharMakeOptionRow* Weapon = Table->FindRow<FCharMakeOptionRow>(FName(TEXT("weapon_05")), TEXT("CreationOptionTableTest"), false);
	TestNotNull(TEXT("sixth weapon exists"), Weapon);
	if (Weapon)
	{
		TestEqual(TEXT("weapon keeps the client item id"), Weapon->Value, 22050);
	}
	return true;
}

// Sex changes reset only the dependent appearance choices, matching ReplaceCharMakeInfo.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationSexSwitchTest, "LingXuJie.Creation.SexSwitchResetsAppearance",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationSexSwitchTest::RunTest(const FString& Parameters)
{
	FLXJCharacterDef Def;
	Def.SetName(TEXT("少侠"));
	Def.Hair = 7;
	Def.Face = 6;
	Def.Weapon = 3;
	Def.Height = 0.2f;
	Def.Build = 0.8f;

	Def.SetSex(1);
	TestEqual(TEXT("sex changed"), Def.Sex, static_cast<uint8>(1));
	TestEqual(TEXT("hair reset"), Def.Hair, static_cast<uint8>(0));
	TestEqual(TEXT("face reset"), Def.Face, static_cast<uint8>(0));
	TestEqual(TEXT("weapon preserved"), Def.Weapon, static_cast<uint8>(3));
	TestEqual(TEXT("height preserved"), Def.Height, 0.2f);
	TestEqual(TEXT("build preserved"), Def.Build, 0.8f);
	TestEqual(TEXT("female hair group selected"), FLXJCharacterDef::HairGroup(Def.Sex), FName(TEXT("woman_hair")));
	TestEqual(TEXT("female face group selected"), FLXJCharacterDef::FaceGroup(Def.Sex), FName(TEXT("woman_face")));

	Def.Hair = 4;
	Def.Face = 2;
	Def.SetSex(1);
	TestEqual(TEXT("reselecting the same sex preserves hair"), Def.Hair, static_cast<uint8>(4));
	TestEqual(TEXT("reselecting the same sex preserves face"), Def.Face, static_cast<uint8>(2));

	Def.SetSex(0);
	TestEqual(TEXT("switching back resets hair"), Def.Hair, static_cast<uint8>(0));
	TestEqual(TEXT("switching back resets face"), Def.Face, static_cast<uint8>(0));
	TestEqual(TEXT("male hair group selected"), FLXJCharacterDef::HairGroup(Def.Sex), FName(TEXT("man_hair")));
	TestEqual(TEXT("male face group selected"), FLXJCharacterDef::FaceGroup(Def.Sex), FName(TEXT("man_face")));

	// The panel's public setter must obey the same rule, not restore the old indices after SetSex resets them.
	ULXJCreationWidget* Widget = NewObject<ULXJCreationWidget>();
	Widget->SetSelection(0, 7, 6, 3);
	Widget->SetSelection(1, 7, 6, 3);
	const FLXJCharacterDef Female = Widget->GetDefinition();
	TestEqual(TEXT("widget sex switch resets hair"), Female.Hair, static_cast<uint8>(0));
	TestEqual(TEXT("widget sex switch resets face"), Female.Face, static_cast<uint8>(0));
	TestEqual(TEXT("widget sex switch preserves weapon"), Female.Weapon, static_cast<uint8>(3));
	Widget->SetSelection(1, 4, 2, 3);
	TestEqual(TEXT("widget same-sex selection keeps requested hair"), Widget->GetDefinition().Hair, static_cast<uint8>(4));
	TestEqual(TEXT("widget same-sex selection keeps requested face"), Widget->GetDefinition().Face, static_cast<uint8>(2));
	return true;
}

// Name canonicalisation and the client's 0.9..1.1 scale conversion stay pure and testable.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationDefinitionTest, "LingXuJie.Creation.Definition",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationDefinitionTest::RunTest(const FString& Parameters)
{
	FLXJCharacterDef Def;
	TestFalse(TEXT("default empty name cannot commit"), Def.HasValidName());
	Def.SetName(TEXT("  \t"));
	TestFalse(TEXT("whitespace-only name cannot commit"), Def.HasValidName());
	Def.SetName(TEXT("  少侠  "));
	TestTrue(TEXT("non-empty name can commit"), Def.HasValidName());
	TestEqual(TEXT("surrounding whitespace is removed"), Def.Name, FString(TEXT("少侠")));

	TestTrue(TEXT("default height scale is one"), FMath::IsNearlyEqual(Def.HeightScale(), 1.f));
	TestTrue(TEXT("default build scale is one"), FMath::IsNearlyEqual(Def.BuildScale(), 1.f));
	Def.Height = -2.f;
	Def.Build = 2.f;
	TestTrue(TEXT("height clamps to client minimum"), FMath::IsNearlyEqual(Def.HeightScale(), 0.9f));
	TestTrue(TEXT("build clamps to client maximum"), FMath::IsNearlyEqual(Def.BuildScale(), 1.1f));

	// LXJ-599: roster level defaults to the world progress start level and formats like the reference list.
	static_assert(FLXJCharacterDef::MaxLevel == ULXJProgressComponent::LevelCap, "roster level cap must mirror the progress component");
	TestEqual(TEXT("new roster character starts at level 1"), Def.Level, 1);
	TestEqual(TEXT("default slot label uses level 1"), Def.SelectSlotLabel(), FString(TEXT("[Lv 1] 少侠")));
	Def.Level = 54;
	TestEqual(TEXT("two-digit level has no padding"), Def.SelectSlotLabel(), FString(TEXT("[Lv54] 少侠")));
	TestTrue(TEXT("log string carries the level"), Def.ToLogString().Contains(TEXT("level=54")));
	Def.Level = 5;
	TestEqual(TEXT("single-digit level is right-aligned with a space"), Def.SelectSlotLabel(), FString(TEXT("[Lv 5] 少侠")));
	Def.Level = 0;
	TestEqual(TEXT("level below 1 clamps to 1"), Def.SelectSlotLabel(), FString(TEXT("[Lv 1] 少侠")));
	TestEqual(TEXT("ClampedLevel returns 1 for 0"), Def.ClampedLevel(), 1);
	Def.Level = 99;
	TestEqual(TEXT("level above the cap clamps to 60"), Def.SelectSlotLabel(), FString(TEXT("[Lv60] 少侠")));
	TestEqual(TEXT("ClampedLevel returns 60 for 99"), Def.ClampedLevel(), 60);
	Def.Level = 26;
	TestEqual(TEXT("ClampedLevel preserves an in-range value"), Def.ClampedLevel(), 26);
	return true;
}

// LXJ-488: the panel's name box and sliders feed the same definition the buttons/Enhanced Input use.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCreationPanelStateTest, "LingXuJie.Creation.PanelState",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCreationPanelStateTest::RunTest(const FString& Parameters)
{
	ULXJCreationWidget* Widget = NewObject<ULXJCreationWidget>();
	TestFalse(TEXT("a new panel starts with an empty name"), Widget->GetDefinition().HasValidName());
	TestEqual(TEXT("empty name is not committed"), Widget->TryCommit(), false);

	Widget->SetName(TEXT("  少侠  "));
	TestEqual(TEXT("set name reaches the definition"), Widget->GetDefinition().Name, FString(TEXT("少侠")));
	TestTrue(TEXT("trimmed name can commit"), Widget->GetDefinition().HasValidName());

	Widget->SetName(TEXT(" \t "));
	TestFalse(TEXT("whitespace-only name cannot commit"), Widget->GetDefinition().HasValidName());
	TestEqual(TEXT("whitespace-only name is not committed"), Widget->TryCommit(), false);

	Widget->SetHeight(-1.f);
	TestTrue(TEXT("height slider clamps to 0"), FMath::IsNearlyEqual(Widget->GetDefinition().Height, 0.f));
	TestTrue(TEXT("height 0 is scale 0.9"), FMath::IsNearlyEqual(Widget->GetDefinition().HeightScale(), 0.9f));
	Widget->SetHeight(2.f);
	TestTrue(TEXT("height slider clamps to 1"), FMath::IsNearlyEqual(Widget->GetDefinition().Height, 1.f));
	TestTrue(TEXT("height 1 is scale 1.1"), FMath::IsNearlyEqual(Widget->GetDefinition().HeightScale(), 1.1f));
	Widget->SetBuild(0.75f);
	TestTrue(TEXT("build slider stores its value"), FMath::IsNearlyEqual(Widget->GetDefinition().Build, 0.75f));
	TestTrue(TEXT("build 0.75 is scale 1.05"), FMath::IsNearlyEqual(Widget->GetDefinition().BuildScale(), 1.05f));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
