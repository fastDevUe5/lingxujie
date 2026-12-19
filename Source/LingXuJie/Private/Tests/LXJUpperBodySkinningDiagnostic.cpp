// Upper-body skinning diagnostic for UPPER-BODY-SKINNING-001.
//
// Read-only data acquisition: loads the replica skeletal mesh + AnimSequence into a
// transient world, pins single-node animation at t=0 (loop off, play rate 0), evaluates
// through the engine's official CPU skinning path (USkinnedMeshComponent::
// GetCurrentRefToLocalMatrices + ComputeSkinnedPositions, see SkinnedMeshComponent.h
// :1477-1503 and PhysAnim.cpp:753-761 for the reference call), and dumps everything the
// offline comparator needs to Saved/UpperBodySkinning/ue_lod0_t0.json.
//
// The test only proves "the data was acquired correctly". It never fails on skinning
// differences; Tools/compare_upper_body_skinning.py owns the comparison.
//
// No UCLASS/UPROPERTY/UFUNCTION here on purpose (task card forbids class-layout changes;
// this file must stay Live-Coding friendly and adds no module dependencies, so JSON is
// emitted by hand — all strings written are ASCII by construction).

#include "Misc/AutomationTest.h"
#include "HAL/ConsoleManager.h"

// The diagnostic reads USkeletalMesh::GetImportedModel / FSkeletalMeshModel / FSkeletalMeshLODModel,
// which only exist with WITH_EDITORONLY_DATA. A Development *game* build (no editor data) cannot
// compile them; the 2026-12-12 package run failed there (C2039 GetImportedModel, C2027 undefined
// FSkeletalMeshModel, then cascading Printf C7595). Guarding the whole file with WITH_EDITOR keeps the
// test available where it is usable and out of targets where its data does not exist.
#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR

#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/FileManager.h"
#include "Math/UnrealMathUtility.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ReferenceSkeleton.h"
#include "Rendering/SkeletalMeshLODModel.h"
#include "Rendering/SkeletalMeshModel.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Rendering/SkinWeightVertexBuffer.h"

namespace LXJUpperBodySkinningJson
{
	// Same constant as UE::AnimationCore::InvMaxRawBoneWeightFloat (BoneWeights.h:41);
	// spelled out to avoid adding an AnimationCore include dependency for one constexpr.
	static constexpr float InvMaxRawBoneWeight = 1.0f / 65535.0f;

	static FString FNum(double V)
	{
		if (FMath::IsNaN(V) || !FMath::IsFinite(V))
		{
			return TEXT("null");
		}
		return FString::Printf(TEXT("%.9g"), V);
	}

	static FString FVec(const FVector3f& V)
	{
		return FString::Printf(TEXT("[%.9g,%.9g,%.9g]"), (double)V.X, (double)V.Y, (double)V.Z);
	}

	static FString FVec(const FVector& V)
	{
		return FString::Printf(TEXT("[%.9g,%.9g,%.9g]"), V.X, V.Y, V.Z);
	}

	static FString FVec2(const FVector2f& V)
	{
		return FString::Printf(TEXT("[%.9g,%.9g]"), (double)V.X, (double)V.Y);
	}

	static FString FQuatStr(const UE::Math::TQuat<double>& Q)
	{
		return FString::Printf(TEXT("[%.9g,%.9g,%.9g,%.9g]"), Q.X, Q.Y, Q.Z, Q.W);
	}

	// Row-major, UE convention (rows of the FMatrix).
	static FString FMat(const FMatrix44f& M)
	{
		FString S = TEXT("[");
		for (int32 R = 0; R < 4; ++R)
		{
			if (R > 0) { S += TEXT(","); }
			S += FString::Printf(TEXT("[%.9g,%.9g,%.9g,%.9g]"),
				(double)M.M[R][0], (double)M.M[R][1], (double)M.M[R][2], (double)M.M[R][3]);
		}
		S += TEXT("]");
		return S;
	}

