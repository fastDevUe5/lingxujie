// Rows of the authoritative client WeatherEffect (LXJ-653).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_WeatherEffect, imported from Assets/Data/WeatherEffect.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 2 data lines of
// the fixed CN2025 client's Resource/Client/WeatherEffect.bin (CMHFile version base 20040308, simple, decoded 20 B, strict UTF-8). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJWeatherEffectTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJWeatherEffectRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source column 0 (derived): 0-based source line index 0..1 (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "WeatherEffect")
	int32 EntryIndex = 0;

	/** Source line literal text: one weather effect file name (Snow.chx / flower.chx). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "WeatherEffect")
	FString EffectFile;
};
