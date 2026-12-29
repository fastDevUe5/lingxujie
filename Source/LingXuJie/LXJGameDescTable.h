// Rows of the authoritative client GameDesc (LXJ-662).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_GameDesc, imported from Assets/Data/GameDesc.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 16 directives of
// the fixed CN2025 client's Ini/GameDesc.bin (CMHFile version base 20150413, aes-256-ecb-zero-key,
// decoded 286 B, strict GBK, 23 CRLF lines, 16 '*NAME value' directives separated by 8 blank lines).
//
// Row name = directive name without the leading '*'. Column meaning comes from the decompiled
// reference client's LoadGameDesc reader; no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJGameDescTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJGameDescRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative Directive = literal directive token including '*' (e.g. *DISPWIDTH) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GameDesc")
	FString Directive = TEXT("");

	/** Reference reader accessor for this directive (dword/bool/byte/string/float/float2) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GameDesc")
	FString ValueType = TEXT("");

	/** Authoritative TextValue = GetString payload for string directives; empty otherwise */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GameDesc")
	FString TextValue = TEXT("");

	/** Authoritative IntValue = GetDword/GetBool/GetByte payload; 0 otherwise */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GameDesc")
	int32 IntValue = 0;

	/** Authoritative FloatValue = first GetFloat payload (float / float2); 0.0 otherwise */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GameDesc")
	float FloatValue = 0.0f;

	/** Authoritative FloatValue2 = second GetFloat payload (float2); 0.0 otherwise */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "GameDesc")
	float FloatValue2 = 0.0f;
};
