// Rows of the authoritative AvatarEquip table (LXJ-638).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_AvatarEquip, imported from Assets/Data/AvatarEquip.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/AvatarEquip.bin lines (CMHFile version base 20230131, AES-256-ECB zero key, 99934 B ->
// 99915 B, strict UTF-8/ASCII): 1745 lines x 26 tab-separated integer tokens, CRLF x 1744 with no
// trailing newline and no header. All 26 columns are exposed as literal integers: column 0 is
// ItemId (51107..65334, 1745 distinct, every one a DT_Item row) and columns 1..25 are named
// Value1..Value25 because their meaning is NOT interpreted (Assets/Data/avatar_equip_schema.json
// carries the per-column histograms plus the candidate notes). The row name is the decimal ItemId.
// The meaning of the columns and any consumer are NOT proven and no prototype behaviour reads
// this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJAvatarEquipTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJAvatarEquipRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Column 0 (also the decimal row name): ItemId 51107..65334, 1745 distinct, 1745/1745 in ItemList. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 ItemId = 0;

	/** Column 1: literal 0/1/2 (0:47, 1:47, 2:1651); meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value1 = 0;

	/** Column 2: literal 0..0 (16 distinct values); meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value2 = 0;

	/** Column 3: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value3 = 0;

	/** Column 4: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value4 = 0;

	/** Column 5: literal 0/1 (0 on row 65173 only); meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value5 = 0;

	/** Column 6: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value6 = 0;

	/** Column 7: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value7 = 0;

	/** Column 8: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value8 = 0;

	/** Column 9: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value9 = 0;

	/** Column 10: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value10 = 0;

	/** Column 11: constant 1 on all 1745 rows; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value11 = 0;

	/** Column 12: constant 1 on all 1745 rows; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value12 = 0;

	/** Column 13: constant 1 on all 1745 rows; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value13 = 0;

	/** Column 14: literal 0/1/2; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value14 = 0;

	/** Column 15: literal 0/1/3 (0:356, 1:1383, 3:6); meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value15 = 0;

	/** Column 16: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value16 = 0;

	/** Column 17: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value17 = 0;

	/** Column 18: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value18 = 0;

	/** Column 19: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value19 = 0;

	/** Column 20: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value20 = 0;

	/** Column 21: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value21 = 0;

	/** Column 22: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value22 = 0;

	/** Column 23: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value23 = 0;

	/** Column 24: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value24 = 0;

	/** Column 25: literal 0/1; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "AvatarEquip")
	int32 Value25 = 0;
};
