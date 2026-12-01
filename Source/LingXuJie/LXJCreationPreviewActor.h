// Native preview actor for the creation screen.
//
// Why a class and not a map actor: the editor-side SingleNode animation is NOT serialized into the .umap
// (measured 2026-12-01: a saved level comes back with a mesh and no clip, and PIE renders the bind pose).
// Setting the clip at runtime from Python or from the GameMode did not take effect either. A mesh and clip
// configured in the CONSTRUCTOR live on the class default object, so every spawn - and every map save -
// carries them, and no runtime call is needed.
//
// It derives from ASkeletalMeshActor on purpose: ALXJCharMakeGameMode already finds its preview actor by
// iterating ASkeletalMeshActor and checking the CreationPreview tag, so no lookup code changes.

#pragma once

#include "CoreMinimal.h"
#include "Animation/SkeletalMeshActor.h"
#include "LXJCreationPreviewActor.generated.h"

UCLASS()
class LINGXUJIE_API ALXJCreationPreviewActor : public ASkeletalMeshActor
{
	GENERATED_BODY()

public:
	ALXJCreationPreviewActor();

	/** Followers are separate meshes that borrow this actor's pose (hair, face). */
	UPROPERTY(EditAnywhere, Category = "Creation")
	TArray<FString> FollowerMeshPaths;

	virtual void OnConstruction(const FTransform& Transform) override;

private:
	UPROPERTY()
	TArray<TObjectPtr<USkeletalMeshComponent>> FollowerComponents;
};
