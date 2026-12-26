// Rows of the fixed SoundList / BEFF sound-event DataTables (LXJ-563).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Replica/AudioEvent/DT_SoundList and /Game/Replica/AudioEvent/DT_SoundEvents, imported from
// Assets/Audio/SoundList.csv and Assets/Audio/SoundEvents.csv by Tools/build_audio_event_tables.py
// through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed client's raw
// columns; the column names come from the auxiliary engine source and are not claimed to be
// runtime rules. Nothing here plays a sound.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJSoundTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJSoundListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** SoundList SNDIDX (0..1674; the row name is its decimal string). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 SndIdx = 0;

	/** The SoundList `file` column as stored by the fixed client. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	FString File;

	/** Raw SoundList columns; their names come from the auxiliary engine source, not a client label. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 Loop = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 Streaming = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 MinDistance = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 MaxDistance = 0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 Volume = 0;

	/** resolved_path / resolved_basename / missing / null_placeholder (research ledger). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	FString Resolution;

	/** Research ledger `resolved_identity` (loose:Sound/...), empty when unresolved. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	FString SourceIdentity;

	/** Object path of the imported USoundWave, empty when there is no imported asset. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	FString AssetPath;

	/** asset 488 / source_excluded 2 / missing_source 267 / null_placeholder 918. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	FString AssetState;
};

USTRUCT(BlueprintType)
struct FLXJSoundEventRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Ledger order 0..5762 (row name EV0000..EV5762). Duplicate references are separate rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 Seq = 0;

	/** BEFF logical path, e.g. Resource/EffectScript/Boss001_Cry.beff. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	FString Beff;

	/** SoundList SNDIDX named by the #SOUNDNUM occurrence. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Audio")
	int32 SndIdx = 0;
};
