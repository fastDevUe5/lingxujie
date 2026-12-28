// Rows of the authoritative tower of honor info table (LXJ-642).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows
// live in /Game/Data/DT_TowerOfHonorInfo, imported from Assets/Data/TowerOfHonorInfo.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h). The values are the 120 directive rows
// of the fixed CN2025 client's Resource/TowerOfHonorInfo.bin (CMHFile version base 20230131,
// aes-256-ecb-zero-key, 13614 B -> 13592 B, strict CP949): 135 CRLF lines with no trailing
// newline, 8 plain '//' header comments and 7 blank lines that are NOT emitted. The 8
// directives are FLOOR_MAX (1), PLAYER_MAX_PER_FLOOR (1), TIMES (1), START_TIME (6), GROUP
// (3), REVIVAL_POINT (8), RESULT_REWARD (50) and RANKING_REWARD (50); each data line has 42
// tab tokens, stored here as 82 integer columns plus Section. The row name is the directive
// name for single-row sections (FLOOR_MAX, PLAYER_MAX_PER_FLOOR, TIMES) and SECTION + '_' +
// 1-based source row index otherwise. Columns the source leaves without a value store the
// sentinel -1. The meaning of the columns and any consumer are NOT proven and no prototype
// behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJTowerOfHonorInfoTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJTowerOfHonorInfoRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Source directive name: one of the 8 section names. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	FString Section;

	/** Literal integer column FloorMax (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 FloorMax = 0;

	/** Literal integer column PlayerMaxPerFloor (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 PlayerMaxPerFloor = 0;

	/** Literal integer column PrepMinutes (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 PrepMinutes = 0;

	/** Literal integer column BattleMinutes (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 BattleMinutes = 0;

	/** Literal integer column ResultMinutes (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 ResultMinutes = 0;

	/** Literal integer column EarlyEndMinutes (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 EarlyEndMinutes = 0;

	/** Literal integer column StartDay (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 StartDay = 0;

	/** Literal integer column StartHour (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 StartHour = 0;

	/** Literal integer column StartMinute (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 StartMinute = 0;

	/** Literal integer column GroupNo (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 GroupNo = 0;

	/** Literal integer column MapNo (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 MapNo = 0;

	/** Literal integer column EntryMapMoveNo (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 EntryMapMoveNo = 0;

	/** Literal integer column Floor1 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor1 = 0;

	/** Literal integer column Floor2 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor2 = 0;

	/** Literal integer column Floor3 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor3 = 0;

	/** Literal integer column Floor4 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor4 = 0;

	/** Literal integer column Floor5 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor5 = 0;

	/** Literal integer column Floor6 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor6 = 0;

	/** Literal integer column Floor7 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor7 = 0;

	/** Literal integer column Floor8 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor8 = 0;

	/** Literal integer column Floor9 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor9 = 0;

	/** Literal integer column Floor10 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor10 = 0;

	/** Literal integer column Floor11 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor11 = 0;

	/** Literal integer column Floor12 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor12 = 0;

	/** Literal integer column Floor13 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor13 = 0;

	/** Literal integer column Floor14 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor14 = 0;

	/** Literal integer column Floor15 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor15 = 0;

	/** Literal integer column Floor16 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor16 = 0;

	/** Literal integer column Floor17 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor17 = 0;

	/** Literal integer column Floor18 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor18 = 0;

	/** Literal integer column Floor19 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor19 = 0;

	/** Literal integer column Floor20 (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor20 = 0;

	/** Literal integer column RevivalX (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 RevivalX = 0;

	/** Literal integer column RevivalZ (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 RevivalZ = 0;

	/** Literal integer column Floor (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Floor = 0;

	/** Literal integer column KeyRewardItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 KeyRewardItemId = 0;

	/** Literal integer column KeyRewardItemCount (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 KeyRewardItemCount = 0;

	/** Literal integer column KillRewardItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 KillRewardItemId = 0;

	/** Literal integer column KillRewardItemCount (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 KillRewardItemCount = 0;

	/** Literal integer column JoinRewardItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 JoinRewardItemId = 0;

	/** Literal integer column JoinRewardItemCount (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 JoinRewardItemCount = 0;

	/** Literal integer column Rank1ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank1ItemId = 0;

	/** Literal integer column Rank1Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank1Count = 0;

	/** Literal integer column Rank2ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank2ItemId = 0;

	/** Literal integer column Rank2Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank2Count = 0;

	/** Literal integer column Rank3ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank3ItemId = 0;

	/** Literal integer column Rank3Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank3Count = 0;

	/** Literal integer column Rank4ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank4ItemId = 0;

	/** Literal integer column Rank4Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank4Count = 0;

	/** Literal integer column Rank5ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank5ItemId = 0;

	/** Literal integer column Rank5Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank5Count = 0;

	/** Literal integer column Rank6ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank6ItemId = 0;

	/** Literal integer column Rank6Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank6Count = 0;

	/** Literal integer column Rank7ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank7ItemId = 0;

	/** Literal integer column Rank7Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank7Count = 0;

	/** Literal integer column Rank8ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank8ItemId = 0;

	/** Literal integer column Rank8Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank8Count = 0;

	/** Literal integer column Rank9ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank9ItemId = 0;

	/** Literal integer column Rank9Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank9Count = 0;

	/** Literal integer column Rank10ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank10ItemId = 0;

	/** Literal integer column Rank10Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank10Count = 0;

	/** Literal integer column Rank11ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank11ItemId = 0;

	/** Literal integer column Rank11Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank11Count = 0;

	/** Literal integer column Rank12ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank12ItemId = 0;

	/** Literal integer column Rank12Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank12Count = 0;

	/** Literal integer column Rank13ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank13ItemId = 0;

	/** Literal integer column Rank13Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank13Count = 0;

	/** Literal integer column Rank14ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank14ItemId = 0;

	/** Literal integer column Rank14Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank14Count = 0;

	/** Literal integer column Rank15ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank15ItemId = 0;

	/** Literal integer column Rank15Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank15Count = 0;

	/** Literal integer column Rank16ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank16ItemId = 0;

	/** Literal integer column Rank16Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank16Count = 0;

	/** Literal integer column Rank17ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank17ItemId = 0;

	/** Literal integer column Rank17Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank17Count = 0;

	/** Literal integer column Rank18ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank18ItemId = 0;

	/** Literal integer column Rank18Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank18Count = 0;

	/** Literal integer column Rank19ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank19ItemId = 0;

	/** Literal integer column Rank19Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank19Count = 0;

	/** Literal integer column Rank20ItemId (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank20ItemId = 0;

	/** Literal integer column Rank20Count (meaning NOT interpreted). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "TowerOfHonorInfo")
	int32 Rank20Count = 0;
};
