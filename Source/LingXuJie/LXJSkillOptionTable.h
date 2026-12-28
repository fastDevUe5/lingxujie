// Rows of the authoritative skill option list (LXJ-620).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_SkillOptionList, imported from Assets/Data/SkillOptionList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/SkillOptionList.bin lines (CMHFile version base 20040308, strict UTF-8, 27 lines): each
// line has 21 tab fields, no header: OptionId, Tier, GroupId, Level, OptionSkillId followed by 4
// (Attr, Value) pairs with unused pairs zero-padded at the tail. The row name is the decimal
// OptionId (1..27). The runtime meaning of Tier, GroupId, Level, the Attr codes 1..10, the Value
// unit and the OptionSkillId relation to SkillList is deliberately NOT interpreted, and no
// prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSkillOptionTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSkillOptionRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: the option row id (1..27 consecutive; also the decimal row name). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 OptionId = 0;

	/** Client line field 1: 1 on 9 rows, 2 on 18 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 Tier = 0;

	/** Client line field 2: one of 1/3/4/11..15; with Tier forms 9 groups of 3 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 GroupId = 0;

	/** Client line field 3: 1, 2 or 3 (each on 9 rows; each group reads 1,2,3). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 Level = 0;

	/** Client line field 4: 10800..10826 consecutive; 10800..10812 are SkillList SkillId rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 OptionSkillId = 0;

	/** Client line field 5: Attr code of the first pair (1..10; 0 marks an unused tail pair). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 Attr1 = 0;

	/** Client line field 6: decimal literal of the first pair (unit NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	float Value1 = 0.0f;

	/** Client line field 7: Attr code of the second pair (1..10; 0 marks an unused tail pair). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 Attr2 = 0;

	/** Client line field 8: decimal literal of the second pair (unit NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	float Value2 = 0.0f;

	/** Client line field 9: Attr code of the third pair (1..10; 0 marks an unused tail pair). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 Attr3 = 0;

	/** Client line field 10: decimal literal of the third pair (unit NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	float Value3 = 0.0f;

	/** Client line field 11: Attr code of the fourth pair (1..10; 0 marks an unused tail pair). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	int32 Attr4 = 0;

	/** Client line field 12: decimal literal of the fourth pair (unit NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkillOption")
	float Value4 = 0.0f;
};
