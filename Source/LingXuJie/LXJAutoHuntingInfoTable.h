// Rows of the authoritative auto hunting info table (LXJ-641).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_AutoHuntingInfo, imported from Assets/Data/AutoHuntingInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the active rows of the
// fixed CN2025 client's Resource/AutoHuntingInfo.bin (CMHFile version base 20230131,
// aes-256-ecb-zero-key, 862 B -> 844 B, strict CP949): 23 CRLF lines with no trailing newline,
// 2 plain '//' header comments and 3 commented-out '//#BUFF_SKILL' lines that are NOT emitted.
// The 18 active rows are 1 '#HEALING_SKILL' line and 17 '#BUFF_SKILL' lines of 5 tab tokens;
// the HEALING line has no SelfTarget cell, stored as SelfTarget = -1 (absent). The row name is
// Kind + '_' + decimal SkillIdx. The meaning of the columns and any consumer are NOT proven
// (text scan of client + .scratch/lunaref_utf8 found no reference) and no prototype behaviour
// reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJAutoHuntingInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJAutoHuntingInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Row-name prefix: "HEALING_SKILL" or "BUFF_SKILL" (source token without the leading '#'). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AutoHuntingInfo")
	FString Kind;

	/** Source token after the Kind: integer SkillIdx (17 distinct over 18 rows; 900 appears twice). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AutoHuntingInfo")
	int32 SkillIdx = 0;

	/** Source token 3: integer JinSkillIdx; 0 on 8 BUFF rows, non-zero on 10 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AutoHuntingInfo")
	int32 JinSkillIdx = 0;

	/**
	 * Source token 4: integer SelfTarget (0 on 5 BUFF rows, 1 on 12 BUFF rows). The HEALING_SKILL
	 * line has no SelfTarget cell and stores the sentinel -1 (absent).
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AutoHuntingInfo")
	int32 SelfTarget = 0;

	/** Source token 5: Korean CP949 name (17 distinct over 18 rows; differs from SkillList names). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AutoHuntingInfo")
	FString DisplayName;
};
