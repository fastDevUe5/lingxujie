// Rows of the authoritative client KyungGongInfo (LXJ-654).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_KyungGongInfo, imported from Assets/Data/KyungGongInfo.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 5 data lines of
// the fixed CN2025 client's Resource/KyungGongInfo.bin (CMHFile version base 20040308, simple, decoded 194 B, strict CP949, 5 rows x 9 tab columns). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJKyungGongInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJKyungGongInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column EntryId (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 EntryId = 0;

	/** Authoritative column DisplayName (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	FString DisplayName;

	/** Authoritative column Value2 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 Value2 = 0;

	/** Authoritative column Value3 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 Value3 = 0;

	/** Authoritative column Value4 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 Value4 = 0;

	/** Authoritative column Value5 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 Value5 = 0;

	/** Authoritative column Value6 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 Value6 = 0;

	/** Authoritative column Value7 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 Value7 = 0;

	/** Authoritative column Value8 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "KyungGongInfo")
	int32 Value8 = 0;
};
