#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJSkillTree.h"
#include "LXJSkillTreeTable.h"
#include "LXJSkills.h"
#include "Engine/DataTable.h"

namespace
{
	// The exported names are CP949 korean Hangul syllables (U+AC00..U+D7A3); the C++ tests check
	// structural facts (Hangul range, lengths, distinctness) instead of spelling the korean text,
	// so the source stays encoding independent.
	bool LXJSkillTreeIsHangul(const FString& Text)
	{
		if (Text.IsEmpty())
		{
			return false;
		}
		for (const TCHAR Ch : Text)
		{
			if (Ch < 0xAC00 || Ch > 0xD7A3)
			{
				return false;
			}
		}
		return true;
	}
}

// LXJ-616: the imported DataTable asset is the contract: the 30 client skillTree.bin lines,
// each pairing a base skill id (row name) with its "true" variant skill id, plus a korean name.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillTreeTableTest, "LingXuJie.SkillTree.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillTreeTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_SkillTree.DT_SkillTree"));
	if (!TestNotNull(TEXT("skill tree table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 30 client skillTree.bin rows are present"), Table->GetRowMap().Num(), 30);

	struct FAnchor
	{
		const TCHAR* RowName;
		int32 SkillId;
		int32 TrueSkillId;
		int32 NameLength;
	};
	const FAnchor Anchors[] = {
		{ TEXT("100"), 100, 105, 5 }, { TEXT("101"), 101, 106, 5 },
		{ TEXT("102"), 102, 107, 7 }, { TEXT("103"), 103, 108, 5 },
		{ TEXT("104"), 104, 109, 5 }, { TEXT("200"), 200, 205, 3 },
		{ TEXT("201"), 201, 206, 5 }, { TEXT("202"), 202, 207, 5 },
		{ TEXT("203"), 203, 208, 7 }, { TEXT("204"), 204, 209, 4 },
		{ TEXT("300"), 300, 303, 6 }, { TEXT("301"), 301, 305, 5 },
		{ TEXT("302"), 302, 306, 5 }, { TEXT("304"), 304, 307, 5 },
		{ TEXT("310"), 310, 308, 5 }, { TEXT("400"), 400, 405, 5 },
		{ TEXT("401"), 401, 406, 5 }, { TEXT("402"), 402, 407, 4 },
		{ TEXT("403"), 403, 408, 6 }, { TEXT("404"), 404, 409, 5 },
		{ TEXT("500"), 500, 504, 5 }, { TEXT("501"), 501, 505, 5 },
		{ TEXT("502"), 502, 506, 5 }, { TEXT("503"), 503, 507, 5 },
		{ TEXT("510"), 510, 508, 5 }, { TEXT("600"), 600, 605, 4 },
		{ TEXT("601"), 601, 606, 5 }, { TEXT("602"), 602, 607, 5 },
		{ TEXT("603"), 603, 608, 4 }, { TEXT("604"), 604, 609, 5 },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJSkillTreeRow* Row = Table->FindRow<FLXJSkillTreeRow>(FName(Anchor.RowName), TEXT("SkillTreeTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s SkillId"), *Tag), Row->SkillId, Anchor.SkillId);
		TestEqual(*FString::Printf(TEXT("%s TrueSkillId"), *Tag), Row->TrueSkillId, Anchor.TrueSkillId);
		TestEqual(*FString::Printf(TEXT("%s TreeName length"), *Tag), Row->TreeName.Len(), Anchor.NameLength);
		TestTrue(*FString::Printf(TEXT("%s TreeName is Hangul"), *Tag), LXJSkillTreeIsHangul(Row->TreeName));
	}
	TSet<FString> Names;
	int32 SkillRefsResolved = 0;
	int32 TrueRefsResolved = 0;
	int32 TrueNameRuleRows = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJSkillTreeRow* Row = Table->FindRow<FLXJSkillTreeRow>(Pair.Key, TEXT("SkillTreeTableTest"), false);
		if (!Row)
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), *Pair.Key.ToString());
		TestEqual(*FString::Printf(TEXT("%s name is the decimal base skill id"), *Tag),
			Pair.Key.ToString(), FString::FromInt(Row->SkillId));
		TestTrue(*FString::Printf(TEXT("%s TreeName is Hangul"), *Tag), LXJSkillTreeIsHangul(Row->TreeName));
		Names.Add(Row->TreeName);
		const FLXJSkillDef* Base = LXJSkills::FindSkill(Row->SkillId);
		const FLXJSkillDef* TrueSkill = LXJSkills::FindSkill(Row->TrueSkillId);
		if (Base)
		{
			++SkillRefsResolved;
		}
		if (TrueSkill)
		{
			++TrueRefsResolved;
		}
		if (Base && TrueSkill)
		{
			FString Prefix;
			Prefix.AppendChar(TCHAR(0x771F));
			if (TrueSkill->DisplayName == Prefix + Base->DisplayName)
			{
				++TrueNameRuleRows;
			}
		}
	}
	TestEqual(TEXT("30 distinct korean tree names"), Names.Num(), 30);
	TestEqual(TEXT("all 30 base skill ids resolve in DT_Skill"), SkillRefsResolved, 30);
	TestEqual(TEXT("all 30 true skill ids resolve in DT_Skill"), TrueRefsResolved, 30);
	TestEqual(TEXT("30/30 rows satisfy DisplayName(TrueSkillId) == U+771F + DisplayName(SkillId)"),
		TrueNameRuleRows, 30);
	return true;
}

