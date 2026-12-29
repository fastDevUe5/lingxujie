// Rows of the authoritative client ShadowGhostMotion (LXJ-655).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_ShadowGhostMotion, imported from Assets/Data/ShadowGhostMotion.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 6 entries of
// the fixed CN2025 client's Resource/Client/shadowGhost.bin (CMHFile version base 20040308, simple, decoded 219 B, strict UTF-8, 26 lines (1 leading blank + 1 #MOTIONID header + 6 CHT motion groups)). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJShadowGhostMotionTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJShadowGhostMotionRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column Group (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ShadowGhostMotion")
	FString Group;

	/** Authoritative column MotionId (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ShadowGhostMotion")
	int32 MotionId = 0;

	/** Authoritative column GroupIndex (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ShadowGhostMotion")
	int32 GroupIndex = 0;

	/** Authoritative column GroupCount (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ShadowGhostMotion")
	int32 GroupCount = 0;

	/** Authoritative column MotionCount (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ShadowGhostMotion")
	int32 MotionCount = 0;

	/** Authoritative column MotionIds (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ShadowGhostMotion")
	FString MotionIds;
};
