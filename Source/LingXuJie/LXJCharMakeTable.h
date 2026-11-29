// One row of the character-creation option table.
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/UI/DT_CharMakeOptions, imported from Assets/UI/CharMakeOptions.csv by
// Tools/build_charmake_table.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). No generated C++ arrays (deleted in P0).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJCharMakeTable.generated.h"

USTRUCT(BlueprintType)
struct FCharMakeOptionRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Which panel row this option belongs to: sex / hair / face / weapon. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Creation")
	FName Group;

	/** The client's own value: sex 0/1, hair and face style index, weapon the item id it starts with. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Creation")
	int32 Value = 0;

	/** The label the panel shows, straight from the client's table. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Creation")
	FString Label;

	/** Skeletal mesh to wear for this option (hair/face/weapon); empty until the swap steps use it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Creation")
	FString AssetPath;
};
