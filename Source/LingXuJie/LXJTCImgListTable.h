// Rows of the authoritative client TCImgList (LXJ-655).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_TCImgList, imported from Assets/Data/TCImgList.csv by Tools/authoritative_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 254 entries of
// the fixed CN2025 client's Resource/Client/TCImgList.bin (CMHFile version base 20230131, aes-256-ecb-zero-key, decoded 22509 B, strict UTF-8, 255 lines (1 declared-count header + 254 rows; 30 source tokens)). Column meaning is NOT
// interpreted and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTCImgListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTCImgListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Authoritative column EntryIndex (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 EntryIndex = 0;

	/** Authoritative column IdCount (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 IdCount = 0;

	/** Authoritative column Id1 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id1 = 0;

	/** Authoritative column Id2 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id2 = 0;

	/** Authoritative column Id3 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id3 = 0;

	/** Authoritative column Id4 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id4 = 0;

	/** Authoritative column Id5 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id5 = 0;

	/** Authoritative column Id6 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id6 = 0;

	/** Authoritative column Id7 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id7 = 0;

	/** Authoritative column Id8 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id8 = 0;

	/** Authoritative column Id9 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id9 = 0;

	/** Authoritative column Id10 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id10 = 0;

	/** Authoritative column Id11 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id11 = 0;

	/** Authoritative column Id12 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id12 = 0;

	/** Authoritative column Id13 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id13 = 0;

	/** Authoritative column Id14 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id14 = 0;

	/** Authoritative column Id15 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id15 = 0;

	/** Authoritative column Id16 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id16 = 0;

	/** Authoritative column Id17 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id17 = 0;

	/** Authoritative column Id18 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id18 = 0;

	/** Authoritative column Id19 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id19 = 0;

	/** Authoritative column Id20 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id20 = 0;

	/** Authoritative column Id21 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id21 = 0;

	/** Authoritative column Id22 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id22 = 0;

	/** Authoritative column Id23 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id23 = 0;

	/** Authoritative column Id24 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id24 = 0;

	/** Authoritative column Id25 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Id25 = 0;

	/** Authoritative column Value1 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Value1 = 0;

	/** Authoritative column Value2 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Value2 = 0;

	/** Authoritative column Value3 (literal; meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TCImgList")
	int32 Value3 = 0;
};
