// Rows of the authoritative client CharMake_SelectOption (LXJ-651).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_CharMakeSelectOption, imported from Assets/Data/CharMake_SelectOption.csv
// by Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 8 data lines of
// the fixed CN2025 client's Resource/Client/CharMake_SelectOption.bin (CMHFile version base
// 20040308, simple, decoded 1088 B, strict GBK): an option category key (OptionKey, also the
// row name, e.g. CMID_SexType), the declared slot count (OptionCount, 1/2/6/8) and up to 8
// (OptionName, Value1, Value2) triples. Unused slots are the empty string and 0. The runtime
// meaning of the columns is NOT interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJCharMakeSelectOptionTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJCharMakeSelectOptionRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source column 0: option category key (e.g. CMID_SexType), also the row name. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString OptionKey;

	/** Source column 1: declared option slot count (1, 2, 6 or 8). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 OptionCount = 0;

	/** Option slot 1 name (empty when unused). Literal source text, meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option1Name;

	/** Option slot 1 Value1 literal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option1Value1 = 0;

	/** Option slot 1 Value2 literal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option1Value2 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option2Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option2Value1 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option2Value2 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option3Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option3Value1 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option3Value2 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option4Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option4Value1 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option4Value2 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option5Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option5Value1 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option5Value2 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option6Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option6Value1 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option6Value2 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option7Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option7Value1 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option7Value2 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	FString Option8Name;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option8Value1 = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "CharMakeSelectOption")
	int32 Option8Value2 = 0;
};
