#include "LXJPetSpeechList.h"

#include "Engine/DataTable.h"
#include "LXJPetSpeechListTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/PetSpeechList.bin (LXJ-646).
	const TCHAR* const GPetSpeechListTablePath =
		TEXT("/Game/Data/DT_PetSpeechList.DT_PetSpeechList");

	UDataTable* GetPetSpeechListTable()
	{
		// Same shape as GetItemMixListTable in LXJItemMixList.cpp: a weak cache only avoids
		// repeating the object lookup; a collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GPetSpeechListTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] PetSpeechListTable: %s is missing; the pet speech list catalog stays empty until the table is imported"),
						GPetSpeechListTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJPetSpeechListDef MakePetSpeechListDef(const FLXJPetSpeechListRow& Row)
	{
		FLXJPetSpeechListDef Def;
		Def.SpeechId = Row.SpeechId;
		Def.SpeechText = Row.SpeechText;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJPetSpeechListDef> BuildPetSpeechListCatalog()
	{
		TArray<FLXJPetSpeechListDef> Rows;
		UDataTable* Table = GetPetSpeechListTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap() (Engine/Classes/Engine/DataTable.h);
		// each row is read through FindRow<FLXJPetSpeechListRow> so the row struct is checked
		// by the engine. The row map order is not stable, so the catalog is sorted by SpeechId
		// to give All() the deterministic source order (ascending).
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJPetSpeechListRow* Row = Table->FindRow<FLXJPetSpeechListRow>(
				Pair.Key, TEXT("LXJPetSpeechLists.All"), false);
			if (Row)
			{
				Rows.Add(MakePetSpeechListDef(*Row));
			}
		}
		Rows.Sort([](const FLXJPetSpeechListDef& A, const FLXJPetSpeechListDef& B)
		{
			return A.SpeechId < B.SpeechId;
		});
		return Rows;
	}

	/** All 689 client rows in SpeechId order. */
	const TArray<FLXJPetSpeechListDef>& PetSpeechListCatalog()
	{
		static const TArray<FLXJPetSpeechListDef> Rows = BuildPetSpeechListCatalog();
		return Rows;
	}
}

const TArray<FLXJPetSpeechListDef>& LXJPetSpeechLists::All()
{
	return PetSpeechListCatalog();
}

const FLXJPetSpeechListDef* LXJPetSpeechLists::FindBySpeechId(int32 SpeechId)
{
	for (const FLXJPetSpeechListDef& Def : PetSpeechListCatalog())
	{
		if (Def.SpeechId == SpeechId)
		{
			return &Def;
		}
	}
	return nullptr;
}
