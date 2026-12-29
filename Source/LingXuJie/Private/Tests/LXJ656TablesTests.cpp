#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJTooltipInfo.h"
#include "LXJTooltipInfoTable.h"
#include "LXJFilterWord.h"
#include "LXJFilterWordTable.h"
#include "LXJNewbieGuide.h"
#include "LXJNewbieGuideTable.h"
#include "LXJQuestScript.h"
#include "LXJQuestScriptTable.h"
#include "Engine/DataTable.h"

// LXJ-656: four authoritative tables -> four imported DataTables
// (Tooltipinfo 4155 / FilterWord 9872 / NewbieGuide 72 / QuestScript 1133 rows).
// Column names are literal candidate labels and their runtime meaning is NOT interpreted.

// LXJ-656: Tooltipinfo: 4155 blocks. Row name = decimal 1-based EntryIndex (1..4155).
namespace
{
	struct Lxj656TooltipInfoAnchor { const TCHAR* RowName; int32 EntryIndex; int32 MsgId; const TCHAR* Body; int32 LineCount; int32 Closed; };
	const Lxj656TooltipInfoAnchor Lxj656TooltipInfoAnchors[] = {
		{ TEXT("1"), 1, 0, TEXT("剑术秘籍。可以修练各种有关剑的武功。"), 1, 1 },
		{ TEXT("2"), 2, 1, TEXT("拳术秘籍。可以修练各种有关拳的武功。"), 1, 1 },
		{ TEXT("3"), 3, 2, TEXT("刀术秘籍。可以修练各种有关刀的武功。"), 1, 1 },
		{ TEXT("4"), 4, 3, TEXT("枪术秘籍。可以修练各种有关枪的武功。"), 1, 1 },
		{ TEXT("11"), 11, 10, TEXT("土系内功秘籍。可以修练五行土系内功。"), 1, 1 },
		{ TEXT("101"), 101, 201, TEXT("最普通的作战武器，一般士兵使用，便宜而有效。闯王部将刘芳亮以此成名，见《明史》。"), 1, 1 },
		{ TEXT("571"), 571, 1808, TEXT(""), 0, 1 },
		{ TEXT("1001"), 1001, 5138, TEXT("活动物品。\n使用时，可获得防具一种。\n可通过组合提升防具级别。"), 3, 1 },
		{ TEXT("1399"), 1399, 6158, TEXT("[圣诞节礼物活动]\n圣诞驯鹿鲁道夫的半身装饰。\n装备后体力+25、护体+25、内力+50，并且使所有的武功内力消耗减少10％。\n游戏内下雪时，如果头部与身体一起装饰，则体力+100、护体+100、内力+100。\n4小时后道具消失。"), 5, 0 },
		{ TEXT("2001"), 2001, 7736, TEXT("用天下致阴的寒玉做成，被击中后全身冰冻而亡。可使用一天。"), 1, 1 },
		{ TEXT("2493"), 2493, 11045, TEXT("混沌之中, 含有愤怒之力的帽子."), 1, 1 },
		{ TEXT("2523"), 2523, 11045, TEXT("次元材料做成的, 含有剧毒的衣服."), 1, 1 },
		{ TEXT("2644"), 2644, 11166, TEXT("活动包 里面有花， 你可以打开这个物品来活动原料"), 1, 1 },
		{ TEXT("2645"), 2645, 11166, TEXT("活动包 里面有花， 你可以打开这个物品来活动原料"), 1, 1 },
		{ TEXT("3001"), 3001, 59427, TEXT("打开后可以获得以下道具。\n - 朱雀符咒Ⅱ（3小时/活动） * 5\n - 大地符咒Ⅱ（3小时/活动） * 5\n - 神灵符咒Ⅱ（3小时/活动） * 5\n - 精灵符咒Ⅱ（3小时/活动） * 5\n - [赤原]装备进阶礼盒Ⅰ * 2\n - [赤原]装备进阶礼盒Ⅱ * 2"), 7, 1 },
		{ TEXT("3012"), 3012, 59438, TEXT("打开后可以获得以下道具。\n - 金蛋蛋箱子10（活动） * 5\n - 100万技能点宝珠 * 5\n - 1000墨币卷（活动） * 5\n - 朱雀符咒Ⅱ（3小时） * 10\n - 大地符咒Ⅱ（3小时） * 10\n - 神灵符咒Ⅱ（3小时） * 10\n - 精灵符咒Ⅱ（3小时/活动） * 10\n - [限定]宠物图腾组合包-S(活动)\n - [高阶]修炼符Ⅰ（3天）\n - 强化增幅符Ⅱ（3天/活动）\n - 破界组合包（活动）\n - 五倍武学修炼（3天/活动）"), 13, 1 },
		{ TEXT("3035"), 3035, 59438, TEXT("打开后可以获得以下道具。\n - 金蛋蛋箱子10（活动） * 5\n - 100万技能点宝珠 * 5\n - 1000墨币卷（活动） * 5\n - 朱雀符咒Ⅱ（3小时） * 10\n - 大地符咒Ⅱ（3小时） * 10\n - 神灵符咒Ⅱ（3小时） * 10\n - 精灵符咒Ⅱ（3小时/活动） * 10\n - [限定]宠物图腾组合包-S(活动)\n - [高阶]修炼符Ⅰ（3天）\n - 强化增幅符Ⅱ（3天/活动）\n - 破界组合包（活动）\n - 五倍武学修炼（3天/活动）"), 13, 1 },
		{ TEXT("3298"), 3298, 59902, TEXT("打开后可以获得以下道具。\n - [高阶]修炼符Ⅰ（3天）\n - [高阶]逍遥符（3天）\n - [高阶]自在符（3天）\n - [高阶]快活符（3天）\n - 基础符箱子\n - 神秘的灵魂石箱子 * 5\n - 赤原石箱子 * 10"), 8, 1 },
		{ TEXT("3313"), 3313, 59902, TEXT("打开后可以获得以下道具。\n - [高阶]修炼符Ⅰ（3天）\n - [高阶]逍遥符（3天）\n - [高阶]自在符（3天）\n - [高阶]快活符（3天）\n - 基础符箱子\n - 神秘的灵魂石箱子 * 5\n - 赤原石箱子 * 10"), 8, 1 },
		{ TEXT("4001"), 4001, 63201, TEXT("使用时可以获得 [高级圣诞鞋（绿/15天）]。\n^s\n或可以组合成 [原石+7]。"), 3, 1 },
		{ TEXT("4154"), 4154, 64350, TEXT("组合后可以获得以下道具。\n - 不灭至尊（镜花水月）"), 2, 1 },
		{ TEXT("4155"), 4155, 64358, TEXT("组合后可以获得以下道具。\n - 不灭至尊（飞龙在天）"), 2, 1 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656TooltipInfoTableTest,
	"LingXuJie.TooltipInfo.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656TooltipInfoTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_TooltipInfo.DT_TooltipInfo"));
	if (!TestNotNull(TEXT("TooltipInfo table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 4155 client Tooltipinfo blocks are present"),
		Table->GetRowMap().Num(), 4155);
	for (const Lxj656TooltipInfoAnchor& Anchor : Lxj656TooltipInfoAnchors)
	{
		const FLXJTooltipInfoRow* Row = Table->FindRow<FLXJTooltipInfoRow>(
			FName(Anchor.RowName), TEXT("LXJ656TooltipInfoTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryIndex"), Anchor.RowName),
			Row->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %s MsgId"), Anchor.RowName),
			Row->MsgId, Anchor.MsgId);
		TestEqual(*FString::Printf(TEXT("row %s Body"), Anchor.RowName),
			Row->Body, FString(Anchor.Body));
		TestEqual(*FString::Printf(TEXT("row %s LineCount"), Anchor.RowName),
			Row->LineCount, Anchor.LineCount);
		TestEqual(*FString::Printf(TEXT("row %s Closed"), Anchor.RowName),
			Row->Closed, Anchor.Closed);
	}
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJTooltipInfoRow>(
		FName(TEXT("0")), TEXT("LXJ656TooltipInfoTableTest"), false));
	TestNull(TEXT("row 4156 is absent"), Table->FindRow<FLXJTooltipInfoRow>(
		FName(TEXT("4156")), TEXT("LXJ656TooltipInfoTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656TooltipInfoReaderTest,
	"LingXuJie.TooltipInfo.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656TooltipInfoReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJTooltipInfoDef>& All = LXJTooltipInfos::All();
	if (!TestEqual(TEXT("reader returns all 4155 client rows"), All.Num(), 4155))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj656TooltipInfoAnchor& Anchor : Lxj656TooltipInfoAnchors)
	{
		const FLXJTooltipInfoDef* Found = LXJTooltipInfos::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) MsgId"), Anchor.RowName),
			Found->MsgId, Anchor.MsgId);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Body"), Anchor.RowName),
			Found->Body, FString(Anchor.Body));
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) LineCount"), Anchor.RowName),
			Found->LineCount, Anchor.LineCount);
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Closed"), Anchor.RowName),
			Found->Closed, Anchor.Closed);
	}
	TestNull(TEXT("EntryIndex 0 is not a row"), LXJTooltipInfos::FindByEntryIndex(0));
	TestNull(TEXT("EntryIndex 4156 is not a row"), LXJTooltipInfos::FindByEntryIndex(4156));
	const FLXJTooltipInfoDef* Msg0 = LXJTooltipInfos::FindByMsgId(0);
	if (TestNotNull(TEXT("FindByMsgId(0) exists"), Msg0))
	{
		TestEqual(TEXT("FindByMsgId(0) EntryIndex"), Msg0->EntryIndex, 1);
	}
	const FLXJTooltipInfoDef* Dup = LXJTooltipInfos::FindByMsgId(11045);
	if (TestNotNull(TEXT("FindByMsgId(11045) exists"), Dup))
	{
		TestEqual(TEXT("FindByMsgId(11045) returns the first duplicate"), Dup->EntryIndex, 2493);
	}
	TestNull(TEXT("MsgId 999999 is not a row"), LXJTooltipInfos::FindByMsgId(999999));
	return true;
}

