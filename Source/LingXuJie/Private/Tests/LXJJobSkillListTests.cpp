#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJJobSkillList.h"
#include "LXJJobSkillListTable.h"
#include "LXJSkills.h"
#include "Engine/DataTable.h"

// LXJ-613: the imported DataTable asset is the contract: the two client JobSkillList.bin lines
// (#HWAKUNG / #GEUKMA), with the literal client skill id lists on both rows.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJJobSkillListTableTest, "LingXuJie.JobSkillList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJJobSkillListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_JobSkillList.DT_JobSkillList"));
	if (!TestNotNull(TEXT("job skill list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("both client JobSkillList.bin rows are present"), Table->GetRowMap().Num(), 2);

	struct FAnchor
	{
		const TCHAR* RowName;
		const TCHAR* Keyword;
		const TCHAR* SkillIds;
	};
	const FAnchor Anchors[] = {
		{ TEXT("HWAKUNG"), TEXT("#HWAKUNG"),
			TEXT("1204 1206 1210 1218 1220 1222 1224 1226 1230 1238 1240 1242 1244 1246 1250 1258 1260 1262 1264 1266 1270 1278 1280 1282 5000 5002 5006 5014 5016 5018 5020 5022 5026 5034 5036 5038 5040 5042 5046 5054 5056 5058") },
		{ TEXT("GEUKMA"), TEXT("#GEUKMA"),
			TEXT("1205 1207 1211 1219 1221 1223 1225 1227 1231 1239 1241 1243 1245 1247 1251 1259 1261 1263 1265 1267 1271 1279 1281 1283 5001 5003 5007 5015 5017 5019 5021 5023 5027 5035 5037 5039 5041 5043 5047 5055 5057 5059") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FLXJJobSkillListRow* Row = Table->FindRow<FLXJJobSkillListRow>(FName(Anchor.RowName), TEXT("JobSkillListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		const FString Tag = FString::Printf(TEXT("row %s"), Anchor.RowName);
		TestEqual(*FString::Printf(TEXT("%s Keyword"), *Tag), Row->Keyword, FString(Anchor.Keyword));
		TestEqual(*FString::Printf(TEXT("%s SkillIds"), *Tag), Row->SkillIds, FString(Anchor.SkillIds));
		TArray<FString> Parts;
		Row->SkillIds.ParseIntoArray(Parts, TEXT(" "), true);
		TestEqual(*FString::Printf(TEXT("%s SkillCount"), *Tag), Row->SkillCount, Parts.Num());
		TestEqual(*FString::Printf(TEXT("%s lists 42 skills"), *Tag), Row->SkillCount, 42);
	}
	int32 Total = 0;
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJJobSkillListRow* Row = Table->FindRow<FLXJJobSkillListRow>(Pair.Key, TEXT("JobSkillListTableTest"), false);
		if (Row)
		{
			TestEqual(*FString::Printf(TEXT("row %s name is the keyword without '#'"), *Pair.Key.ToString()),
				Pair.Key.ToString(), Row->Keyword.RightChop(1));
			TArray<FString> Parts;
			Row->SkillIds.ParseIntoArray(Parts, TEXT(" "), true);
			TestEqual(*FString::Printf(TEXT("row %s SkillCount matches its id list"), *Pair.Key.ToString()),
				Row->SkillCount, Parts.Num());
			Total += Parts.Num();
		}
	}
	TestEqual(TEXT("all 84 client skill references are present"), Total, 84);
	return true;
}

// LXJ-613: the C++ reader is filled from DT_JobSkillList, accepts keywords with or without '#',
// and every listed id resolves in DT_Skill.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJJobSkillListReaderTest, "LingXuJie.JobSkillList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJJobSkillListReaderTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("reader exposes both rows"), LXJJobSkillList::All().Num(), 2);
	if (LXJJobSkillList::All().Num() == 2)
	{
		TestEqual(TEXT("row 0 is sorted first by keyword"), LXJJobSkillList::All()[0].Keyword, FString(TEXT("#GEUKMA")));
		TestEqual(TEXT("row 1 is the other keyword"), LXJJobSkillList::All()[1].Keyword, FString(TEXT("#HWAKUNG")));
	}

	const FLXJJobSkillListDef* ByHash = LXJJobSkillList::FindKeyword(TEXT("#HWAKUNG"));
	const FLXJJobSkillListDef* WithoutHash = LXJJobSkillList::FindKeyword(TEXT("HWAKUNG"));
	const FLXJJobSkillListDef* Lower = LXJJobSkillList::FindKeyword(TEXT("hwakung"));
	if (TestNotNull(TEXT("#HWAKUNG exists"), ByHash))
	{
		TestEqual(TEXT("HWAKUNG SkillCount"), ByHash->SkillCount, 42);
		TestEqual(TEXT("HWAKUNG SkillIds"), ByHash->SkillIds.Num(), 42);
		if (ByHash->SkillIds.Num() == 42)
		{
			TestEqual(TEXT("HWAKUNG first skill id"), ByHash->SkillIds[0], 1204);
			TestEqual(TEXT("HWAKUNG last skill id"), ByHash->SkillIds[41], 5058);
		}
		TestTrue(TEXT("keyword lookup ignores a missing '#'"), WithoutHash == ByHash);
		TestTrue(TEXT("keyword lookup ignores case"), Lower == ByHash);
	}

	const FLXJJobSkillListDef* Geukma = LXJJobSkillList::FindKeyword(TEXT("#GEUKMA"));
	if (TestNotNull(TEXT("#GEUKMA exists"), Geukma))
	{
		TestEqual(TEXT("GEUKMA SkillCount"), Geukma->SkillCount, 42);
		TestEqual(TEXT("GEUKMA SkillIds"), Geukma->SkillIds.Num(), 42);
		if (Geukma->SkillIds.Num() == 42)
		{
			TestEqual(TEXT("GEUKMA first skill id"), Geukma->SkillIds[0], 1205);
			TestEqual(TEXT("GEUKMA last skill id"), Geukma->SkillIds[41], 5059);
		}
	}

	int32 Resolved = 0;
	for (const FLXJJobSkillListDef& Group : LXJJobSkillList::All())
	{
		for (const int32 SkillId : Group.SkillIds)
		{
			if (LXJSkills::FindSkill(SkillId) != nullptr)
			{
				++Resolved;
			}
		}
	}
	TestEqual(TEXT("all 84 listed skill ids resolve in DT_Skill"), Resolved, 84);

	TestNull(TEXT("unknown keyword is not found"), LXJJobSkillList::FindKeyword(TEXT("#NOPE")));
	TestNull(TEXT("empty keyword is not found"), LXJJobSkillList::FindKeyword(TEXT("")));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
