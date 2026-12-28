// Rows of the authoritative job skill table (LXJ-625).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_JobSkill, imported from Assets/Data/JobSkill.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/Jobskill.bin rows (CMHFile version base 20040308, simple decode, 466 B -> 452 B,
// strict UTF-8, 13 lines x 14 tab fields, CRLF with trailing CRLF, no header or blank line):
//   EntryId, Value1 .. Value13.
// The row name is the decimal EntryId.  Every field is a literal integer 0..100; the runtime
// meaning of the columns is NOT interpreted (no consumer was found in client or lunaref).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJJobSkillTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJJobSkillRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: unique row id, 1..13 consecutive ascending. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 EntryId = 0;

	/** Client line field 1: literal integer 60..100 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value1 = 0;

	/** Client line field 2: literal integer, 0 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value2 = 0;

	/** Client line field 3: literal integer 0..100 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value3 = 0;

	/** Client line field 4: literal integer, 0 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value4 = 0;

	/** Client line field 5: literal integer 0..100 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value5 = 0;

	/** Client line field 6: literal integer, 0 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value6 = 0;

	/** Client line field 7: literal integer, 0 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value7 = 0;

	/** Client line field 8: literal integer 0..100 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value8 = 0;

	/** Client line field 9: literal integer, 0 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value9 = 0;

	/** Client line field 10: literal integer, 0 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value10 = 0;

	/** Client line field 11: literal integer 0..90 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value11 = 0;

	/** Client line field 12: literal integer, 0 on every row (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value12 = 0;

	/** Client line field 13: literal integer 0..60 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "JobSkill")
	int32 Value13 = 0;
};
