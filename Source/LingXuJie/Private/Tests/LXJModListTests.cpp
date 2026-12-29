#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJModList.h"
#include "LXJModListTable.h"
#include "Engine/DataTable.h"

// LXJ-647: the three imported DataTable assets are the contract: the entry lines of the fixed
// CN2025 client's Resource/Client/ModList_M.bin, ModList_W.bin (855 entries each) and
// ModList_T.bin (42 entries). Source line 1 is a .chx header (man.chx / woman.chx / titan_a1.chx)
// and line 2 is the declared entry count; both are kept in the schema, neither is a DataTable row.
// Row name = decimal 0-based EntryIndex; ModFile is the single entry token verbatim including
// case and duplicates. Column names are candidate labels, not interpreted.

namespace
{
	struct FLXJModListAnchor
	{
		int32 EntryIndex;
		const TCHAR* ModFile;
	};

	struct FLXJModListExtensionCount
	{
		const TCHAR* Extension;
		int32 Count;
	};

	FString Lxj647ModListExtensionOf(const FString& File)
	{
		const int32 DotIndex = File.Find(TEXT("."), ESearchCase::CaseSensitive, ESearchDir::FromEnd);
		return DotIndex == INDEX_NONE ? FString() : File.Mid(DotIndex);
	}

	bool Lxj647CheckModListTable(
		FAutomationTestBase& Test,
		const TCHAR* TablePath,
		int32 ExpectedRows,
		int32 ExpectedDistinct,
		int32 ExpectedLengthMin,
		int32 ExpectedLengthMax,
		int32 ExpectedDupGroups,
		int32 ExpectedDupRows,
		int32 ExpectedDupMax,
		const FLXJModListAnchor* Anchors,
		int32 AnchorCount,
		const FLXJModListExtensionCount* Extensions,
		int32 ExtensionCount)
	{
		UDataTable* Table = LoadObject<UDataTable>(nullptr, TablePath);
		if (!Test.TestNotNull(*FString::Printf(TEXT("%s loads"), TablePath), Table))
		{
			return false;
		}
		Test.TestEqual(*FString::Printf(TEXT("%s row count"), TablePath),
			Table->GetRowMap().Num(), ExpectedRows);

		for (int32 AnchorIndex = 0; AnchorIndex < AnchorCount; ++AnchorIndex)
		{
			const FLXJModListAnchor& Anchor = Anchors[AnchorIndex];
			const FString RowName = FString::FromInt(Anchor.EntryIndex);
			const FLXJModListRow* Row = Table->FindRow<FLXJModListRow>(
				FName(*RowName), TEXT("LXJModListTableTest"), false);
			if (Test.TestNotNull(
				*FString::Printf(TEXT("%s row %d exists"), TablePath, Anchor.EntryIndex), Row))
			{
				Test.TestEqual(*FString::Printf(TEXT("%s row %d EntryIndex"), TablePath, Anchor.EntryIndex),
					Row->EntryIndex, Anchor.EntryIndex);
				Test.TestEqual(*FString::Printf(TEXT("%s row %d ModFile"), TablePath, Anchor.EntryIndex),
					Row->ModFile, FString(Anchor.ModFile));
			}
		}

		int32 BadRowNames = 0;
		int32 MinIndex = MAX_int32;
		int32 MaxIndex = MIN_int32;
		TSet<int32> Indices;
		TSet<FString> DistinctLower;
		TArray<FString> DistinctExactFiles;
		TArray<FString> UniqueFiles;
		TArray<int32> UniqueCounts;
		int32 LengthMin = MAX_int32;
		int32 LengthMax = MIN_int32;

		// Column 0 of the CSV (the row name) must equal the decimal EntryIndex on every row, with
		// the canonical decimal spelling preserved. Official UDataTable row lookup goes through
		// FName, whose comparisons ignore case; the exact stored spelling is asserted here.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJModListRow* Row = Table->FindRow<FLXJModListRow>(
				Pair.Key, TEXT("LXJModListTableTest"), false);
			if (!Row)
			{
				continue;
			}
			const FString ExpectedName = FString::FromInt(Row->EntryIndex);
			if (!Pair.Key.ToString().Equals(ExpectedName, ESearchCase::CaseSensitive))
			{
				++BadRowNames;
			}
			Indices.Add(Row->EntryIndex);
			MinIndex = FMath::Min(MinIndex, Row->EntryIndex);
			MaxIndex = FMath::Max(MaxIndex, Row->EntryIndex);
			DistinctLower.Add(Row->ModFile.ToLower());
			LengthMin = FMath::Min(LengthMin, Row->ModFile.Len());
			LengthMax = FMath::Max(LengthMax, Row->ModFile.Len());

