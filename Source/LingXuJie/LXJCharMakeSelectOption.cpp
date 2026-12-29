#include "LXJCharMakeSelectOption.h"

#include "Engine/DataTable.h"
#include "LXJCharMakeSelectOptionTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/CharMake_SelectOption.bin (LXJ-651).
	const TCHAR* const GLXJCharMakeSelectOptionTablePath =
		TEXT("/Game/Data/DT_CharMakeSelectOption.DT_CharMakeSelectOption");

	UDataTable* LXJGetCharMakeSelectOptionTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJCharMakeSelectOptionTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] CharMakeSelectOptionTable: %s is missing; the char make select option catalog stays empty until the table is imported"),
						GLXJCharMakeSelectOptionTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJCharMakeSelectOptionDef LXJMakeCharMakeSelectOptionDef(
		const FLXJCharMakeSelectOptionRow& Row)
	{
		FLXJCharMakeSelectOptionDef Def;
		Def.OptionKey = Row.OptionKey;
		Def.OptionCount = Row.OptionCount;
		Def.OptionNames = {
			Row.Option1Name, Row.Option2Name, Row.Option3Name, Row.Option4Name,
			Row.Option5Name, Row.Option6Name, Row.Option7Name, Row.Option8Name };
		Def.OptionValue1 = {
			Row.Option1Value1, Row.Option2Value1, Row.Option3Value1, Row.Option4Value1,
			Row.Option5Value1, Row.Option6Value1, Row.Option7Value1, Row.Option8Value1 };
		Def.OptionValue2 = {
			Row.Option1Value2, Row.Option2Value2, Row.Option3Value2, Row.Option4Value2,
			Row.Option5Value2, Row.Option6Value2, Row.Option7Value2, Row.Option8Value2 };
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJCharMakeSelectOptionDef> LXJBuildCharMakeSelectOptionCatalog()
	{
		TArray<FLXJCharMakeSelectOptionDef> Rows;
		UDataTable* Table = LXJGetCharMakeSelectOptionTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJCharMakeSelectOptionRow>. The row map order is not stable, so the
		// catalog is sorted by OptionKey to give All() a deterministic order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJCharMakeSelectOptionRow* Row = Table->FindRow<FLXJCharMakeSelectOptionRow>(
				Pair.Key, TEXT("LXJCharMakeSelectOptions.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeCharMakeSelectOptionDef(*Row));
			}
		}
		Rows.Sort([](const FLXJCharMakeSelectOptionDef& A, const FLXJCharMakeSelectOptionDef& B)
		{
			return A.OptionKey < B.OptionKey;
		});
		return Rows;
	}
}

const TArray<FLXJCharMakeSelectOptionDef>& LXJCharMakeSelectOptions::All()
{
	static const TArray<FLXJCharMakeSelectOptionDef> Catalog =
		LXJBuildCharMakeSelectOptionCatalog();
	return Catalog;
}

const FLXJCharMakeSelectOptionDef* LXJCharMakeSelectOptions::FindByOptionKey(
	const FString& OptionKey)
{
	for (const FLXJCharMakeSelectOptionDef& Def : All())
	{
		if (Def.OptionKey.Equals(OptionKey, ESearchCase::CaseSensitive))
		{
			return &Def;
		}
	}
	return nullptr;
}
