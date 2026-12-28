// Rows of the authoritative titan list table (LXJ-640).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_TitanList, imported from Assets/Data/TitanList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/TitanList.bin rows (CMHFile version base 20040308, simple decode, 6223 B -> 6209 B,
// strict CP949, 21 lines = header '20' + 20 data lines x 97 tab-separated tokens, CRLF x 20 with
// no trailing newline): column 0 is EntryId (= the row name, 1..20), column 1 the Korean
// DisplayName (20 distinct), column 2 the constant model file titan_b.chx, column 3 the
// constant mod file t_bone_h01_lod2.mod, columns 4/35/66 are literal '#' separators, and
// columns 5..34, 36..65, 67..96 are 90 literal integers exposed as Value1..Value90 in three
// consecutive 30-column blocks (block 1 = Value1..Value30, block 2 = Value31..Value60,
// block 3 = Value61..Value90). Block 1 is all zero on EntryId 4, 8, 12, 16, 20 and the
// maximum integer is 3420000. The semantics of Value1..Value90 are NOT interpreted (no consumer
// was found in client or lunaref) and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTitanListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTitanListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Column 0 (also the decimal row name): EntryId 1..20, 20 distinct contiguous values. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 EntryId = 0;

	/** Column 1: Korean name in CP949, 20 distinct values of 2..6 characters. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	FString DisplayName;

	/** Column 2: constant titan_b.chx on all 20 rows (study extracted/Titan, 30370 B, exact case). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	FString ChxName;

	/** Column 3: constant t_bone_h01_lod2.mod on all 20 rows (study extracted/Titan, 3148 B, exact case). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	FString ModName;

	/** Source column 5 (block 1, slot 1): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value1 = 0;

	/** Source column 6 (block 1, slot 2): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value2 = 0;

	/** Source column 7 (block 1, slot 3): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value3 = 0;

	/** Source column 8 (block 1, slot 4): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value4 = 0;

	/** Source column 9 (block 1, slot 5): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value5 = 0;

	/** Source column 10 (block 1, slot 6): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value6 = 0;

	/** Source column 11 (block 1, slot 7): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value7 = 0;

	/** Source column 12 (block 1, slot 8): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value8 = 0;

	/** Source column 13 (block 1, slot 9): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value9 = 0;

	/** Source column 14 (block 1, slot 10): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value10 = 0;

	/** Source column 15 (block 1, slot 11): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value11 = 0;

	/** Source column 16 (block 1, slot 12): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value12 = 0;

	/** Source column 17 (block 1, slot 13): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value13 = 0;

	/** Source column 18 (block 1, slot 14): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value14 = 0;

	/** Source column 19 (block 1, slot 15): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value15 = 0;

	/** Source column 20 (block 1, slot 16): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value16 = 0;

	/** Source column 21 (block 1, slot 17): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value17 = 0;

	/** Source column 22 (block 1, slot 18): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value18 = 0;

	/** Source column 23 (block 1, slot 19): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value19 = 0;

	/** Source column 24 (block 1, slot 20): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value20 = 0;

	/** Source column 25 (block 1, slot 21): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value21 = 0;

	/** Source column 26 (block 1, slot 22): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value22 = 0;

	/** Source column 27 (block 1, slot 23): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value23 = 0;

	/** Source column 28 (block 1, slot 24): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value24 = 0;

	/** Source column 29 (block 1, slot 25): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value25 = 0;

	/** Source column 30 (block 1, slot 26): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value26 = 0;

	/** Source column 31 (block 1, slot 27): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value27 = 0;

	/** Source column 32 (block 1, slot 28): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value28 = 0;

	/** Source column 33 (block 1, slot 29): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value29 = 0;

	/** Source column 34 (block 1, slot 30): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value30 = 0;

	/** Source column 36 (block 2, slot 1): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value31 = 0;

	/** Source column 37 (block 2, slot 2): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value32 = 0;

	/** Source column 38 (block 2, slot 3): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value33 = 0;

	/** Source column 39 (block 2, slot 4): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value34 = 0;

	/** Source column 40 (block 2, slot 5): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value35 = 0;

	/** Source column 41 (block 2, slot 6): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value36 = 0;

	/** Source column 42 (block 2, slot 7): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value37 = 0;

	/** Source column 43 (block 2, slot 8): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value38 = 0;

	/** Source column 44 (block 2, slot 9): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value39 = 0;

	/** Source column 45 (block 2, slot 10): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value40 = 0;

	/** Source column 46 (block 2, slot 11): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value41 = 0;

	/** Source column 47 (block 2, slot 12): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value42 = 0;

	/** Source column 48 (block 2, slot 13): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value43 = 0;

	/** Source column 49 (block 2, slot 14): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value44 = 0;

	/** Source column 50 (block 2, slot 15): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value45 = 0;

	/** Source column 51 (block 2, slot 16): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value46 = 0;

	/** Source column 52 (block 2, slot 17): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value47 = 0;

	/** Source column 53 (block 2, slot 18): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value48 = 0;

	/** Source column 54 (block 2, slot 19): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value49 = 0;

	/** Source column 55 (block 2, slot 20): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value50 = 0;

	/** Source column 56 (block 2, slot 21): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value51 = 0;

	/** Source column 57 (block 2, slot 22): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value52 = 0;

	/** Source column 58 (block 2, slot 23): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value53 = 0;

	/** Source column 59 (block 2, slot 24): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value54 = 0;

	/** Source column 60 (block 2, slot 25): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value55 = 0;

	/** Source column 61 (block 2, slot 26): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value56 = 0;

	/** Source column 62 (block 2, slot 27): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value57 = 0;

	/** Source column 63 (block 2, slot 28): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value58 = 0;

	/** Source column 64 (block 2, slot 29): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value59 = 0;

	/** Source column 65 (block 2, slot 30): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value60 = 0;

	/** Source column 67 (block 3, slot 1): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value61 = 0;

	/** Source column 68 (block 3, slot 2): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value62 = 0;

	/** Source column 69 (block 3, slot 3): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value63 = 0;

	/** Source column 70 (block 3, slot 4): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value64 = 0;

	/** Source column 71 (block 3, slot 5): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value65 = 0;

	/** Source column 72 (block 3, slot 6): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value66 = 0;

	/** Source column 73 (block 3, slot 7): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value67 = 0;

	/** Source column 74 (block 3, slot 8): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value68 = 0;

	/** Source column 75 (block 3, slot 9): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value69 = 0;

	/** Source column 76 (block 3, slot 10): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value70 = 0;

	/** Source column 77 (block 3, slot 11): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value71 = 0;

	/** Source column 78 (block 3, slot 12): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value72 = 0;

	/** Source column 79 (block 3, slot 13): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value73 = 0;

	/** Source column 80 (block 3, slot 14): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value74 = 0;

	/** Source column 81 (block 3, slot 15): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value75 = 0;

	/** Source column 82 (block 3, slot 16): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value76 = 0;

	/** Source column 83 (block 3, slot 17): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value77 = 0;

	/** Source column 84 (block 3, slot 18): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value78 = 0;

	/** Source column 85 (block 3, slot 19): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value79 = 0;

	/** Source column 86 (block 3, slot 20): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value80 = 0;

	/** Source column 87 (block 3, slot 21): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value81 = 0;

	/** Source column 88 (block 3, slot 22): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value82 = 0;

	/** Source column 89 (block 3, slot 23): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value83 = 0;

	/** Source column 90 (block 3, slot 24): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value84 = 0;

	/** Source column 91 (block 3, slot 25): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value85 = 0;

	/** Source column 92 (block 3, slot 26): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value86 = 0;

	/** Source column 93 (block 3, slot 27): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value87 = 0;

	/** Source column 94 (block 3, slot 28): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value88 = 0;

	/** Source column 95 (block 3, slot 29): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value89 = 0;

	/** Source column 96 (block 3, slot 30): literal integer, max 3420000; semantics NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TitanList")
	int32 Value90 = 0;
};

