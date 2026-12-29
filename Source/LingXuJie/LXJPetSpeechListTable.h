// Rows of the authoritative pet speech list table (LXJ-646).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_PetSpeechList, imported from Assets/Data/PetSpeechList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/Client/PetSpeechList.bin lines (CMHFile version base 20150413, aes-256-ecb-zero-key,
// 14846 B -> 14826 B, strict GBK, 689 lines x 2 tab tokens, CRLF x 688 with no trailing newline,
// no header/comment/blank line): token 0 is the canonical decimal SpeechId (1..762, 689 distinct,
// strictly ascending, 73 missing ids in 7 ranges) and token 1 is a double-quoted speech text whose
// inner text is stored verbatim in SpeechText (0 inner quotes, 15 texts contain a comma, 660
// distinct texts, length 2..20). Row name = decimal SpeechId. The meaning of the columns is NOT
// interpreted (no consumer was found in client or lunaref) and no prototype behaviour reads this
// table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPetSpeechListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPetSpeechListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Canonical decimal SpeechId 1..762 (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetSpeechList")
	int32 SpeechId = 0;

	/** Inner text of the double-quoted source token 1, stored verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PetSpeechList")
	FString SpeechText;
};
