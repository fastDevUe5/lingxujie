// Rows of the authoritative client Item_DragonBlessingOptionInfo (LXJ-654).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_ItemDragonBlessingOptionInfo, imported from Assets/Data/Item_DragonBlessingOptionInfo.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 4 data lines of
// the fixed CN2025 client's Resource/Client/Item_DragonBlessingOptionInfo.bin (CMHFile version base 20230131, aes-256-ecb-zero-key, decoded 838 B, strict CP949, 5 lines (1 header + 4 rows x 33 tab tokens)). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJItemDragonBlessingOptionInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJItemDragonBlessingOptionInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column Kind (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	FString Kind;

	/** Authoritative column Value1 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value1 = 0;

	/** Authoritative column Value2 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value2 = 0;

	/** Authoritative column Value3 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value3 = 0;

	/** Authoritative column Value4 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value4 = 0;

	/** Authoritative column Value5 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value5 = 0;

	/** Authoritative column Value6 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value6 = 0;

	/** Authoritative column Value7 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value7 = 0;

	/** Authoritative column Value8 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value8 = 0;

	/** Authoritative column Value9 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value9 = 0;

	/** Authoritative column Value10 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value10 = 0;

	/** Authoritative column Value11 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value11 = 0;

	/** Authoritative column Value12 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value12 = 0;

	/** Authoritative column Value13 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value13 = 0;

	/** Authoritative column Value14 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value14 = 0;

	/** Authoritative column Value15 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value15 = 0;

	/** Authoritative column Value16 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value16 = 0;

	/** Authoritative column Value17 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value17 = 0;

	/** Authoritative column Value18 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value18 = 0;

	/** Authoritative column Value19 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value19 = 0;

	/** Authoritative column Value20 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value20 = 0;

	/** Authoritative column Value21 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value21 = 0;

	/** Authoritative column Value22 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value22 = 0;

	/** Authoritative column Value23 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value23 = 0;

	/** Authoritative column Value24 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value24 = 0;

	/** Authoritative column Value25 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value25 = 0;

	/** Authoritative column Value26 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value26 = 0;

	/** Authoritative column Value27 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value27 = 0;

	/** Authoritative column Value28 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value28 = 0;

	/** Authoritative column Value29 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value29 = 0;

	/** Authoritative column Value30 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value30 = 0;

	/** Authoritative column Value31 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value31 = 0;

	/** Authoritative column Value32 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item_DragonBlessingOptionInfo")
	int32 Value32 = 0;
};
