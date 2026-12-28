// Rows of the authoritative unique item option list table (LXJ-627).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_UniqueItemOptionList, imported from Assets/Data/UniqueItemOptionList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/UniqueItemOptionList.bin rows (CMHFile version base 20040308, simple decode,
// 32605 B -> 32591 B, strict UTF-8, 411 lines x 20 tab fields, CRLF with no trailing newline):
//   OptionId, ModelFile, WorldModelFile, Flag1, Flag2, MixBaseId, Value1..Value14.
// The row name is the decimal OptionId.  ModelFile / WorldModelFile are literal file-name text;
// Flag1, Flag2, MixBaseId and Value1..Value14 are literal integers; the runtime meaning of the
// columns is NOT interpreted (no consumer was found in client or lunaref).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJUniqueItemOptionTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJUniqueItemOptionRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 0: unique row id, 37500..65168 ascending, 411 distinct. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 OptionId = 0;

	/** Client line field 1: text file name (47 distinct, 'nofile' on 41 rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	FString ModelFile;

	/** Client line field 2: text file name (47 distinct, 'nofile' on 41 rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	FString WorldModelFile;

	/** Client line field 3: literal integer 0/1 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Flag1 = 0;

	/** Client line field 4: literal integer 0/1 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Flag2 = 0;

	/** Client line field 5: literal integer, 0 on 339 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 MixBaseId = 0;

	/** Client line field 6: literal integer -50..300 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value1 = 0;

	/** Client line field 7: literal integer -50..150 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value2 = 0;

	/** Client line field 8: literal integer 0..25 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value3 = 0;

	/** Client line field 9: literal integer -35..50 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value4 = 0;

	/** Client line field 10: literal integer -9..10 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value5 = 0;

	/** Client line field 11: literal integer -6..7 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value6 = 0;

	/** Client line field 12: literal integer -8..10 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value7 = 0;

	/** Client line field 13: literal integer -8..10 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value8 = 0;

	/** Client line field 14: literal integer, 0 on all 411 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value9 = 0;

	/** Client line field 15: literal integer -35..50 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value10 = 0;

	/** Client line field 16: literal integer -12..15 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value11 = 0;

	/** Client line field 17: literal integer, 0 on all 411 rows (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value12 = 0;

	/** Client line field 18: literal integer 0..5 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value13 = 0;

	/** Client line field 19: literal integer 0..200 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "UniqueItemOption")
	int32 Value14 = 0;
};