			// TMap<FString, ...> and TSet<FString> compare keys case-insensitively, so the exact
			// case-sensitive distinct list and duplicate counts are built with explicit
			// ESearchCase::CaseSensitive comparisons.
			bool bExactSeen = false;
			for (const FString& Seen : DistinctExactFiles)
			{
				if (Seen.Equals(Row->ModFile, ESearchCase::CaseSensitive))
				{
					bExactSeen = true;
					break;
				}
			}
			if (!bExactSeen)
			{
				DistinctExactFiles.Add(Row->ModFile);
			}
			int32 UniqueIndex = INDEX_NONE;
			for (int32 FileIndex = 0; FileIndex < UniqueFiles.Num(); ++FileIndex)
			{
				if (UniqueFiles[FileIndex].Equals(Row->ModFile, ESearchCase::CaseSensitive))
				{
					UniqueIndex = FileIndex;
					break;
				}
			}
			if (UniqueIndex == INDEX_NONE)
			{
				UniqueFiles.Add(Row->ModFile);
				UniqueCounts.Add(1);
			}
			else
			{
				++UniqueCounts[UniqueIndex];
			}
		}
		Test.TestEqual(*FString::Printf(TEXT("%s row names equal decimal EntryIndex"), TablePath),
			BadRowNames, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex distinct count"), TablePath),
			Indices.Num(), ExpectedRows);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex minimum"), TablePath), MinIndex, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex maximum"), TablePath),
			MaxIndex, ExpectedRows - 1);
		Test.TestEqual(*FString::Printf(TEXT("%s ModFile exact distinct count"), TablePath),
			DistinctExactFiles.Num(), ExpectedDistinct);
		Test.TestEqual(*FString::Printf(TEXT("%s ModFile lower-case distinct count"), TablePath),
			DistinctLower.Num(), ExpectedDistinct);
		Test.TestEqual(*FString::Printf(TEXT("%s shortest ModFile length"), TablePath),
			LengthMin, ExpectedLengthMin);
		Test.TestEqual(*FString::Printf(TEXT("%s longest ModFile length"), TablePath),
			LengthMax, ExpectedLengthMax);

		int32 DuplicateGroups = 0;
		int32 DuplicateRows = 0;
		int32 MaxDuplicates = 0;
		for (const int32 Count : UniqueCounts)
		{
			if (Count > 1)
			{
				++DuplicateGroups;
				DuplicateRows += Count;
				MaxDuplicates = FMath::Max(MaxDuplicates, Count);
			}
		}
		Test.TestEqual(*FString::Printf(TEXT("%s duplicate ModFile groups"), TablePath),
			DuplicateGroups, ExpectedDupGroups);
		Test.TestEqual(*FString::Printf(TEXT("%s rows in duplicate groups"), TablePath),
			DuplicateRows, ExpectedDupRows);
		Test.TestEqual(*FString::Printf(TEXT("%s largest duplicate group"), TablePath),
			MaxDuplicates, ExpectedDupMax);

		int32 ModExt = 0;
		int32 ModExtUpper = 0;
		int32 ChrExt = 0;
		int32 ChxExt = 0;
		int32 NoExt = 0;
		int32 OtherExt = 0;
		for (int32 FileIndex = 0; FileIndex < UniqueFiles.Num(); ++FileIndex)
		{
			const FString Ext = Lxj647ModListExtensionOf(UniqueFiles[FileIndex]);
			const int32 Count = UniqueCounts[FileIndex];
			if (Ext.Equals(TEXT(".mod"), ESearchCase::CaseSensitive))
			{
				ModExt += Count;
			}
			else if (Ext.Equals(TEXT(".MOD"), ESearchCase::CaseSensitive))
			{
				ModExtUpper += Count;
			}
			else if (Ext.Equals(TEXT(".chr"), ESearchCase::CaseSensitive))
			{
				ChrExt += Count;
			}
			else if (Ext.Equals(TEXT(".chx"), ESearchCase::CaseSensitive))
			{
				ChxExt += Count;
			}
			else if (Ext.IsEmpty())
			{
				NoExt += Count;
			}
			else
			{
				OtherExt += Count;
			}
		}
		Test.TestEqual(*FString::Printf(TEXT("%s entries with an unexpected extension"), TablePath),
			OtherExt, 0);
		for (int32 ExtensionIndex = 0; ExtensionIndex < ExtensionCount; ++ExtensionIndex)
		{
			const FLXJModListExtensionCount& Expected = Extensions[ExtensionIndex];
			const FString ExpectedExt(Expected.Extension);
			int32 Actual = 0;
			if (ExpectedExt.Equals(TEXT(".mod"), ESearchCase::CaseSensitive))
			{
				Actual = ModExt;
			}
			else if (ExpectedExt.Equals(TEXT(".MOD"), ESearchCase::CaseSensitive))
			{
				Actual = ModExtUpper;
			}
			else if (ExpectedExt.Equals(TEXT(".chr"), ESearchCase::CaseSensitive))
			{
				Actual = ChrExt;
			}
			else if (ExpectedExt.Equals(TEXT(".chx"), ESearchCase::CaseSensitive))
			{
				Actual = ChxExt;
			}
			else if (ExpectedExt.IsEmpty())
			{
				Actual = NoExt;
			}
			Test.TestEqual(*FString::Printf(TEXT("%s extension '%s' count"), TablePath,
				Expected.Extension), Actual, Expected.Count);
		}
		return true;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJModListTableTest,
	"LingXuJie.ModList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJModListTableTest::RunTest(const FString& Parameters)
{
	const FLXJModListAnchor MaleAnchors[] = {
		{ 0, TEXT("11000.mod") },
		{ 1, TEXT("11010.mod") },
		{ 7, TEXT("11070.mod") },
		{ 260, TEXT("260.mod") },
		{ 367, TEXT("chrong_M.MOD") },
		{ 384, TEXT("local") },
		{ 399, TEXT("local") },
		{ 509, TEXT("m_509.mod") },
		{ 622, TEXT("Champion_M_Head.MOD") },
		{ 623, TEXT("Champion_M_Body.MOD") },
		{ 678, TEXT("Champion_M_Body.MOD") },
		{ 679, TEXT("Champion_M_Head.MOD") },
		{ 847, TEXT("m_weapon_01_gung.mod") },
		{ 854, TEXT("m_weapon_02_amgi.mod") },
	};
	const FLXJModListExtensionCount MaleExtensions[] = {
		{ TEXT(".mod"), 457 }, { TEXT(".MOD"), 333 }, { TEXT(".chr"), 16 },
		{ TEXT(".chx"), 33 }, { TEXT(""), 16 },
	};
	if (Lxj647CheckModListTable(*this,
		TEXT("/Game/Data/DT_ModListM.DT_ModListM"), 855, 826, 5, 32, 9, 38, 16,
		MaleAnchors, UE_ARRAY_COUNT(MaleAnchors), MaleExtensions, UE_ARRAY_COUNT(MaleExtensions)))
	{
		UDataTable* Table = LoadObject<UDataTable>(nullptr,
			TEXT("/Game/Data/DT_ModListM.DT_ModListM"));
		if (Table)
		{
			for (int32 Index = 384; Index <= 399; ++Index)
			{
				const FString RowName = FString::FromInt(Index);
				const FLXJModListRow* Row = Table->FindRow<FLXJModListRow>(
					FName(*RowName), TEXT("LXJModListTableTest"), false);
				if (TestNotNull(*FString::Printf(TEXT("male row %d exists"), Index), Row))
				{
					TestEqual(*FString::Printf(TEXT("male row %d ModFile"), Index),
						Row->ModFile, FString(TEXT("local")));
				}
			}
			TestEqual(TEXT("male row 855 is absent"), Table->FindRow<FLXJModListRow>(
				FName(TEXT("855")), TEXT("LXJModListTableTest"), false) != nullptr ? 1 : 0, 0);
			TestEqual(TEXT("male non-numeric row name is absent"), Table->FindRow<FLXJModListRow>(
				FName(TEXT("abc")), TEXT("LXJModListTableTest"), false) != nullptr ? 1 : 0, 0);
		}
	}

	const FLXJModListAnchor FemaleAnchors[] = {
		{ 0, TEXT("w11000.mod") },
		{ 1, TEXT("w11010.mod") },
		{ 7, TEXT("w11070.mod") },
		{ 260, TEXT("w260.mod") },
		{ 367, TEXT("chrong_W.MOD") },
		{ 384, TEXT("local") },
		{ 399, TEXT("local") },
		{ 509, TEXT("w_509.mod") },
		{ 622, TEXT("Champion_W_Head.MOD") },
		{ 623, TEXT("Champion_W_Body.MOD") },
		{ 678, TEXT("Champion_W_Body.MOD") },
		{ 679, TEXT("Champion_W_Head.MOD") },
		{ 847, TEXT("m_weapon_01_gung.mod") },
		{ 854, TEXT("w_weapon_02_amgi.mod") },
	};
	const FLXJModListExtensionCount FemaleExtensions[] = {
		{ TEXT(".mod"), 444 }, { TEXT(".MOD"), 346 }, { TEXT(".chr"), 16 },
		{ TEXT(".chx"), 33 }, { TEXT(""), 16 },
	};
	if (Lxj647CheckModListTable(*this,
		TEXT("/Game/Data/DT_ModListW.DT_ModListW"), 855, 826, 5, 32, 9, 38, 16,
		FemaleAnchors, UE_ARRAY_COUNT(FemaleAnchors), FemaleExtensions, UE_ARRAY_COUNT(FemaleExtensions)))
	{
		UDataTable* Table = LoadObject<UDataTable>(nullptr,
			TEXT("/Game/Data/DT_ModListW.DT_ModListW"));
		if (Table)
		{
			const FLXJModListRow* Row546 = Table->FindRow<FLXJModListRow>(
				FName(TEXT("546")), TEXT("LXJModListTableTest"), false);
			if (TestNotNull(TEXT("female row 546 exists"), Row546))
			{
				TestEqual(TEXT("female row 546 ModFile"), Row546->ModFile,
					FString(TEXT("chrong_W.MOD")));
			}
			TestEqual(TEXT("female row 855 is absent"), Table->FindRow<FLXJModListRow>(
				FName(TEXT("855")), TEXT("LXJModListTableTest"), false) != nullptr ? 1 : 0, 0);
			TestEqual(TEXT("female non-numeric row name is absent"), Table->FindRow<FLXJModListRow>(
				FName(TEXT("abc")), TEXT("LXJModListTableTest"), false) != nullptr ? 1 : 0, 0);
		}
	}

	const FLXJModListAnchor TitanAnchors[] = {
		{ 0, TEXT("T_Wa_v1.MOD") },
		{ 1, TEXT("T_Wa_v2.MOD") },
		{ 4, TEXT("T_wb_v1.MOD") },
		{ 7, TEXT("T_Wd_v2.MOD") },
		{ 34, TEXT("T_Wa_v3.MOD") },
		{ 41, TEXT("T_Wm_v3.MOD") },
	};
	const FLXJModListExtensionCount TitanExtensions[] = {
		{ TEXT(".MOD"), 42 },
	};
	if (Lxj647CheckModListTable(*this,
		TEXT("/Game/Data/DT_ModListT.DT_ModListT"), 42, 42, 11, 18, 0, 0, 0,
		TitanAnchors, UE_ARRAY_COUNT(TitanAnchors), TitanExtensions, UE_ARRAY_COUNT(TitanExtensions)))
	{
		UDataTable* Table = LoadObject<UDataTable>(nullptr,
			TEXT("/Game/Data/DT_ModListT.DT_ModListT"));
		if (Table)
		{
			TestEqual(TEXT("titan row 42 is absent"), Table->FindRow<FLXJModListRow>(
				FName(TEXT("42")), TEXT("LXJModListTableTest"), false) != nullptr ? 1 : 0, 0);
			TestEqual(TEXT("titan non-numeric row name is absent"), Table->FindRow<FLXJModListRow>(
				FName(TEXT("abc")), TEXT("LXJModListTableTest"), false) != nullptr ? 1 : 0, 0);
		}
	}
	return true;
}

