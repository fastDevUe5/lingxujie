// Rows of the authoritative tactic start info table (LXJ-639).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_TacticStartInfo, imported from Assets/Data/TacticStartInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/tacticstartinfo.bin rows (CMHFile version base 20040308, simple decode, 1514 B ->
// 1500 B, strict CP949, 17 lines x 20 tab-separated tokens, CRLF x 16 with no trailing newline):
// column 0 is TacticId (= the row name, 2000..2016), column 1 is the Korean DisplayName, column 6
// is the start effect file name; the other columns are literal integers. The column 4 raw token
// carries a trailing space on 16 rows (all but 2013) and is stored as the parsed integer Value4.
// The column semantics (MemberCount, Value3..Value5, TacticIdCopy and the six integer pairs
// PosX1..PosY6) are NOT interpreted (no consumer was found in client or lunaref) and no
// prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTacticStartInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTacticStartInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Column 0: 2000..2016; also the row name in decimal. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 TacticId = 0;

	/** Column 1: Korean name in CP949 (17 distinct values). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	FString DisplayName;

	/** Column 2: integer 3..7; equals the number of non-zero pairs in PosX1..PosY6 plus one on all 17 rows (NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 MemberCount = 0;

	/** Column 3: constant 8000 on all 17 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 Value3 = 0;

	/** Column 4: 14 distinct integers 0..295; the raw token carries a trailing space on 16 rows (NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 Value4 = 0;

	/** Column 5: 10 on 13 rows, 100 on row 2000, 200 on rows 2006/2012/2013 (NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 Value5 = 0;

	/** Column 6: jinNN_start.beff (NN = 01..17 in row order); disk files are JinNN_Start.beff in EffectScript. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	FString StartEffect;

	/** Column 7: equals TacticId on all 17 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 TacticIdCopy = 0;

	/** Column 8: x of signed pair 1 (columns 8..19 are six signed integer pairs; NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosX1 = 0;

	/** Column 9: y of signed pair 1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosY1 = 0;

	/** Column 10: x of signed pair 2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosX2 = 0;

	/** Column 11: y of signed pair 2. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosY2 = 0;

	/** Column 12: x of signed pair 3. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosX3 = 0;

	/** Column 13: y of signed pair 3. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosY3 = 0;

	/** Column 14: x of signed pair 4. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosX4 = 0;

	/** Column 15: y of signed pair 4. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosY4 = 0;

	/** Column 16: x of signed pair 5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosX5 = 0;

	/** Column 17: y of signed pair 5. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosY5 = 0;

	/** Column 18: x of signed pair 6. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosX6 = 0;

	/** Column 19: y of signed pair 6. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TacticStartInfo")
	int32 PosY6 = 0;
};
