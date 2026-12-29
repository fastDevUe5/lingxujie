#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "LXJPetSpeechList.h"
#include "LXJPetSpeechListTable.h"
#include "Engine/DataTable.h"

// LXJ-646: the imported DataTable asset is the contract: the 689 data rows of
// Resource/Client/PetSpeechList.bin (GBK, 2 tab tokens per line, no header/comment/blank line).
// Row name = decimal SpeechId 1..762 (689 distinct, strictly ascending, 73 missing ids in 7
// ranges); SpeechText is the inner text of the double-quoted source token 1 (660 distinct,
// length 2..20, 15 contain a comma). Column names are candidate labels, not interpreted.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetSpeechListTableTest,
	"LingXuJie.PetSpeechList.Table",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetSpeechListTableTest::RunTest(const FString& Parameters)
{
	UDataTable* Table = LoadObject<UDataTable>(nullptr,
		TEXT("/Game/Data/DT_PetSpeechList.DT_PetSpeechList"));
	if (!TestNotNull(TEXT("pet speech list table loads"), Table))
	{
		return false;
	}
	TestEqual(TEXT("all 689 PetSpeechList.bin data rows are present"),
		Table->GetRowMap().Num(), 689);

	// Anchor rows: complete source-row values from pet_speech_list_schema.json.
	struct FAnchor
	{
		int32 SpeechId;
		const TCHAR* SpeechText;
	};
	const FAnchor Anchors[] = {
		{ 1, TEXT("吱吱~") },
		{ 2, TEXT("咻~") },
		{ 3, TEXT("好困喔 =_= ~") },
		{ 43, TEXT("呀, 好饿喔..／＿＼!") },
		{ 301, TEXT("一起去~>3<") },
		{ 501, TEXT("噜~ 噜~~") },
		{ 761, TEXT("没有你~我会很孤独的!") },
		{ 762, TEXT("竟如此的弱，快些起来啦!") },
	};
	for (const FAnchor& Anchor : Anchors)
	{
		const FString RowName = FString::FromInt(Anchor.SpeechId);
		const FLXJPetSpeechListRow* Row = Table->FindRow<FLXJPetSpeechListRow>(
			FName(*RowName), TEXT("PetSpeechListTableTest"), false);
		if (!TestNotNull(*FString::Printf(TEXT("row %d exists"), Anchor.SpeechId), Row))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("row %d SpeechId"), Anchor.SpeechId), Row->SpeechId,
			Anchor.SpeechId);
		TestEqual(*FString::Printf(TEXT("row %d SpeechText"), Anchor.SpeechId), Row->SpeechText,
			FString(Anchor.SpeechText));
	}

	int32 BadRowNames = 0;
	int32 IdMin = MAX_int32;
	int32 IdMax = MIN_int32;
	TSet<int32> Ids;
	TSet<FString> Texts;
	TMap<FString, int32> TextCounts;
	int32 TextMinLength = MAX_int32;
	int32 TextMaxLength = MIN_int32;
	int32 CommaTexts = 0;

	// Column 0 of the CSV (the row name) must equal the decimal SpeechId on every row, with
	// the canonical decimal spelling preserved. Official UDataTable row lookup goes through
	// FName, whose comparisons ignore case; the exact stored spelling is asserted here.
	for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
	{
		const FLXJPetSpeechListRow* Row = Table->FindRow<FLXJPetSpeechListRow>(
			Pair.Key, TEXT("PetSpeechListTableTest"), false);
		if (!Row)
		{
			continue;
		}
		const FString ExpectedName = FString::FromInt(Row->SpeechId);
		if (!Pair.Key.ToString().Equals(ExpectedName, ESearchCase::CaseSensitive))
		{
			++BadRowNames;
		}
		Ids.Add(Row->SpeechId);
		IdMin = FMath::Min(IdMin, Row->SpeechId);
		IdMax = FMath::Max(IdMax, Row->SpeechId);
		Texts.Add(Row->SpeechText);
		TextMinLength = FMath::Min(TextMinLength, Row->SpeechText.Len());
		TextMaxLength = FMath::Max(TextMaxLength, Row->SpeechText.Len());
		if (Row->SpeechText.Contains(TEXT(",")))
		{
			++CommaTexts;
		}
		++TextCounts.FindOrAdd(Row->SpeechText);
	}
	TestEqual(TEXT("row names equal the decimal SpeechId on all 689 rows"), BadRowNames, 0);
	TestEqual(TEXT("SpeechId has 689 distinct values"), Ids.Num(), 689);
	TestEqual(TEXT("SpeechId minimum"), IdMin, 1);
	TestEqual(TEXT("SpeechId maximum"), IdMax, 762);
	TestEqual(TEXT("SpeechText has 660 distinct values"), Texts.Num(), 660);
	TestEqual(TEXT("shortest SpeechText length"), TextMinLength, 2);
	TestEqual(TEXT("longest SpeechText length"), TextMaxLength, 20);
	TestEqual(TEXT("15 SpeechText values contain a comma"), CommaTexts, 15);

	int32 DuplicateTexts = 0;
	int32 MaxDuplicateCount = 0;
	for (const TPair<FString, int32>& Pair : TextCounts)
	{
		if (Pair.Value > 1)
		{
			++DuplicateTexts;
		}
		MaxDuplicateCount = FMath::Max(MaxDuplicateCount, Pair.Value);
	}
	TestEqual(TEXT("17 SpeechText values repeat"), DuplicateTexts, 17);
	TestEqual(TEXT("a SpeechText repeats at most 5 times"), MaxDuplicateCount, 5);

	int32 MissingIds = 0;
	for (int32 Id = 1; Id <= 762; ++Id)
	{
		if (!Ids.Contains(Id))
		{
			++MissingIds;
		}
	}
	TestEqual(TEXT("73 SpeechIds are absent in 1..762"), MissingIds, 73);

	const int32 GapEndpoints[] = {
		506, 520, 526, 540, 546, 550, 556, 560, 571, 585, 588, 590, 596, 610
	};
	for (const int32 Id : GapEndpoints)
	{
		const FString RowName = FString::FromInt(Id);
		TestEqual(*FString::Printf(TEXT("gap id %d is absent"), Id),
			Table->FindRow<FLXJPetSpeechListRow>(
				FName(*RowName), TEXT("PetSpeechListTableTest"), false) != nullptr ? 1 : 0, 0);
	}
	const int32 PresentNeighbours[] = {
		505, 521, 541, 545, 551, 555, 561, 570, 586, 587, 591, 595, 611
	};
	for (const int32 Id : PresentNeighbours)
	{
		const FString RowName = FString::FromInt(Id);
		const FLXJPetSpeechListRow* Row = Table->FindRow<FLXJPetSpeechListRow>(
			FName(*RowName), TEXT("PetSpeechListTableTest"), false);
		if (TestNotNull(*FString::Printf(TEXT("neighbour id %d exists"), Id), Row))
		{
			TestEqual(*FString::Printf(TEXT("neighbour id %d SpeechId"), Id), Row->SpeechId, Id);
		}
	}

	const FLXJPetSpeechListRow* BadRow = Table->FindRow<FLXJPetSpeechListRow>(
		FName(TEXT("abc")), TEXT("PetSpeechListTableTest"), false);
	TestEqual(TEXT("non-numeric row name is not a row"), BadRow != nullptr ? 1 : 0, 0);
	return true;
}