// LXJ-647: the read-only reader returns the same contract in ascending EntryIndex order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJModListReaderTest,
	"LingXuJie.ModList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

namespace
{
	bool Lxj647CheckModListReader(
		FAutomationTestBase& Test,
		ELXJModListKind Kind,
		const TCHAR* Label,
		int32 ExpectedRows,
		const TCHAR* FirstFile,
		const TCHAR* LastFile)
	{
		const TArray<FLXJModListDef>& All = LXJModLists::All(Kind);
		if (!Test.TestEqual(*FString::Printf(TEXT("%s reader returns all %d client rows"), Label, ExpectedRows),
			All.Num(), ExpectedRows))
		{
			return false;
		}
		Test.TestEqual(*FString::Printf(TEXT("%s first row EntryIndex"), Label), All[0].EntryIndex, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s first row ModFile"), Label),
			All[0].ModFile, FString(FirstFile));
		Test.TestEqual(*FString::Printf(TEXT("%s last row EntryIndex"), Label),
			All[ExpectedRows - 1].EntryIndex, ExpectedRows - 1);
		Test.TestEqual(*FString::Printf(TEXT("%s last row ModFile"), Label),
			All[ExpectedRows - 1].ModFile, FString(LastFile));

		int32 OrderViolations = 0;
		int32 GapViolations = 0;
		for (int32 Index = 0; Index < All.Num(); ++Index)
		{
			if (All[Index].EntryIndex != Index)
			{
				++GapViolations;
			}
			if (Index > 0 && All[Index - 1].EntryIndex >= All[Index].EntryIndex)
			{
				++OrderViolations;
			}
		}
		Test.TestEqual(*FString::Printf(TEXT("%s EntryIndex values are consecutive from 0"), Label),
			GapViolations, 0);
		Test.TestEqual(*FString::Printf(TEXT("%s rows are in strictly ascending EntryIndex order"), Label),
			OrderViolations, 0);

		int32 Unfindable = 0;
		for (const FLXJModListDef& Def : All)
		{
			const FLXJModListDef* Found = LXJModLists::FindByIndex(Kind, Def.EntryIndex);
			if (!Found || Found->EntryIndex != Def.EntryIndex ||
				!Found->ModFile.Equals(Def.ModFile, ESearchCase::CaseSensitive))
			{
				++Unfindable;
			}
		}
		Test.TestEqual(*FString::Printf(TEXT("%s FindByIndex finds every catalog row"), Label),
			Unfindable, 0);
		Test.TestNull(*FString::Printf(TEXT("%s EntryIndex -1 is not a row"), Label),
			LXJModLists::FindByIndex(Kind, -1));
		Test.TestNull(*FString::Printf(TEXT("%s EntryIndex %d is not a row"), Label, ExpectedRows),
			LXJModLists::FindByIndex(Kind, ExpectedRows));
		return true;
	}
}

