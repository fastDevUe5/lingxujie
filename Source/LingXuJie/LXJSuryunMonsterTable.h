// Rows of the authoritative SuryunMonster table (LXJ-634).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_SuryunMonster, imported from Assets/Data/SuryunMonster.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/SuryunMonster.bin lines (CMHFile version base 20040308, simple decode, 4235 B -> 4221 B,
// strict UTF-8): 100 lines x 16 tab-separated canonical decimal integers, CRLF x 99 with no
// trailing newline and no header. Column 0 is EntryId 1..100 (also the decimal row name);
// columns 1..15 are 5 slots of (MonsterId, AuxA, AuxB). Every SlotNMonsterId value (500/500)
// hits a Monster.csv MonsterId; AuxA/AuxB meaning and any consumer are NOT interpreted and no
// prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSuryunMonsterTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSuryunMonsterRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Column 0 (also the decimal row name): 1..100 consecutive ascending. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 EntryId = 0;

	/** Slot 1 MonsterId (column 1): integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot1MonsterId = 0;

	/** Slot 1 AuxA (column 2): literal integer; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot1AuxA = 0;

	/** Slot 1 AuxB (column 3): literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot1AuxB = 0;

	/** Slot 2 MonsterId (column 4): integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot2MonsterId = 0;

	/** Slot 2 AuxA (column 5): literal integer; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot2AuxA = 0;

	/** Slot 2 AuxB (column 6): literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot2AuxB = 0;

	/** Slot 3 MonsterId (column 7): integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot3MonsterId = 0;

	/** Slot 3 AuxA (column 8): literal integer; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot3AuxA = 0;

	/** Slot 3 AuxB (column 9): literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot3AuxB = 0;

	/** Slot 4 MonsterId (column 10): integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot4MonsterId = 0;

	/** Slot 4 AuxA (column 11): literal integer; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot4AuxA = 0;

	/** Slot 4 AuxB (column 12): literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot4AuxB = 0;

	/** Slot 5 MonsterId (column 13): integer hitting a Monster.csv MonsterId; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot5MonsterId = 0;

	/** Slot 5 AuxA (column 14): literal integer; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot5AuxA = 0;

	/** Slot 5 AuxB (column 15): literal integer; observed values {0, 31, 101}; meaning NOT interpreted. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "SuryunMonster")
	int32 Slot5AuxB = 0;
};