// LXJ-656: FilterWord: 9872 words after the '#GM' header. Row name = decimal 0-based EntryIndex (0..9871).
namespace
{
	struct Lxj656FilterWordAnchor { const TCHAR* RowName; int32 EntryIndex; const TCHAR* Word; };
	const Lxj656FilterWordAnchor Lxj656FilterWordAnchors[] = {
		{ TEXT("0"), 0, TEXT("*法*轮*功") },
		{ TEXT("1"), 1, TEXT("*李*洪*志") },
		{ TEXT("2"), 2, TEXT("3P") },
		{ TEXT("10"), 10, TEXT("bingdu") },
		{ TEXT("100"), 100, TEXT("鲍彤") },
		{ TEXT("1000"), 1000, TEXT("妈的") },
		{ TEXT("1379"), 1379, TEXT("私\\\\服") },
		{ TEXT("4166"), 4166, TEXT("法\\轮") },
		{ TEXT("5000"), 5000, TEXT("胡總書記") },
		{ TEXT("8072"), 8072, TEXT("退\\\\出\\\\党\\\\团\\\\队") },
		{ TEXT("9871"), 9871, TEXT("飍朤馫譶麤") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656FilterWordTableTest,
	"LingXuJie.FilterWord.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656FilterWordTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_FilterWord.DT_FilterWord"));
	if (!TestNotNull(TEXT("FilterWord table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 9872 client FilterWord rows are present"),
		Table->GetRowMap().Num(), 9872);
	for (const Lxj656FilterWordAnchor& Anchor : Lxj656FilterWordAnchors)
	{
		const FLXJFilterWordRow* Row = Table->FindRow<FLXJFilterWordRow>(
			FName(Anchor.RowName), TEXT("LXJ656FilterWordTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryIndex"), Anchor.RowName),
			Row->EntryIndex, Anchor.EntryIndex);
		TestEqual(*FString::Printf(TEXT("row %s Word"), Anchor.RowName),
			Row->Word, FString(Anchor.Word));
	}
	TestNull(TEXT("row -1 is absent"), Table->FindRow<FLXJFilterWordRow>(
		FName(TEXT("-1")), TEXT("LXJ656FilterWordTableTest"), false));
	TestNull(TEXT("row 9872 is absent"), Table->FindRow<FLXJFilterWordRow>(
		FName(TEXT("9872")), TEXT("LXJ656FilterWordTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656FilterWordReaderTest,
	"LingXuJie.FilterWord.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656FilterWordReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJFilterWordDef>& All = LXJFilterWords::All();
	if (!TestEqual(TEXT("reader returns all 9872 client rows"), All.Num(), 9872))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryIndex"),
			All[Index - 1].EntryIndex <= All[Index].EntryIndex);
	}
	for (const Lxj656FilterWordAnchor& Anchor : Lxj656FilterWordAnchors)
	{
		const FLXJFilterWordDef* Found = LXJFilterWords::FindByEntryIndex(Anchor.EntryIndex);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryIndex(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryIndex(%s) Word"), Anchor.RowName),
			Found->Word, FString(Anchor.Word));
	}
	TestNull(TEXT("EntryIndex -1 is not a row"), LXJFilterWords::FindByEntryIndex(-1));
	TestNull(TEXT("EntryIndex 9872 is not a row"), LXJFilterWords::FindByEntryIndex(9872));
	return true;
}

// LXJ-656: NewbieGuide: 72 tab-indented '#id &CMD args' rows. Row name = decimal EntryId.
namespace
{
	struct Lxj656NewbieGuideAnchor { const TCHAR* RowName; int32 EntryId; int32 SourceLine; const TCHAR* Command; int32 ArgCount; int32 Value1; int32 Value2; const TCHAR* Section; const TCHAR* Comment; };
	const Lxj656NewbieGuideAnchor Lxj656NewbieGuideAnchors[] = {
		{ TEXT("0"), 0, 4, TEXT("&CHAR"), 1, 41, 0, TEXT("0 ~ 10 : interface"), TEXT("") },
		{ TEXT("10"), 10, 14, TEXT("&PK"), 1, 51, 0, TEXT("0 ~ 10 : interface"), TEXT("") },
		{ TEXT("31"), 31, 30, TEXT("&ABILITY"), 2, 401, 80, TEXT("31 ~ 45 : ability"), TEXT("운기조식") },
		{ TEXT("45"), 45, 43, TEXT("&LEVEL"), 2, 2, 100, TEXT("45 ~ 63 : levelup"), TEXT("") },
		{ TEXT("55"), 55, 54, TEXT("&LEVEL"), 2, 6, 112, TEXT("45 ~ 63 : levelup"), TEXT("무공습득 관련 메시지") },
		{ TEXT("64"), 64, 57, TEXT("&MAP"), 2, 1, 120, TEXT("64 ~ 91 : mapchange"), TEXT("") },
		{ TEXT("78"), 78, 48, TEXT("&LEVEL"), 2, 15, 91, TEXT("45 ~ 63 : levelup"), TEXT("지도력 특기") },
		{ TEXT("91"), 91, 83, TEXT("&MAP"), 2, 105, 152, TEXT("64 ~ 91 : mapchange"), TEXT("") },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656NewbieGuideTableTest,
	"LingXuJie.NewbieGuide.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656NewbieGuideTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_NewbieGuide.DT_NewbieGuide"));
	if (!TestNotNull(TEXT("NewbieGuide table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 72 client NewbieGuide rows are present"),
		Table->GetRowMap().Num(), 72);
	for (const Lxj656NewbieGuideAnchor& Anchor : Lxj656NewbieGuideAnchors)
	{
		const FLXJNewbieGuideRow* Row = Table->FindRow<FLXJNewbieGuideRow>(
			FName(Anchor.RowName), TEXT("LXJ656NewbieGuideTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryId"), Anchor.RowName),
			Row->EntryId, Anchor.EntryId);
		TestEqual(*FString::Printf(TEXT("row %s SourceLine"), Anchor.RowName),
			Row->SourceLine, Anchor.SourceLine);
		TestEqual(*FString::Printf(TEXT("row %s Command"), Anchor.RowName),
			Row->Command, FString(Anchor.Command));
		TestEqual(*FString::Printf(TEXT("row %s ArgCount"), Anchor.RowName),
			Row->ArgCount, Anchor.ArgCount);
		TestEqual(*FString::Printf(TEXT("row %s Value1"), Anchor.RowName),
			Row->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("row %s Value2"), Anchor.RowName),
			Row->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("row %s Section"), Anchor.RowName),
			Row->Section, FString(Anchor.Section));
		TestEqual(*FString::Printf(TEXT("row %s Comment"), Anchor.RowName),
			Row->Comment, FString(Anchor.Comment));
	}
	TestNull(TEXT("row 99 is absent"), Table->FindRow<FLXJNewbieGuideRow>(
		FName(TEXT("99")), TEXT("LXJ656NewbieGuideTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656NewbieGuideReaderTest,
	"LingXuJie.NewbieGuide.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656NewbieGuideReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJNewbieGuideDef>& All = LXJNewbieGuides::All();
	if (!TestEqual(TEXT("reader returns all 72 client rows"), All.Num(), 72))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryId"),
			All[Index - 1].EntryId <= All[Index].EntryId);
	}
	for (const Lxj656NewbieGuideAnchor& Anchor : Lxj656NewbieGuideAnchors)
	{
		const FLXJNewbieGuideDef* Found = LXJNewbieGuides::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryId(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Command"), Anchor.RowName),
			Found->Command, FString(Anchor.Command));
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value1"), Anchor.RowName),
			Found->Value1, Anchor.Value1);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Value2"), Anchor.RowName),
			Found->Value2, Anchor.Value2);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Comment"), Anchor.RowName),
			Found->Comment, FString(Anchor.Comment));
	}
	TestNull(TEXT("EntryId 99 is not a row"), LXJNewbieGuides::FindByEntryId(99));
	TestNull(TEXT("EntryId 41 is not a row"), LXJNewbieGuides::FindByEntryId(41));
	return true;
}

