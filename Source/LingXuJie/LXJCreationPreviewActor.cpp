// See the header for why the mesh and clip are configured here rather than at runtime.

#include "LXJCreationPreviewActor.h"

#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	const TCHAR* kReplicaMesh =
		TEXT("/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/"
		     "SK_Character_Replica112.SK_Character_Replica112");
	const TCHAR* kReplicaClip =
		TEXT("/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/"
		     "SK_Character_Replica112_Anim.SK_Character_Replica112_Anim");
}

ALXJCreationPreviewActor::ALXJCreationPreviewActor()
{
	if (USkeletalMeshComponent* Body = GetSkeletalMeshComponent())
	{
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);

		static ConstructorHelpers::FObjectFinder<USkeletalMesh> MeshAsset(kReplicaMesh);
		if (MeshAsset.Succeeded())
		{
			Body->SetSkeletalMeshAsset(MeshAsset.Object);
		}

		static ConstructorHelpers::FObjectFinder<UAnimSequence> ClipAsset(kReplicaClip);
		if (ClipAsset.Succeeded())
		{
			Body->SetAnimation(ClipAsset.Object);
			Body->Play(true);
		}
	}
}

void ALXJCreationPreviewActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);

	// Anyone who changes FollowerMeshPaths (a map edit, the builder, the GameMode) gets the followers
	// rebuilt. They borrow the body's pose, so a hair or face mesh only needs to share the skeleton.
	USkeletalMeshComponent* Body = GetSkeletalMeshComponent();
	if (!Body)
	{
		return;
	}
	for (USkeletalMeshComponent* Existing : FollowerComponents)
	{
		if (Existing)
		{
			Existing->DestroyComponent();
		}
	}
	FollowerComponents.Reset();

	for (const FString& Path : FollowerMeshPaths)
	{
		USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *Path);
		if (!Mesh)
		{
			UE_LOG(LogTemp, Warning, TEXT("[LingXuJie] PREVIEW: follower mesh missing (%s)"), *Path);
			continue;
		}
		USkeletalMeshComponent* Follower = NewObject<USkeletalMeshComponent>(this);
		// AddInstanceComponent is what puts it in the actor's OwnedComponents so it is visible as a component
		// and serialized with the actor; RegisterComponent alone leaves it orphaned (measured 2026-12-01).
		AddInstanceComponent(Follower);
		Follower->SetupAttachment(Body);
		Follower->RegisterComponent();
		Follower->SetSkeletalMeshAsset(Mesh);
		Follower->SetLeaderPoseComponent(Body);
		Follower->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		FollowerComponents.Add(Follower);
	}
}