// LXJ-616: the C++ reader is filled from DT_SkillTree, keeps a deterministic SkillId order and
// exposes both lookup directions.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJSkillTreeReaderTest, "LingXuJie.SkillTree.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJSkillTreeReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes all 30 rows"), LXJSkillTree::All().Num(), 30);
	if (LXJSkillTree::All().Num() == 30)
	{
		TestEqual(TEXT("first row is sorted by base skill id"), LXJSkillTree::All()[0].SkillId, 100);
		TestEqual(TEXT("first row pairs 100 with 105"), LXJSkillTree::All()[0].TrueSkillId, 105);
		TestEqual(TEXT("last row is the highest base skill id"), LXJSkillTree::All()[29].SkillId, 604);
		TestEqual(TEXT("last row pairs 604 with 609"), LXJSkillTree::All()[29].TrueSkillId, 609);
		bool bAscending = true;
		bool bNamesValid = true;
		bool bReverseLookupOk = true;
		for (int32 Index = 0; Index < LXJSkillTree::All().Num(); ++Index)
		{
			const FLXJSkillTreeDef& Def = LXJSkillTree::All()[Index];
			if (Index > 0 && LXJSkillTree::All()[Index - 1].SkillId >= Def.SkillId)
			{
				bAscending = false;
			}
			if (!LXJSkillTreeIsHangul(Def.TreeName))
			{
				bNamesValid = false;
			}
			if (LXJSkillTree::FindByTrueSkillId(Def.TrueSkillId) != &Def)
			{
				bReverseLookupOk = false;
			}
		}
		TestTrue(TEXT("All() is strictly ascending by SkillId"), bAscending);
		TestTrue(TEXT("every TreeName is a non-empty Hangul string"), bNamesValid);
		TestTrue(TEXT("FindByTrueSkillId returns the same row for all 30 pairs"), bReverseLookupOk);
	}

	const FLXJSkillTreeDef* First = LXJSkillTree::FindBySkillId(100);
	if (TestNotNull(TEXT("skill 100 exists"), First))
	{
		TestEqual(TEXT("skill 100 TrueSkillId"), First->TrueSkillId, 105);
		TestTrue(TEXT("skill 100 TreeName is Hangul"), LXJSkillTreeIsHangul(First->TreeName));
	}
	const FLXJSkillTreeDef* Swapped = LXJSkillTree::FindBySkillId(310);
	if (TestNotNull(TEXT("skill 310 exists"), Swapped))
	{
		// 310 -> 308 and 510 -> 508 show the true ids are not simply base + 5.
		TestEqual(TEXT("skill 310 pairs with 308"), Swapped->TrueSkillId, 308);
	}
	const FLXJSkillTreeDef* SwappedBack = LXJSkillTree::FindByTrueSkillId(308);
	if (TestNotNull(TEXT("true skill 308 exists"), SwappedBack))
	{
		TestEqual(TEXT("true skill 308 belongs to skill 310"), SwappedBack->SkillId, 310);
	}
	const FLXJSkillTreeDef* Cleaver = LXJSkillTree::FindByTrueSkillId(303);
	if (TestNotNull(TEXT("true skill 303 exists"), Cleaver))
	{
		TestEqual(TEXT("true skill 303 belongs to skill 300"), Cleaver->SkillId, 300);
	}
	const FLXJSkillTreeDef* Last = LXJSkillTree::FindBySkillId(604);
	if (TestNotNull(TEXT("skill 604 exists"), Last))
	{
		TestEqual(TEXT("skill 604 pairs with 609"), Last->TrueSkillId, 609);
	}

	TestNull(TEXT("true-variant id 105 is not a base skill id"), LXJSkillTree::FindBySkillId(105));
	TestNull(TEXT("base skill id 100 is not a true-variant id"), LXJSkillTree::FindByTrueSkillId(100));
	TestNull(TEXT("unknown base skill id is not found"), LXJSkillTree::FindBySkillId(9999));
	TestNull(TEXT("unknown true-variant id is not found"), LXJSkillTree::FindByTrueSkillId(9999));
	TestNull(TEXT("zero base skill id is not found"), LXJSkillTree::FindBySkillId(0));
	TestNull(TEXT("zero true-variant id is not found"), LXJSkillTree::FindByTrueSkillId(0));
	TestNull(TEXT("negative base skill id is not found"), LXJSkillTree::FindBySkillId(-1));

	int32 Resolved = 0;
	for (const FLXJSkillTreeDef& Def : LXJSkillTree::All())
	{
		if (LXJSkills::FindSkill(Def.SkillId) && LXJSkills::FindSkill(Def.TrueSkillId))
		{
			++Resolved;
		}
	}
	TestEqual(TEXT("all 30 pairs resolve in DT_Skill"), Resolved, 30);
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
