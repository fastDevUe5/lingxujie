#include "LXJQuestScript.h"

#include "Engine/DataTable.h"
#include "LXJQuestScriptTable.h"

namespace
{
	// Official UDataTable asset imported by Tools/authoritative_tables.py from the fixed CN2025
	// client's Resource/QuestScript/QuestScript.bin (LXJ-656).
	const TCHAR* const GLXJQuestScriptTablePath =
		TEXT("/Game/Data/DT_QuestScript.DT_QuestScript");

	UDataTable* LXJGetLXJQuestScriptTable()
	{
		// Same shape as LXJModList.cpp: a weak cache only avoids repeating the object lookup; a
		// collected asset is loaded again on demand.
		static TWeakObjectPtr<UDataTable> CachedTable;
		if (!CachedTable.IsValid())
		{
			CachedTable = LoadObject<UDataTable>(nullptr, GLXJQuestScriptTablePath);
			if (!CachedTable.IsValid())
			{
				static bool bMissingReported = false;
				if (!bMissingReported)
				{
					bMissingReported = true;
					UE_LOG(LogTemp, Error,
						TEXT("[LingXuJie] QuestScriptTable: %s is missing; the QuestScript catalog stays empty until the table is imported"),
						GLXJQuestScriptTablePath);
				}
			}
		}
		return CachedTable.Get();
	}

	FLXJQuestScriptDef LXJMakeLXJQuestScriptDef(const FLXJQuestScriptRow& Row)
	{
		FLXJQuestScriptDef Def;
		Def.EntryId = Row.EntryId;
		Def.QuestId = Row.QuestId;
		Def.SubQuestId = Row.SubQuestId;
		Def.SourceLine = Row.SourceLine;
		Def.Comment = Row.Comment;
		Def.DirectiveCount = Row.DirectiveCount;
		Def.Directives = Row.Directives;
		Def.LimitCount = Row.LimitCount;
		Def.TriggerCount = Row.TriggerCount;
		Def.NpcScriptCount = Row.NpcScriptCount;
		Def.NpcAddCount = Row.NpcAddCount;
		return Def;
	}

	// Unique names: the unity build puts this file in the same translation unit as the other
	// LXJ*Table readers whose anonymous-namespace helpers would collide.
	TArray<FLXJQuestScriptDef> LXJBuildLXJQuestScriptCatalog()
	{
		TArray<FLXJQuestScriptDef> Rows;
		UDataTable* Table = LXJGetLXJQuestScriptTable();
		if (!Table)
		{
			return Rows;
		}

		// Official row iteration: UDataTable::GetRowMap(); each row is read through
		// FindRow<FLXJQuestScriptRow>. The row map order is not stable, so the catalog is sorted by
		// EntryId to give All() the deterministic ascending source order.
		for (const TPair<FName, uint8*>& Pair : Table->GetRowMap())
		{
			const FLXJQuestScriptRow* Row = Table->FindRow<FLXJQuestScriptRow>(
				Pair.Key, TEXT("LXJQuestScripts.All"), false);
			if (Row)
			{
				Rows.Add(LXJMakeLXJQuestScriptDef(*Row));
			}
		}
		Rows.Sort([](const FLXJQuestScriptDef& A, const FLXJQuestScriptDef& B)
		{
			return A.EntryId < B.EntryId;
		});
		return Rows;
	}
}

const TArray<FLXJQuestScriptDef>& LXJQuestScripts::All()
{
	static const TArray<FLXJQuestScriptDef> Catalog = LXJBuildLXJQuestScriptCatalog();
	return Catalog;
}

const FLXJQuestScriptDef* LXJQuestScripts::FindByEntryId(int32 EntryId)
{
	for (const FLXJQuestScriptDef& Def : All())
	{
		if (Def.EntryId == EntryId)
		{
			return &Def;
		}
	}
	return nullptr;
}


const FLXJQuestScriptDef* LXJQuestScripts::FindByQuestAndSubQuest(int32 QuestId, int32 SubQuestId)
{
	for (const FLXJQuestScriptDef& Def : All())
	{
		if (Def.QuestId == QuestId && Def.SubQuestId == SubQuestId)
		{
			return &Def;
		}
	}
	return nullptr;
}
