// Rows of the authoritative client QuestScript (LXJ-656).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_QuestScript, imported from Assets/Data/QuestScript.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 1133 entries of
// the fixed CN2025 client's Resource/QuestScript/QuestScript.bin (CMHFile version base 20230131, aes-256-ecb-zero-key, decoded 295585 B, strict CP949, 7892 lines: $QUEST / { / $SUBQUEST / { / #KIND rest / } blocks).
//
// Column meaning is NOT interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJQuestScriptTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJQuestScriptRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Derived EntryId = 1-based order of $SUBQUEST blocks (1..1133) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 EntryId = 0;

	/** Authoritative QuestId literal from '$QUEST <id>' */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 QuestId = 0;

	/** Authoritative SubQuestId literal from '$SUBQUEST <id>' */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 SubQuestId = 0;

	/** Derived SourceLine = 1-based decoded line of the $SUBQUEST line */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 SourceLine = 0;

	/** Authoritative Comment = text after '{' on the subquest brace line */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	FString Comment = TEXT("");

	/** Derived DirectiveCount = number of directive lines in the subquest */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 DirectiveCount = 0;

	/** Authoritative Directives = '#KIND rest' lines joined with newline (whitespace normalised) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	FString Directives = TEXT("");

	/** Derived LimitCount = number of #LIMIT directives */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 LimitCount = 0;

	/** Derived TriggerCount = number of #TRIGGER directives */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 TriggerCount = 0;

	/** Derived NpcScriptCount = number of #NPCSCRIPT directives */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 NpcScriptCount = 0;

	/** Derived NpcAddCount = number of #NPCADD directives */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "QuestScript")
	int32 NpcAddCount = 0;
};