	static FString FStr(const FString& S)
	{
		// All strings we emit (object paths, bone names) are ASCII; still escape the
		// JSON special characters so the writer stays correct if that ever changes.
		FString Out = TEXT("\"");
		for (TCHAR C : S)
		{
			switch (C)
			{
			case TEXT('"'): Out += TEXT("\\\""); break;
			case TEXT('\\'): Out += TEXT("\\\\"); break;
			case TEXT('\b'): Out += TEXT("\\b"); break;
			case TEXT('\f'): Out += TEXT("\\f"); break;
			case TEXT('\n'): Out += TEXT("\\n"); break;
			case TEXT('\r'): Out += TEXT("\\r"); break;
			case TEXT('\t'): Out += TEXT("\\t"); break;
			default:
				if (C < 32) { Out += FString::Printf(TEXT("\\u%04x"), C); }
				else { Out += C; }
			}
		}
		Out += TEXT("\"");
		return Out;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLXJUpperBodySkinningTest, "LingXuJie.Diagnostics.UpperBodySkinning",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FLXJUpperBodySkinningTest::RunTest(const FString& Parameters)
{
	using namespace LXJUpperBodySkinningJson;

	const FString MeshPath = TEXT("/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/SK_Character_Replica112.SK_Character_Replica112");
	const FString AnimPath = TEXT("/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/SK_Character_Replica112_Anim.SK_Character_Replica112_Anim");

	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *MeshPath);
	if (!TestNotNull(TEXT("skeletal mesh asset loads"), Mesh)) { return false; }
	UAnimSequence* Anim = LoadObject<UAnimSequence>(nullptr, *AnimPath);
	if (!TestNotNull(TEXT("anim sequence asset loads"), Anim)) { return false; }

	const float ClipDuration = Anim->GetPlayLength();

	// --- transient, self-contained world; nothing is saved -------------------
	// UWorld::Tick requires a real FWorldContext (LevelTick asks the engine for it),
	// and UWorld::CreateWorld/WorldAdded do not create one, so make it explicitly
	// (the same pairing PIE uses) and destroy it in teardown.
	UWorld* World = UWorld::CreateWorld(EWorldType::Editor, /*bInformEngineOfWorld*/ false);
	if (!TestNotNull(TEXT("transient world created"), World)) { return false; }
	FWorldContext* NewContext = &GEngine->CreateNewWorldContext(EWorldType::Editor);
	NewContext->SetCurrentWorld(World);

	bool bEvaluated = false;
	FString FailReason;
	FString Json;
	FString RefJson;
	auto Fail = [&](const FString& Why) {
		FailReason = Why;
		return false;
	};

	do
	{
		AActor* Actor = World->SpawnActor<AActor>(FVector::ZeroVector, FRotator::ZeroRotator);
		if (!Actor) { Fail(TEXT("spawn actor in transient world")); break; }

		USkeletalMeshComponent* Comp = NewObject<USkeletalMeshComponent>(Actor);
		Actor->SetRootComponent(Comp);
		Comp->SetSkeletalMeshAsset(Mesh);
		Comp->SetRelativeLocation_Direct(FVector::ZeroVector);
		Comp->SetRelativeRotation_Direct(FRotator::ZeroRotator);
		Comp->SetRelativeScale3D_Direct(FVector::OneVector);
		Comp->RegisterComponent();
		if (!TestTrue(TEXT("component registered"), Comp->IsRegistered())) { Fail(TEXT("register component")); break; }

		// Single-node mode, pinned at t=0: no loop, no auto-advance.
		Comp->SetAnimationMode(EAnimationMode::AnimationSingleNode, /*bForceInitAnimScriptInstance*/ true);
		Comp->PlayAnimation(Anim, /*bLooping*/ false);
		Comp->SetPlayRate(0.0f);
		Comp->SetPosition(0.0f, /*bFireNotifies*/ false);
		if (!TestFalse(TEXT("no leader pose"), Comp->LeaderPoseComponent.IsValid())) { Fail(TEXT("leader pose unexpectedly set")); break; }

		// One official world tick (dt=0: nothing can advance), then the official
		// forced refresh so the pose is fully evaluated even if tick skipped us.
		World->Tick(LEVELTICK_All, 0.0f);
		Comp->RefreshBoneTransforms();

		const float PosAfter = Comp->GetPosition();
		if (!TestEqual(TEXT("animation time stays 0 after tick+refresh"), PosAfter, 0.0f, 1.e-4f))
		{
			Fail(FString::Printf(TEXT("position after eval = %.6f (expected 0)"), PosAfter));
			break;
		}
		if (!TestTrue(TEXT("single-node anim instance"), Comp->GetAnimInstance() != nullptr)) { Fail(TEXT("no anim instance")); break; }

		FSkeletalMeshRenderData* RenderData = Mesh->GetResourceForRendering();
		if (!TestNotNull(TEXT("render data exists"), RenderData)) { Fail(TEXT("no render data")); break; }
		if (!TestTrue(TEXT("at least one LOD"), RenderData->LODRenderData.Num() >= 1)) { Fail(TEXT("no LODs")); break; }

		const FSkeletalMeshLODRenderData& LODData = RenderData->LODRenderData[0];
		const int32 NumRenderVerts = (int32)LODData.GetNumVertices();
		if (!TestTrue(TEXT("render vertex count > 0"), NumRenderVerts > 0)) { Fail(TEXT("empty LOD0")); break; }

		FSkinWeightVertexBuffer* SWB = Comp->GetSkinWeightBuffer(0);
		if (!TestNotNull(TEXT("skin weight buffer LOD0"), SWB)) { Fail(TEXT("no skin weight buffer")); break; }
		if (!TestEqual(TEXT("skin weight buffer vertex count"), (int32)SWB->GetNumVertices(), NumRenderVerts)) { Fail(TEXT("weight buffer size mismatch")); break; }

		TArray<FMatrix44f> RefToLocals;
		Comp->GetCurrentRefToLocalMatrices(RefToLocals, 0);
		const FReferenceSkeleton& RefSkeleton = Mesh->GetRefSkeleton();
		const int32 NumBones = RefSkeleton.GetNum();
		if (!TestEqual(TEXT("RefToLocal count == bone count"), RefToLocals.Num(), NumBones)) { Fail(TEXT("RefToLocal size mismatch")); break; }

		TArray<FVector3f> Skinned;
		USkinnedMeshComponent::ComputeSkinnedPositions(Comp, Skinned, RefToLocals, LODData, *SWB);
		if (!TestEqual(TEXT("skinned output count"), Skinned.Num(), NumRenderVerts)) { Fail(TEXT("skinned output size mismatch")); break; }

		int32 NaNCount = 0;
		for (const FVector3f& P : Skinned)
		{
			if (!FMath::IsFinite(P.X) || !FMath::IsFinite(P.Y) || !FMath::IsFinite(P.Z))
			{
				++NaNCount;
			}
		}
		if (!TestEqual(TEXT("no NaN/Inf in skinned positions"), NaNCount, 0)) { Fail(TEXT("NaN/Inf in skinned positions")); break; }

		const TArray<FTransform>& CompSpace = Comp->GetComponentSpaceTransforms();

		// Imported (source) model for mapping investigation.
		FSkeletalMeshModel* ImportedModel = Mesh->GetImportedModel();
		if (!TestNotNull(TEXT("imported model exists"), ImportedModel)) { Fail(TEXT("no imported model")); break; }
		if (!TestTrue(TEXT("imported LOD0 exists"), ImportedModel->LODModels.Num() >= 1)) { Fail(TEXT("no imported LODs")); break; }
		const FSkeletalMeshLODModel& LODModel = ImportedModel->LODModels[0];

		// --- bones ------------------------------------------------------------
		const TArray<FMeshBoneInfo>& BoneInfos = RefSkeleton.GetRawRefBoneInfo();
		const TArray<FTransform>& RefBonePose = RefSkeleton.GetRawRefBonePose();
		const TArray<FMatrix44f>& RefBasesInv = Mesh->GetRefBasesInvMatrix();

		FString BonesJson;
		for (int32 B = 0; B < NumBones; ++B)
		{
			if (B > 0) { BonesJson += TEXT(","); }
			const FTransform& Local = RefBonePose.IsValidIndex(B) ? RefBonePose[B] : FTransform::Identity;
			FMatrix44f RefGlobal = FMatrix44f::Identity;
			if (RefBasesInv.IsValidIndex(B)) { RefGlobal = RefBasesInv[B].Inverse(); }
			FString CompMat = TEXT("null");
			if (CompSpace.IsValidIndex(B))
			{
				CompMat = FMat(FMatrix44f(CompSpace[B].ToMatrixWithScale()));
			}
			BonesJson += FString::Printf(
				TEXT("{\"index\":%d,\"name\":%s,\"parent\":%d,\"ref_local_translation\":%s,\"ref_local_rotation\":%s,\"ref_local_scale\":%s,\"ref_global\":%s,\"t0_component_space\":%s,\"t0_reftolocal\":%s}"),
				B, *FStr(BoneInfos.IsValidIndex(B) ? BoneInfos[B].Name.ToString() : TEXT("?")),
				BoneInfos.IsValidIndex(B) ? (int32)BoneInfos[B].ParentIndex : -1,
				*FVec(Local.GetTranslation()), *FQuatStr(Local.GetRotation()), *FVec(Local.GetScale3D()),
				*FMat(RefGlobal), *CompMat,
				RefToLocals.IsValidIndex(B) ? *FMat(RefToLocals[B]) : TEXT("null"));
		}

		// --- render sections ---------------------------------------------------
		FString SectionsJson;
		for (int32 S = 0; S < LODData.RenderSections.Num(); ++S)
		{
			if (S > 0) { SectionsJson += TEXT(","); }
			const FSkelMeshRenderSection& Sec = LODData.RenderSections[S];
			FString BoneMapJson;
			for (int32 M = 0; M < Sec.BoneMap.Num(); ++M)
			{
				if (M > 0) { BoneMapJson += TEXT(","); }
				BoneMapJson += FString::Printf(TEXT("%d"), (int32)Sec.BoneMap[M]);
			}
			SectionsJson += FString::Printf(
				TEXT("{\"section_index\":%d,\"material_index\":%d,\"base_vertex_index\":%d,\"num_vertices\":%d,\"num_triangles\":%d,\"base_index\":%d,\"max_bone_influences\":%d,\"bone_map\":[%s],\"b_disabled\":%s}"),
				S, (int32)Sec.MaterialIndex, (int32)Sec.BaseVertexIndex, (int32)Sec.NumVertices, (int32)Sec.NumTriangles, (int32)Sec.BaseIndex,
				Sec.MaxBoneInfluences, *BoneMapJson, Sec.bDisabled ? TEXT("true") : TEXT("false"));
		}

		// --- index buffer (triangle association evidence) -----------------------
		FString IndexJson;
		{
			TArray<uint32> Indices;
			LODData.MultiSizeIndexContainer.GetIndexBuffer(Indices);
			for (int32 I = 0; I < Indices.Num(); ++I)
			{
				if (I > 0) { IndexJson += TEXT(","); }
				IndexJson += FString::Printf(TEXT("%u"), Indices[I]);
			}
		}

		// --- per-render-vertex data ----------------------------------------------
		const int32 MaxInfluences = SWB->GetMaxBoneInfluences();
		FString VerticesJson;
		VerticesJson.Reserve(NumRenderVerts * 160);
		for (int32 V = 0; V < NumRenderVerts; ++V)
		{
			int32 SecIdx = -1;
			int32 SecVert = -1;
			LODData.GetSectionFromVertexIndex(V, SecIdx, SecVert);

			FString InfJson;
			for (int32 K = 0; K < MaxInfluences; ++K)
			{
				const uint16 RawW = SWB->GetBoneWeight((uint32)V, (uint32)K);
				if (RawW == 0) { continue; }
				if (InfJson.Len() > 0) { InfJson += TEXT(","); }
				InfJson += FString::Printf(TEXT("{\"bone\":%d,\"raw_weight\":%d,\"weight\":%.9g}"),
					(int32)SWB->GetBoneIndex((uint32)V, (uint32)K), (int32)RawW, (double)RawW * InvMaxRawBoneWeight);
			}

			const FVector2f UV = LODData.StaticVertexBuffers.StaticMeshVertexBuffer.GetVertexUV((uint32)V, 0);
			// Official CPU tangent path: SkinnedMeshComponent.cpp GetTypedSkinnedTangentBasis
			// (:6180-6220) transforms the imported tangent by each RefToLocal and weights it.
			// Dump both ends so the offline comparator can audit hair normals independently of positions.
			const FVector3f BindNormal = LODData.StaticVertexBuffers.StaticMeshVertexBuffer.VertexTangentZ((uint32)V);
			FVector3f SkinnedNormal = FVector3f::ZeroVector;
			if (LODData.RenderSections.IsValidIndex(SecIdx))
			{
				const FSkelMeshRenderSection& Sec = LODData.RenderSections[SecIdx];
				for (int32 K = 0; K < MaxInfluences; ++K)
				{
					const uint16 RawW = SWB->GetBoneWeight((uint32)V, (uint32)K);
					if (RawW == 0) { continue; }
					const int32 BoneMapIndex = SWB->GetBoneIndex((uint32)V, (uint32)K);
					if (!Sec.BoneMap.IsValidIndex(BoneMapIndex)) { continue; }
					const int32 MeshBoneIndex = Sec.BoneMap[BoneMapIndex];
					if (!RefToLocals.IsValidIndex(MeshBoneIndex)) { continue; }
					SkinnedNormal += RefToLocals[MeshBoneIndex].TransformVector(BindNormal) *
						((float)RawW * InvMaxRawBoneWeight);
				}
			}
			SkinnedNormal.Normalize();
			VerticesJson += FString::Printf(
				TEXT("{\"render_vertex_index\":%d,\"section_index\":%d,\"section_vertex_index\":%d,\"bind_position\":%s,\"skinned_t0\":%s,\"bind_normal\":%s,\"skinned_normal_t0\":%s,\"uv\":%s,\"influences\":[%s]}%s"),
				V, SecIdx, SecVert,
				*FVec(LODData.StaticVertexBuffers.PositionVertexBuffer.VertexPosition((uint32)V)),
				*FVec(Skinned[V]), *FVec(BindNormal), *FVec(SkinnedNormal), *FVec2(UV), *InfJson,
				V + 1 < NumRenderVerts ? TEXT(",") : TEXT(""));
		}

		// --- imported-model mapping fields ---------------------------------------
		FString ImpSectionsJson;
		for (int32 S = 0; S < LODModel.Sections.Num(); ++S)
		{
			if (S > 0) { ImpSectionsJson += TEXT(","); }
			const FSkelMeshSection& Sec = LODModel.Sections[S];
			FString SoftJson;
			for (int32 V = 0; V < Sec.SoftVertices.Num(); ++V)
			{
				if (V > 0) { SoftJson += TEXT(","); }
				const FSoftSkinVertex& SV = Sec.SoftVertices[V];
				FString InfJson;
				for (int32 K = 0; K < MAX_TOTAL_INFLUENCES; ++K)
				{
					if (SV.InfluenceWeights[K] == 0) { continue; }
					if (InfJson.Len() > 0) { InfJson += TEXT(","); }
					InfJson += FString::Printf(TEXT("{\"bone\":%d,\"raw_weight\":%d}"), (int32)SV.InfluenceBones[K], (int32)SV.InfluenceWeights[K]);
				}
				SoftJson += FString::Printf(
					TEXT("{\"position\":%s,\"uv\":%s,\"influences\":[%s]}"),
					*FVec(SV.Position), *FVec2(SV.UVs[0]), *InfJson);
			}
			ImpSectionsJson += FString::Printf(
				TEXT("{\"section_index\":%d,\"material_index\":%d,\"base_vertex_index\":%d,\"num_vertices\":%d,\"num_triangles\":%d,\"original_data_section_index\":%d,\"chunked_parent_section_index\":%d,\"soft_vertices\":[%s]}"),
				S, (int32)Sec.MaterialIndex, (int32)Sec.BaseVertexIndex, (int32)Sec.NumVertices, (int32)Sec.NumTriangles,
				Sec.OriginalDataSectionIndex, Sec.ChunkedParentSectionIndex, *SoftJson);
		}

		FString MapJson;
		for (int32 I = 0; I < LODModel.MeshToImportVertexMap.Num(); ++I)
		{
			if (I > 0) { MapJson += TEXT(","); }
			MapJson += FString::Printf(TEXT("%d"), LODModel.MeshToImportVertexMap[I]);
		}
		FString RawPointJson;
		const TArray<uint32>& RawPoints = LODModel.GetRawPointIndices();
		for (int32 I = 0; I < RawPoints.Num(); ++I)
		{
			if (I > 0) { RawPointJson += TEXT(","); }
			RawPointJson += FString::Printf(TEXT("%u"), RawPoints[I]);
		}

		// --- assembly -------------------------------------------------------------
		Json = FString::Printf(TEXT(
			"{\n"
			"\"schema_version\":1,\n"
			"\"status\":\"ok\",\n"
			"\"mesh_path\":%s,\n"
			"\"mesh_name\":%s,\n"
			"\"animation_path\":%s,\n"
			"\"animation_name\":%s,\n"
			"\"clip_duration\":%.9g,\n"
			"\"lod\":0,\n"
			"\"animation_time\":0,\n"
			"\"length_unit\":\"cm\",\n"
			"\"coordinate_space\":\"component\",\n"
			"\"component_transform\":{\"location\":[0,0,0],\"rotation_deg\":[0,0,0],\"scale\":[1,1,1]},\n"
			"\"component_world_location\":%s,\n"
			"\"render_vertex_count\":%d,\n"
			"\"imported_vertex_count\":%d,\n"
			"\"imported_max_vertex\":%d,\n"
			"\"bone_count\":%d,\n"
			"\"anim_instance\":%s,\n"
			"\"bones\":[%s],\n"
			"\"sections\":[%s],\n"
			"\"index_buffer\":[%s],\n"
			"\"vertices\":[%s],\n"
			"\"imported_sections\":[%s],\n"
			"\"mesh_to_import_vertex_map\":[%s],\n"
			"\"raw_point_indices\":[%s]\n"
			"}\n"),
			*FStr(MeshPath), *FStr(Mesh->GetName()), *FStr(AnimPath), *FStr(Anim->GetName()),
			(double)ClipDuration,
			*FVec(Actor->GetActorLocation()),
			NumRenderVerts, (int32)LODModel.NumVertices, LODModel.MaxImportVertex, NumBones,
			*FStr(Comp->GetAnimInstance() ? Comp->GetAnimInstance()->GetClass()->GetName() : TEXT("none")),
			*BonesJson, *SectionsJson, *IndexJson, *VerticesJson, *ImpSectionsJson, *MapJson, *RawPointJson);

		// --- auxiliary reference-pose file ---------------------------------------
		// Official source: the imported reference pose lives in RefBasesInvMatrix
		// (USkinnedMeshComponent.cpp GetTypedSkinnedVertexPosition composes
		// GetRefBasesInvMatrix()[Bone] * ComponentSpaceTransform), so the reference
		// globals are its inverse.
		FString RefBonesJson;
		for (int32 B = 0; B < NumBones; ++B)
		{
			if (B > 0) { RefBonesJson += TEXT(","); }
			FMatrix44f RefGlobal = FMatrix44f::Identity;
			if (RefBasesInv.IsValidIndex(B)) { RefGlobal = RefBasesInv[B].Inverse(); }
			RefBonesJson += FString::Printf(TEXT("{\"index\":%d,\"name\":%s,\"ref_global\":%s}"),
				B, *FStr(BoneInfos.IsValidIndex(B) ? BoneInfos[B].Name.ToString() : TEXT("?")), *FMat(RefGlobal));
		}
		FString RefVertsJson;
		for (int32 V = 0; V < NumRenderVerts; ++V)
		{
			if (V > 0) { RefVertsJson += TEXT(","); }
			RefVertsJson += FVec(LODData.StaticVertexBuffers.PositionVertexBuffer.VertexPosition((uint32)V));
		}
		RefJson = FString::Printf(TEXT(
			"{\n\"schema_version\":1,\n\"status\":\"ok\",\n\"pose\":\"reference\",\n\"bones\":[%s],\n\"bind_positions\":[%s]\n}\n"),
			*RefBonesJson, *RefVertsJson);

		bEvaluated = true;
	} while (false);

	// --- teardown + write ---------------------------------------------------------
	GEngine->DestroyWorldContext(World);
	World->DestroyWorld(/*bInformEngineOfWorld*/ false);

	if (!bEvaluated)
	{
		AddError(FString::Printf(TEXT("evaluation aborted: %s"), *FailReason));
		return false;
	}

	const FString OutDir = FPaths::ProjectSavedDir() / TEXT("UpperBodySkinning");
	IFileManager::Get().MakeDirectory(*OutDir, /*Tree*/ true);
	const FString MainPath = OutDir / TEXT("ue_lod0_t0.json");
	if (!TestTrue(TEXT("main json written"), FFileHelper::SaveStringToFile(Json, *MainPath)))
	{
		return false;
	}
	const FString RefPath = OutDir / TEXT("ue_lod0_ref.json");
	if (!TestTrue(TEXT("reference json written"), FFileHelper::SaveStringToFile(RefJson, *RefPath)))
	{
		return false;
	}

	UE_LOG(LogTemp, Log, TEXT("[LingXuJie] UpperBodySkinning: wrote %s"), *MainPath);
	return true;
}

// Run the same official CPU-skinning acquisition without starting the automation controller.
// The controller initializes unrelated engine tests (including MetaSound tag registration) on every
// invocation; direct execution keeps the repeatable character acceptance command's log gate useful.
// UE 5.8's generated test constructor takes one name and RunTest is protected
// (AutomationTest.h:4121-4149), so this thin derived adapter exposes only a parameterless Run().
class FLXJUpperBodySkinningDirect final : public FLXJUpperBodySkinningTest
{
public:
	FLXJUpperBodySkinningDirect()
		: FLXJUpperBodySkinningTest(TEXT("LingXuJie.Diagnostics.UpperBodySkinning.Direct")) {}
	bool Run() { return RunTest(TEXT("")); }
};

static void UpperBodyRunDumpSkinning()
{
	FLXJUpperBodySkinningDirect Diagnostic;
	if (!Diagnostic.Run())
	{
		UE_LOG(LogTemp, Error, TEXT("[LingXuJie] Direct UpperBodySkinning acquisition failed"));
	}
}

static FAutoConsoleCommand GLXJDumpUpperBodySkinning(
	TEXT("LingXuJie.DumpUpperBodySkinning"),
	TEXT("Write Replica112 LOD0 reference and frame-0 CPU skinning JSON; read-only, no assets saved."),
	FConsoleCommandDelegate::CreateStatic(&UpperBodyRunDumpSkinning));

#endif // WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
