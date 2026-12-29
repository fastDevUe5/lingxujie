// Rows of the authoritative client PlusItemEffect list (LXJ-650).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_PlusItemEffect, imported from Assets/Data/PlusItemEffect.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 6 records of the
// fixed CN2025 client's Resource/Client/PlusItemEffect.bin (CMHFile version base 20150413,
// mode aes-256-ecb-zero-key, 1742 B -> 1728 B, strict UTF-8): per record file.GetWord()
// ItemType followed by 20 file.GetString() .chx name tokens. Row name = decimal ItemType
// (1..6). The runtime meaning of the columns is NOT interpreted and no prototype behaviour
// reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJPlusItemEffectTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJPlusItemEffectRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Record header word (also the row name). Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	int32 ItemType = 0;

	/** Record name token 1 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName1;

	/** Record name token 2 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName2;

	/** Record name token 3 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName3;

	/** Record name token 4 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName4;

	/** Record name token 5 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName5;

	/** Record name token 6 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName6;

	/** Record name token 7 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName7;

	/** Record name token 8 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName8;

	/** Record name token 9 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName9;

	/** Record name token 10 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName10;

	/** Record name token 11 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName11;

	/** Record name token 12 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName12;

	/** Record name token 13 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName13;

	/** Record name token 14 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName14;

	/** Record name token 15 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName15;

	/** Record name token 16 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName16;

	/** Record name token 17 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName17;

	/** Record name token 18 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName18;

	/** Record name token 19 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName19;

	/** Record name token 20 (.chx file name), verbatim. Meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "PlusItemEffect")
	FString ChxName20;
};