bool FLXJModListReaderTest::RunTest(const FString& Parameters)
{
	Lxj647CheckModListReader(*this, ELXJModListKind::Male, TEXT("male"), 855,
		TEXT("11000.mod"), TEXT("m_weapon_02_amgi.mod"));
	Lxj647CheckModListReader(*this, ELXJModListKind::Female, TEXT("female"), 855,
		TEXT("w11000.mod"), TEXT("w_weapon_02_amgi.mod"));
	Lxj647CheckModListReader(*this, ELXJModListKind::Titan, TEXT("titan"), 42,
		TEXT("T_Wa_v1.MOD"), TEXT("T_Wm_v3.MOD"));

	const FLXJModListDef* MaleLocal = LXJModLists::FindByIndex(ELXJModListKind::Male, 384);
	if (TestNotNull(TEXT("male EntryIndex 384 exists"), MaleLocal))
	{
		TestEqual(TEXT("male EntryIndex 384 ModFile"), MaleLocal->ModFile, FString(TEXT("local")));
	}
	const FLXJModListDef* MaleGung = LXJModLists::FindByIndex(ELXJModListKind::Male, 847);
	if (TestNotNull(TEXT("male EntryIndex 847 exists"), MaleGung))
	{
		TestEqual(TEXT("male EntryIndex 847 ModFile"), MaleGung->ModFile,
			FString(TEXT("m_weapon_01_gung.mod")));
	}
	const FLXJModListDef* FemaleHead = LXJModLists::FindByIndex(ELXJModListKind::Female, 679);
	if (TestNotNull(TEXT("female EntryIndex 679 exists"), FemaleHead))
	{
		TestEqual(TEXT("female EntryIndex 679 ModFile"), FemaleHead->ModFile,
			FString(TEXT("Champion_W_Head.MOD")));
	}
	const FLXJModListDef* TitanLast = LXJModLists::FindByIndex(ELXJModListKind::Titan, 41);
	if (TestNotNull(TEXT("titan EntryIndex 41 exists"), TitanLast))
	{
		TestEqual(TEXT("titan EntryIndex 41 ModFile"), TitanLast->ModFile,
			FString(TEXT("T_Wm_v3.MOD")));
	}
	TestEqual(TEXT("an unknown kind returns an empty catalog"),
		LXJModLists::All(static_cast<ELXJModListKind>(99)).Num(), 0);
	TestNull(TEXT("an unknown kind finds no row"),
		LXJModLists::FindByIndex(static_cast<ELXJModListKind>(99), 0));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
