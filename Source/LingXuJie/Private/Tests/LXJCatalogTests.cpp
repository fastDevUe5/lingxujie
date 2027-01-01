// P3-02 offline shape-only catalog tests (LXJ-719).
// Official Unreal automation framework; no reflected types are introduced here.

#include "Misc/AutomationTest.h"

#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Blueprint/UserWidget.h"
#include "Dom/JsonObject.h"
#include "LXJCatalog.h"
#include "LXJOriginalPanelWidget.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	const TCHAR* const P3UiClassPath = TEXT("/Game/OriginalClient/P3/ui/WBP_P3Catalog.WBP_P3Catalog_C");

	FString ProjectFile(const TCHAR* Relative)
	{
		return FPaths::Combine(FPaths::ProjectDir(), Relative);
	}

	bool ParseJsonFile(const FString& Path, TSharedPtr<FJsonObject>& Out)
	{
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			return false;
		}
		TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		return FJsonSerializer::Deserialize(Reader, Out) && Out.IsValid();
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCatalogStagingShapeTest, "LingXuJie.OfflineCatalog.StagingShapeOnly",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCatalogStagingShapeTest::RunTest(const FString& Parameters)
{
	FLXJCatalogDocument Doc;
	FString Error;
	const bool bLoaded = LXJCatalog::LoadProjectStaging(Doc, Error);
	TestTrue(TEXT("staging loads"), bLoaded);
	if (!bLoaded)
	{
		AddError(Error);
		return false;
	}
	TestTrue(TEXT("staging_only"), Doc.bStagingOnly);
	TestFalse(TEXT("column_identity_proven false"), Doc.bColumnIdentityProven);
	TestEqual(TEXT("source_sha256 length"), Doc.SourceSha256.Len(), 64);
	TestEqual(TEXT("holdout count"), Doc.HoldoutIds.Num(), 4);
	TestTrue(TEXT("holdout C03-H1"), Doc.HoldoutIds.Contains(TEXT("C03-H1")));
	TestTrue(TEXT("holdout C03-H4"), Doc.HoldoutIds.Contains(TEXT("C03-H4")));
	TestEqual(TEXT("display field count"), Doc.DisplayFields.Num(), 7);
	TestEqual(TEXT("table count"), Doc.Entries.Num(), 110);
	TestEqual(TEXT("uniform width tables"), Doc.UniformWidthCount, 87);
	TestEqual(TEXT("varying width tables"), Doc.VaryingWidthCount, 23);

	// Group census from c03-shape-source-2026.json (same 4 groups as the 2025 recon).
	TestEqual(TEXT("Resource tables"), Doc.GroupCounts.FindRef(TEXT("Resource")), 66);
	TestEqual(TEXT("Resource/Client tables"), Doc.GroupCounts.FindRef(TEXT("Resource/Client")), 32);
	TestEqual(TEXT("Resource/InsDungeonScript tables"), Doc.GroupCounts.FindRef(TEXT("Resource/InsDungeonScript")), 6);
	TestEqual(TEXT("Resource/QuestScript tables"), Doc.GroupCounts.FindRef(TEXT("Resource/QuestScript")), 6);

	// First entry facts (LogicalPath sorted staging).
	if (Doc.Entries.Num() > 0)
	{
		TestEqual(TEXT("first logical_path"), Doc.Entries[0].LogicalPath, FString(TEXT("Resource/AbilityBaseInfo_N.bin")));
		TestEqual(TEXT("first type"), Doc.Entries[0].Type, int64(9630));
		TestEqual(TEXT("first rows"), Doc.Entries[0].Rows, int64(68));
	}

	// Raw staging must not carry column names or gameplay values.
	FString Raw;
	TestTrue(TEXT("staging raw readable"), FFileHelper::LoadFileToString(Raw, *ProjectFile(LXJCatalog::StagingRelPath)));
	TestFalse(TEXT("no named_columns in staging"), Raw.Contains(TEXT("named_columns")));
	TestFalse(TEXT("no gameplay_values in staging"), Raw.Contains(TEXT("gameplay_values")));

	// Profiled field is intentionally not a display field.
	for (int32 Field = 0; Field < LXJCatalog::ExpectedFieldCount; ++Field)
	{
		TestNotNull(TEXT("field name present"), LXJCatalog::FieldName(Field));
		TestFalse(TEXT("profiled not displayed"), FString(LXJCatalog::FieldName(Field)) == TEXT("profiled"));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCatalogGroupingTest, "LingXuJie.OfflineCatalog.GroupingAndNullColumns",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCatalogGroupingTest::RunTest(const FString& Parameters)
{
	FLXJCatalogDocument Doc;
	FString Error;
	if (!LXJCatalog::LoadProjectStaging(Doc, Error))
	{
		AddError(Error);
		return false;
	}
	TSet<FString> Paths;
	int32 NullShown = 0;
	for (const FLXJCatalogEntry& Entry : Doc.Entries)
	{
		TestFalse(TEXT("logical_path unique"), Paths.Contains(Entry.LogicalPath));
		Paths.Add(Entry.LogicalPath);
		TestTrue(TEXT("group is directory part"), LXJCatalog::GroupOf(Entry.LogicalPath) == Entry.LogicalPath.Left(Entry.LogicalPath.Find(TEXT("/"), ESearchCase::CaseSensitive, ESearchDir::FromEnd)));
		if (Entry.bUniformColumnsNull)
		{
			TestEqual(TEXT("null columns shown as null"), LXJCatalog::FormatField(Entry, 4), FString(TEXT("uniform_columns=null")));
			++NullShown;
		}
		else
		{
			TestTrue(TEXT("uniform columns shown as number"), LXJCatalog::FormatField(Entry, 4).StartsWith(TEXT("uniform_columns=")));
			TestFalse(TEXT("uniform columns not null"), LXJCatalog::FormatField(Entry, 4) == TEXT("uniform_columns=null"));
		}
		TestTrue(TEXT("logical_path field"), LXJCatalog::FormatField(Entry, 0) == TEXT("logical_path=") + Entry.LogicalPath);
		TestTrue(TEXT("rows field numeric"), LXJCatalog::FormatField(Entry, 3).StartsWith(TEXT("rows=")));
	}
	TestEqual(TEXT("null columns count"), NullShown, 23);

	// Groups sorted with "" first then lexicographic, counts sum to 110.
	int32 GroupSum = 0;
	FString Previous;
	bool bFirst = true;
	for (const FString& Group : Doc.Groups)
	{
		if (!bFirst)
		{
			TestTrue(TEXT("groups sorted"), Previous < Group);
		}
		bFirst = false;
		Previous = Group;
		GroupSum += Doc.GroupCounts.FindRef(Group);
	}
	TestEqual(TEXT("group sum"), GroupSum, 110);
	TestEqual(TEXT("group header count"), Doc.Groups.Num(), 4);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCatalogReadOnlyOfflineTest, "LingXuJie.OfflineCatalog.ReadOnlyOfflineConstraints",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCatalogReadOnlyOfflineTest::RunTest(const FString& Parameters)
{
	const FString Hint = LXJCatalog::HintText();
	// "仅目录形状；列语义未证；未接入玩法数据；离线只读（无网络）"
	TestTrue(TEXT("hint says shape only"), Hint.Contains(TEXT("\u4EC5\u76EE\u5F55\u5F62\u72B6")));
	TestTrue(TEXT("hint says columns unproven"), Hint.Contains(TEXT("\u5217\u8BED\u4E49\u672A\u8BC1")));
	TestTrue(TEXT("hint says not connected to gameplay"), Hint.Contains(TEXT("\u672A\u63A5\u5165\u73A9\u6CD5\u6570\u636E")));
	TestTrue(TEXT("hint says offline read-only"), Hint.Contains(TEXT("\u79BB\u7EBF\u53EA\u8BFB")));

	const TCHAR* Sources[] = {
		TEXT("Source/LingXuJie/LXJCatalog.h"),
		TEXT("Source/LingXuJie/LXJCatalog.cpp"),
		TEXT("Source/LingXuJie/LXJOriginalPanelWidget.cpp"),
		TEXT("Tools/original_import/ue_p3_catalog_build.py"),
		TEXT("Tools/original_import/ue_p3_catalog_readback.py"),
	};
	const TCHAR* Forbidden[] = {
		TEXT("http://"), TEXT("https://"), TEXT("FSocket"), TEXT("FHttpModule"), TEXT("WinHttp"),
		TEXT("InternetAddr"), TEXT("urllib"), TEXT("socket.socket"), TEXT("requests.get"), TEXT("requests.post"),
	};
	for (const TCHAR* Source : Sources)
	{
		FString Text;
		TestTrue(FString::Printf(TEXT("source readable: %s"), Source), FFileHelper::LoadFileToString(Text, *ProjectFile(Source)));
		for (const TCHAR* Token : Forbidden)
		{
			TestFalse(FString::Printf(TEXT("%s has no network token %s"), Source, Token), Text.Contains(Token));
		}
		TestFalse(FString::Printf(TEXT("%s has no named_columns field"), Source), Text.Contains(TEXT("named_columns")));
		TestFalse(FString::Printf(TEXT("%s has no gameplay_values field"), Source), Text.Contains(TEXT("gameplay_values")));
	}
	// The audit tool itself names the forbidden tokens in order to reject them; it must still be
	// free of network code.
	{
		FString ToolText;
		TestTrue(TEXT("p3_catalog.py readable"), FFileHelper::LoadFileToString(ToolText, *ProjectFile(TEXT("Tools/original_import/p3_catalog.py"))));
		for (const TCHAR* Token : Forbidden)
		{
			TestFalse(FString::Printf(TEXT("p3_catalog.py has no network token %s"), Token), ToolText.Contains(Token));
		}
	}

	// The build/readback python must not create C03 DataTable assets.
	const TCHAR* BuilderSources[] = {
		TEXT("Tools/original_import/ue_p3_catalog_build.py"),
		TEXT("Tools/original_import/ue_p3_catalog_readback.py"),
	};
	for (const TCHAR* Source : BuilderSources)
	{
		FString Text;
		FFileHelper::LoadFileToString(Text, *ProjectFile(Source));
		TestFalse(FString::Printf(TEXT("%s creates no DataTable"), Source), Text.Contains(TEXT("DataTableFactory")));
		TestFalse(FString::Printf(TEXT("%s has no FillDataTable"), Source), Text.Contains(TEXT("FillDataTable")));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCatalogUmgTreeTest, "LingXuJie.OfflineCatalog.UmgTreeMatchesStaging",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCatalogUmgTreeTest::RunTest(const FString& Parameters)
{
	FLXJCatalogDocument Doc;
	FString Error;
	if (!LXJCatalog::LoadProjectStaging(Doc, Error))
	{
		AddError(Error);
		return false;
	}
	UClass* WidgetClass = LoadClass<UUserWidget>(nullptr, P3UiClassPath);
	TestNotNull(TEXT("WBP_P3Catalog generated class loads"), WidgetClass);
	if (!WidgetClass)
	{
		return false;
	}
	const FString Text = ULXJOriginalPanelLibrary::ReadPanelStaticTree(WidgetClass);
	TSharedPtr<FJsonObject> Root;
	TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
	TestTrue(TEXT("readback json parses"), FJsonSerializer::Deserialize(Reader, Root) && Root.IsValid());
	if (!Root.IsValid())
	{
		return false;
	}
	TestEqual(TEXT("root widget"), Root->GetStringField(TEXT("root_widget")), FString(TEXT("P3Root")));
	TestEqual(TEXT("root class"), Root->GetStringField(TEXT("root_class")), FString(TEXT("CanvasPanel")));
	// 1 CanvasPanel + 1 ScrollBox + 1 VerticalBox + 2 hint/title + 4 headers + 110 rows + 770 cells
	TestEqual(TEXT("widget count"), static_cast<int32>(Root->GetNumberField(TEXT("widget_count"))), 889);

	TMap<FString, FString> Texts;
	TMap<FString, FString> Classes;
	TMap<FString, FString> Parents;
	const TArray<TSharedPtr<FJsonValue>>& Widgets = Root->GetArrayField(TEXT("widgets"));
	for (const TSharedPtr<FJsonValue>& Value : Widgets)
	{
		const TSharedPtr<FJsonObject> Widget = Value->AsObject();
		if (!Widget.IsValid())
		{
			continue;
		}
		const FString Name = Widget->GetStringField(TEXT("name"));
		Texts.Add(Name, Widget->GetStringField(TEXT("text")));
		Classes.Add(Name, Widget->GetStringField(TEXT("class")));
		Parents.Add(Name, Widget->GetStringField(TEXT("parent")));
		for (const FString& Forbidden : { FString(TEXT("named_columns")), FString(TEXT("gameplay_values")), FString(TEXT("column_name")) })
		{
			TestFalse(TEXT("no forbidden token in widget name"), Name.Contains(Forbidden));
			TestFalse(TEXT("no forbidden token in widget text"), Widget->GetStringField(TEXT("text")).Contains(Forbidden));
		}
	}

	TestEqual(TEXT("hint widget text"), Texts.FindRef(TEXT("P3Hint")), LXJCatalog::HintText());
	TestEqual(TEXT("title widget text"), Texts.FindRef(TEXT("P3Title")), LXJCatalog::TitleText());
	TestEqual(TEXT("root class"), Classes.FindRef(TEXT("P3Root")), FString(TEXT("CanvasPanel")));
	TestEqual(TEXT("scroll parent"), Parents.FindRef(TEXT("P3Scroll")), FString(TEXT("P3Root")));

	// Group headers.
	TestEqual(TEXT("group header count"), Doc.Groups.Num(), 4);
	for (int32 GroupIndex = 0; GroupIndex < Doc.Groups.Num(); ++GroupIndex)
	{
		const FString& Group = Doc.Groups[GroupIndex];
		const FString HeaderName = FString::Printf(TEXT("P3G%02d"), GroupIndex);
		const FString Expected = FString::Printf(TEXT("group=%s; tables=%d"), *Group, Doc.GroupCounts.FindRef(Group));
		TestEqual(FString::Printf(TEXT("group header %s"), *HeaderName), Texts.FindRef(HeaderName), Expected);
		TestEqual(FString::Printf(TEXT("group header parent %s"), *HeaderName), Parents.FindRef(HeaderName), FString(TEXT("P3List")));
	}

	// Every entry row exists with exactly 7 field cells whose text matches staging.
	for (int32 EntryIndex = 0; EntryIndex < Doc.Entries.Num(); ++EntryIndex)
	{
		const FLXJCatalogEntry& Entry = Doc.Entries[EntryIndex];
		const FString RowName = FString::Printf(TEXT("P3R%03d"), EntryIndex);
		TestEqual(FString::Printf(TEXT("row class %s"), *RowName), Classes.FindRef(RowName), FString(TEXT("HorizontalBox")));
		TestEqual(FString::Printf(TEXT("row parent %s"), *RowName), Parents.FindRef(RowName), FString(TEXT("P3List")));
		for (int32 Field = 0; Field < LXJCatalog::ExpectedFieldCount; ++Field)
		{
			const FString CellName = FString::Printf(TEXT("P3E%03d_F%d"), EntryIndex, Field);
			TestEqual(FString::Printf(TEXT("cell text %s"), *CellName), Texts.FindRef(CellName), LXJCatalog::FormatField(Entry, Field));
			TestEqual(FString::Printf(TEXT("cell class %s"), *CellName), Classes.FindRef(CellName), FString(TEXT("TextBlock")));
			TestEqual(FString::Printf(TEXT("cell parent %s"), *CellName), Parents.FindRef(CellName), RowName);
		}
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJCatalogNoDataTableTest, "LingXuJie.OfflineCatalog.NoC03DataTableAndHoldouts",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJCatalogNoDataTableTest::RunTest(const FString& Parameters)
{
	FAssetRegistryModule& Module = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry"));
	IAssetRegistry& Registry = Module.Get();
	TArray<FAssetData> P3Assets;
	Registry.GetAssetsByPath(FName(TEXT("/Game/OriginalClient/P3")), P3Assets, true, false);
	int32 DataTables = 0;
	TArray<FString> P3Names;
	for (const FAssetData& Asset : P3Assets)
	{
		const FString ClassName = Asset.AssetClassPath.GetAssetName().ToString();
		P3Names.Add(Asset.AssetName.ToString() + TEXT(":") + ClassName);
		if (ClassName == TEXT("DataTable"))
		{
			++DataTables;
		}
	}
	TestEqual(TEXT("no C03 DataTable assets"), DataTables, 0);
	TestEqual(TEXT("exactly one P3 asset"), P3Assets.Num(), 1);
	TestTrue(TEXT("only WBP_P3Catalog WidgetBlueprint"), P3Names.Contains(TEXT("WBP_P3Catalog:WidgetBlueprint")));

	// Existing P2 UI assets stay present and untouched by this card.
	TArray<FAssetData> P2Assets;
	Registry.GetAssetsByPath(FName(TEXT("/Game/OriginalClient/P2/ui")), P2Assets, false, false);
	TArray<FString> P2Names;
	for (const FAssetData& Asset : P2Assets)
	{
		P2Names.Add(Asset.AssetName.ToString() + TEXT(":") + Asset.AssetClassPath.GetAssetName().ToString());
	}
	P2Names.Sort();
	TestEqual(TEXT("P2 UI asset count"), P2Names.Num(), 2);
	TestTrue(TEXT("P2 DT present"), P2Names.Contains(TEXT("DT_P2UIPanel:DataTable")));
	TestTrue(TEXT("P2 WBP present"), P2Names.Contains(TEXT("WBP_P2UIPanel:WidgetBlueprint")));

	// B01-B10 remain needs_owner / runtime_admitted=false.
	TSharedPtr<FJsonObject> BDoc;
	TestTrue(TEXT("b-needs-owner readable"), ParseJsonFile(ProjectFile(TEXT("Docs/recon/b-needs-owner.json")), BDoc));
	if (BDoc.IsValid())
	{
		const TArray<TSharedPtr<FJsonValue>>& Entries = BDoc->GetArrayField(TEXT("entries"));
		TestEqual(TEXT("B entries"), Entries.Num(), 10);
		int32 Unapproved = 0;
		for (const TSharedPtr<FJsonValue>& Value : Entries)
		{
			const TSharedPtr<FJsonObject> Entry = Value->AsObject();
			if (!Entry.IsValid() || Entry->GetStringField(TEXT("status")) != TEXT("needs_owner") || Entry->GetBoolField(TEXT("runtime_admitted")))
			{
				++Unapproved;
			}
		}
		TestEqual(TEXT("unapproved B claims"), Unapproved, 0);
	}

	// Consumer contracts cover C01/C02 only: zero C03 column consumers.
	TSharedPtr<FJsonObject> CDoc;
	TestTrue(TEXT("consumer-contracts readable"), ParseJsonFile(ProjectFile(TEXT("Docs/recon/consumer-contracts.json")), CDoc));
	if (CDoc.IsValid())
	{
		const TSharedPtr<FJsonObject>* Contracts = nullptr;
		TestTrue(TEXT("contracts present"), CDoc->TryGetObjectField(TEXT("contracts"), Contracts) && Contracts && Contracts->IsValid());
		if (Contracts && Contracts->IsValid())
		{
			TestFalse(TEXT("no C03 consumer contract"), (*Contracts)->HasField(TEXT("C03")));
		}
	}
	return true;
}
