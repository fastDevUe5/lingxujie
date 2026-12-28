// Rows of the authoritative item rare option matrix (LXJ-615).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_ItemRareOptionInfo, imported from Assets/Data/ItemRareOptionInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/Item_RareOptionInfo.bin matrix (CMHFile version base 20150413, AES-256-ECB zero key,
// 1,822 B -> 1,799 B, strict UTF-8, 18 lines): 1 header line of 39 tab tokens ("@KIND" followed
// by 19 ("Min", stat) pairs) + 3 single-field '@' group rows + 14 '#KIND' rows of 38 integers.
// The stat codes are the literal client header tokens; their meaning and unit (flat? percent?)
// are deliberately NOT interpreted and no prototype behaviour reads this matrix.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJItemRareOptionInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJItemRareOptionInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client row field 0: the literal kind key including its leading '#', e.g. "#GUM". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	FString Kind;

	/** Nearest preceding single-field '@' group row, e.g. "@WEAPONS". Literal token, not interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	FString Section;

	/** Client header token "GENGOL(Max)" column: the literal integer (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 GENGOL_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 GENGOL_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 MINCHUB_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 MINCHUB_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 CHERYUK_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 CHERYUK_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 SIMMEK_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 SIMMEK_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 LIFE_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 LIFE_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 NAERYUK_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 NAERYUK_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 SHIELD_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 SHIELD_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 PHYATT_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 PHYATT_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 PHYDEF_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 PHYDEF_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 FIRE_AT_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 FIRE_AT_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 EARTH_AT_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 EARTH_AT_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 IRON_AT_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 IRON_AT_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 WATER_AT_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 WATER_AT_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 TREE_AT_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 TREE_AT_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 FIRE_DF_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 FIRE_DF_Max = 0;

	/** Client header spells this stat "EATRH_DF"; the misspelling is kept verbatim. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 EATRH_DF_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 EATRH_DF_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 IRON_DF_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 IRON_DF_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 WATER_DF_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 WATER_DF_Max = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 TREE_DF_Min = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ItemRareOptionInfo")
	int32 TREE_DF_Max = 0;
};