// LXJ-646: the read-only reader returns the same contract in ascending SpeechId order.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJPetSpeechListReaderTest,
	"LingXuJie.PetSpeechList.Reader",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJPetSpeechListReaderTest::RunTest(const FString& Parameters)
{
	const TArray<FLXJPetSpeechListDef>& All = LXJPetSpeechLists::All();
	if (!TestEqual(TEXT("reader returns all 689 client rows"), All.Num(), 689))
	{
		return false;
	}
	TestEqual(TEXT("first row SpeechId"), All[0].SpeechId, 1);
	TestEqual(TEXT("first row SpeechText"), All[0].SpeechText, FString(TEXT("吱吱~")));
	TestEqual(TEXT("last row SpeechId"), All[688].SpeechId, 762);
	TestEqual(TEXT("last row SpeechText"), All[688].SpeechText,
		FString(TEXT("竟如此的弱，快些起来啦!")));

	int32 OrderViolations = 0;
	for (int32 Index = 1; Index < All.Num(); ++Index)
	{
		if (All[Index - 1].SpeechId >= All[Index].SpeechId)
		{
			++OrderViolations;
		}
	}
	TestEqual(TEXT("rows are in strictly ascending SpeechId order"), OrderViolations, 0);

	int32 Unfindable = 0;
	for (const FLXJPetSpeechListDef& Def : All)
	{
		const FLXJPetSpeechListDef* Found = LXJPetSpeechLists::FindBySpeechId(Def.SpeechId);
		if (!Found || Found->SpeechId != Def.SpeechId ||
			!Found->SpeechText.Equals(Def.SpeechText, ESearchCase::CaseSensitive))
		{
			++Unfindable;
		}
	}
	TestEqual(TEXT("FindBySpeechId finds every catalog row"), Unfindable, 0);

	const FLXJPetSpeechListDef* Anchor43 = LXJPetSpeechLists::FindBySpeechId(43);
	if (TestNotNull(TEXT("SpeechId 43 exists"), Anchor43))
	{
		TestEqual(TEXT("SpeechId 43 SpeechText"), Anchor43->SpeechText,
			FString(TEXT("呀, 好饿喔..／＿＼!")));
	}
	const FLXJPetSpeechListDef* Anchor761 = LXJPetSpeechLists::FindBySpeechId(761);
	if (TestNotNull(TEXT("SpeechId 761 exists"), Anchor761))
	{
		TestEqual(TEXT("SpeechId 761 SpeechText"), Anchor761->SpeechText,
			FString(TEXT("没有你~我会很孤独的!")));
	}
	TestNull(TEXT("SpeechId 506 is not a row"), LXJPetSpeechLists::FindBySpeechId(506));
	TestNull(TEXT("SpeechId 540 is not a row"), LXJPetSpeechLists::FindBySpeechId(540));
	TestNull(TEXT("SpeechId 600 is not a row"), LXJPetSpeechLists::FindBySpeechId(600));
	TestNull(TEXT("SpeechId 0 is not a row"), LXJPetSpeechLists::FindBySpeechId(0));
	TestNull(TEXT("SpeechId 763 is not a row"), LXJPetSpeechLists::FindBySpeechId(763));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
