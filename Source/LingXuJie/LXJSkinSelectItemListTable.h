// Rows of the authoritative client SkinSelectItemList (LXJ-651).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_SkinSelectItemList, imported from Assets/Data/SkinSelectItemList.csv
// by Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 24 data lines of
// the fixed CN2025 client's Resource/SkinSelectItemList.bin (CMHFile version base 20040308,
// simple, decoded 1853 B, strict EUC-KR): Index (1..24, also the row name), a Korean skin set
// name (SkinName, literal text including the '^s' token separator), LimitLevel (1, 6, ..., 66)
// and three equipment item ids (EquipItem1..3; 45 of the 72 ids resolve in ItemList, 27 do not).
// The runtime meaning of the columns is NOT interpreted and no prototype behaviour reads this
// table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSkinSelectItemListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSkinSelectItemListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source column 0: skin set index 1..24 (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkinSelectItemList")
	int32 Index = 0;

	/** Source column 1: Korean skin set name literal (contains '^s'). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkinSelectItemList")
	FString SkinName;

	/** Source column 2: candidate level limit (1, 6, ..., 66). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkinSelectItemList")
	int32 LimitLevel = 0;

	/** Source column 3: candidate equipment item id 1. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkinSelectItemList")
	int32 EquipItem1 = 0;

	/** Source column 4: candidate equipment item id 2. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkinSelectItemList")
	int32 EquipItem2 = 0;

	/** Source column 5: candidate equipment item id 3. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SkinSelectItemList")
	int32 EquipItem3 = 0;
};
