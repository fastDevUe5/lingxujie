#include "LXJIllusionMaterial.h"

#include "Engine/DataTable.h"
#include "LXJIllusionMaterialTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/Client/IllusionMaterial.bin (LXJ-653).
	const TCHAR* const GLXJIllusionMaterialTablePath =
		TEXT("/Game/Data/DT_IllusionMaterial.DT_IllusionMaterial");

	UDataTable* LXJGetIllusionMaterialTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJIllusionMaterialTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] IllusionMaterialTable: %s is missing; the IllusionMaterial catalog stays empty until the table is imported"),
						GLXJIllusionMaterialTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJIllusionMaterialDef LXJMakeIllusionMaterialDef(const FLXJIllusionMaterialRow& Row)
	{
		FLXJIllusionMaterialDef Def;
		Def.EntryId = Row.EntryId;
		Def.TextureFile = Row.TextureFile;
		Def.Empty2 = Row.Empty2;
		Def.ColorRGBA = Row.ColorRGBA;
		Def.Empty4 = Row.Empty4;
		Def.BlendMode = Row.BlendMode;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJIllusionMaterialDef> LXJBuildIllusionMaterialCatalog()
	{
		TArray<FLXJIllusionMaterialDef> Rows;
		UDataTable* Table = LXJGetIllusionMaterialTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJIllusionMaterialRow>. The row map order is not stable, so the catalog
		// is sorted by EntryId to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJIllusionMaterialRow* Row = Table->FindRow<FLXJIllusionMaterialRow>(
				Pair.Key, TEXT("LXJIllusionMaterials.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeIllusionMaterialDef(*Row));
			}
		}
		Rows.Sort([](const FLXJIllusionMaterialDef& A, const FLXJIllusionMaterialDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}
}

const TArray<FLXJIllusionMaterialDef>& LXJIllusionMaterials::All()
{
	static const TArray<FLXJIllusionMaterialDef> Catalog = LXJBuildIllusionMaterialCatalog();
	return Catalog;
}

const FLXJIllusionMaterialDef* LXJIllusionMaterials::FindByEntryId(int32 EntryId)
{
	for (const FLXJIllusionMaterialDef& Def : All())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}