// LXJ-656: QuestScript: 1133 $SUBQUEST blocks across 165 quests. Row name = decimal 1-based EntryId.
namespace
{
	struct Lxj656QuestScriptAnchor { const TCHAR* RowName; int32 EntryId; int32 QuestId; int32 SubQuestId; int32 SourceLine; const TCHAR* Comment; int32 DirectiveCount; const TCHAR* Directives; int32 LimitCount; int32 TriggerCount; int32 NpcScriptCount; int32 NpcAddCount; };
	const Lxj656QuestScriptAnchor Lxj656QuestScriptAnchors[] = {
		{ TEXT("1"), 1, 1, 0, 3, TEXT(""), 3, TEXT("#LIMIT &LEVEL 1 99\n#TRIGGER @TALKTONPC 77 1 *TAKEQUESTITEM 147 1 10000 *ENDSUB *STARTSUB 1 1\n#NPCSCRIPT @NPC 77 20 1"), 1, 1, 1, 0 },
		{ TEXT("2"), 2, 1, 1, 11, TEXT(""), 2, TEXT("#TRIGGER @TALKTONPC 71 1 *GIVEQUESTITEM 147 1 *TAKEQUESTITEM 148 1 10000 *ENDSUB *STARTSUB 1 2\n#NPCSCRIPT @NPC 77 22 2 @NPC 71 26 1"), 0, 1, 1, 0 },
		{ TEXT("3"), 3, 1, 2, 17, TEXT(""), 7, TEXT("#TRIGGER @HUNT 1 0 *TAKEQUESTITEM 121 1 2500\n#TRIGGER @HUNT 2 0 *TAKEQUESTITEM 121 1 3000\n#TRIGGER @HUNT 3 0 *TAKEQUESTITEM 121 1 3500\n#TRIGGER @HUNT 4 0 *TAKEQUESTITEM 121 1 4000\n#TRIGGER @HUNT 5 0 *TAKEQUESTITEM 121 1 4500\n#TRIGGER @COUNT 2 10 *ENDSUB *STARTSUB 1 3\n#NPCSCRIPT @NPC 71 28 2"), 0, 6, 1, 0 },
		{ TEXT("690"), 690, 199, 1, 5014, TEXT("독 수집"), 4, TEXT("#TRIGGER @HUNT 67 0 *ADDCOUNT 1 40\n#TRIGGER @HUNT 91 0 *ADDCOUNT 1 40\n#TRIGGER @COUNT 1 40 *ENDSUB *STARTSUB 199 2\n#NPCSCRIPT @NPC 30 16 2"), 0, 3, 1, 0 },
		{ TEXT("1133"), 1133, 291, 10, 7888, TEXT(""), 1, TEXT("#TRIGGER @GAMEENTER 0 1 *ENDOTHERSUB 291 9 *ENDSUB *ENDQUEST 1"), 0, 1, 0, 0 },
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656QuestScriptTableTest,
	"LingXuJie.QuestScript.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656QuestScriptTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_QuestScript.DT_QuestScript"));
	if (!TestNotNull(TEXT("QuestScript table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 1133 client QuestScript subquest rows are present"),
		Table->GetRowMap().Num(), 1133);
	for (const Lxj656QuestScriptAnchor& Anchor : Lxj656QuestScriptAnchors)
	{
		const FLXJQuestScriptRow* Row = Table->FindRow<FLXJQuestScriptRow>(
			FName(Anchor.RowName), TEXT("LXJ656QuestScriptTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %s exists"), Anchor.RowName), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %s EntryId"), Anchor.RowName),
			Row->EntryId, Anchor.EntryId);
		TestEqual(*FString::Printf(TEXT("row %s QuestId"), Anchor.RowName),
			Row->QuestId, Anchor.QuestId);
		TestEqual(*FString::Printf(TEXT("row %s SubQuestId"), Anchor.RowName),
			Row->SubQuestId, Anchor.SubQuestId);
		TestEqual(*FString::Printf(TEXT("row %s SourceLine"), Anchor.RowName),
			Row->SourceLine, Anchor.SourceLine);
		TestEqual(*FString::Printf(TEXT("row %s Comment"), Anchor.RowName),
			Row->Comment, FString(Anchor.Comment));
		TestEqual(*FString::Printf(TEXT("row %s DirectiveCount"), Anchor.RowName),
			Row->DirectiveCount, Anchor.DirectiveCount);
		TestEqual(*FString::Printf(TEXT("row %s Directives"), Anchor.RowName),
			Row->Directives, FString(Anchor.Directives));
		TestEqual(*FString::Printf(TEXT("row %s LimitCount"), Anchor.RowName),
			Row->LimitCount, Anchor.LimitCount);
		TestEqual(*FString::Printf(TEXT("row %s TriggerCount"), Anchor.RowName),
			Row->TriggerCount, Anchor.TriggerCount);
		TestEqual(*FString::Printf(TEXT("row %s NpcScriptCount"), Anchor.RowName),
			Row->NpcScriptCount, Anchor.NpcScriptCount);
		TestEqual(*FString::Printf(TEXT("row %s NpcAddCount"), Anchor.RowName),
			Row->NpcAddCount, Anchor.NpcAddCount);
	}
	TestNull(TEXT("row 0 is absent"), Table->FindRow<FLXJQuestScriptRow>(
		FName(TEXT("0")), TEXT("LXJ656QuestScriptTableTest"), false));
	TestNull(TEXT("row 1134 is absent"), Table->FindRow<FLXJQuestScriptRow>(
		FName(TEXT("1134")), TEXT("LXJ656QuestScriptTableTest"), false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJ656QuestScriptReaderTest,
	"LingXuJie.QuestScript.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJ656QuestScriptReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJQuestScriptDef>& All = LXJQuestScripts::All();
	if (!TestEqual(TEXT("reader returns all 1133 client rows"), All.Num(), 1133))
	{
		return false;
	}
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		TestTrue(TEXT("rows sort ascending by EntryId"),
			All[Index - 1].EntryId <= All[Index].EntryId);
	}
	for (const Lxj656QuestScriptAnchor& Anchor : Lxj656QuestScriptAnchors)
	{
		const FLXJQuestScriptDef* Found = LXJQuestScripts::FindByEntryId(Anchor.EntryId);
		if (!TestNotNull(*FString::Printf(TEXT("FindByEntryId(%s) row exists"), Anchor.RowName), Found))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) QuestId"), Anchor.RowName),
			Found->QuestId, Anchor.QuestId);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) SubQuestId"), Anchor.RowName),
			Found->SubQuestId, Anchor.SubQuestId);
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) Directives"), Anchor.RowName),
			Found->Directives, FString(Anchor.Directives));
		TestEqual(*FString::Printf(TEXT("FindByEntryId(%s) DirectiveCount"), Anchor.RowName),
			Found->DirectiveCount, Anchor.DirectiveCount);
	}
	const FLXJQuestScriptDef* ByPair = LXJQuestScripts::FindByQuestAndSubQuest(199, 1);
	if (TestNotNull(TEXT("FindByQuestAndSubQuest(199, 1) exists"), ByPair))
	{
		TestEqual(TEXT("FindByQuestAndSubQuest(199, 1) EntryId"), ByPair->EntryId, 690);
		TestEqual(TEXT("FindByQuestAndSubQuest(199, 1) Comment"),
			ByPair->Comment, FString(TEXT("독 수집")));
	}
	TestNull(TEXT("quest 999 is not a row"), LXJQuestScripts::FindByQuestAndSubQuest(999, 0));
	TestNull(TEXT("subquest 99 of quest 1 is not a row"), LXJQuestScripts::FindByQuestAndSubQuest(1, 99));
	TestNull(TEXT("EntryId 1134 is not a row"), LXJQuestScripts::FindByEntryId(1134));
	return true;
}

#endif
