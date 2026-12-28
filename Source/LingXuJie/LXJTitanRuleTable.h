// Rows of the authoritative titan rules (LXJ-614).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_TitanRule, imported from Assets/Data/TitanRule.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/TitanRule.bin lines (CMHFile version base 20040308, simple, 501 B -> 487 B, UTF-8,
// 14 lines): each line is "#UPPER_SNAKE<TAB>integer", values 5..600000 (11 distinct).
// The rule meaning and unit are deliberately NOT interpreted.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTitanRuleTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTitanRuleRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: the literal rule key including its leading '#', e.g. "#TITAN_MAINTAIN_TIME". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanRule")
	FString RuleName;

	/** Client line field 1: the literal integer value (units and meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanRule")
	int32 Value = 0;
};
