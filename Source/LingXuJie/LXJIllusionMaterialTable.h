// Rows of the authoritative client IllusionMaterial (LXJ-653).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_IllusionMaterial, imported from Assets/Data/IllusionMaterial.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 2 data lines of
// the fixed CN2025 client's Resource/Client/IllusionMaterial.bin (CMHFile version base 20040308, simple, decoded 87 B, strict UTF-8). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJIllusionMaterialTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJIllusionMaterialRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source column 0: literal decimal 1..2 (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "IllusionMaterial")
	int32 EntryId = 0;

	/** Source column 1: literal texture file name (arrow_red.tga / arrow_blue.tga). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "IllusionMaterial")
	FString TextureFile;

	/** Source column 2: empty on both rows (2/2). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "IllusionMaterial")
	FString Empty2;

	/** Source column 3: literal '255 255 255 255' on both rows. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "IllusionMaterial")
	FString ColorRGBA;

	/** Source column 4: empty on both rows (2/2). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "IllusionMaterial")
	FString Empty4;

	/** Source column 5: literal 'ADDITIVE' on both rows. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "IllusionMaterial")
	FString BlendMode;
};
