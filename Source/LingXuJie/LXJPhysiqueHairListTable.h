// Rows of the authoritative client physique hair list (LXJ-648).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_PhysiqueHairList, imported from Assets/Data/PhysiqueHairList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the lines of the fixed
// CN2025 client's Resource/Client/PhysiqueHairList.bin (CMHFile version base 20230131,
// aes-256-ecb-zero-key, 1758 B -> 1735 B, strict CP949): 193 CRLF lines with no trailing
// newline, two tab tokens per line. Token 0 is 0/1 (98 rows in a contiguous block then 95
// rows in a contiguous block), token 1 is a 5-digit id (104 distinct, 51178..65334; every id
// exists in DT_Item.ItemId). Row name = decimal 0-based EntryIndex (0..192). The column names
// Gender and ItemId are candidate labels; the runtime meaning is NOT interpreted and no
// prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPhysiqueHairListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPhysiqueHairListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** 0-based line index in source order (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PhysiqueHairList")
	int32 EntryIndex = 0;

	/** Source token 0, 0/1 (98 rows then 95 rows). Candidate label Gender; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PhysiqueHairList")
	int32 Gender = 0;

	/** Source token 1, 5-digit id; every id exists in DT_Item.ItemId. Candidate label ItemId; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PhysiqueHairList")
	int32 ItemId = 0;
};
