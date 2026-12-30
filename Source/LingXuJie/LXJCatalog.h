// P3-02 offline shape-only catalog (LXJ-719). Plain C++ data/UMG builder, no reflected types.
//
// Official mechanisms used:
//  - UWidgetTree::ConstructWidget<T>()  (UMG/Public/Blueprint/WidgetTree.h)
//  - UCanvasPanel / UScrollBox / UVerticalBox / UHorizontalBox / UTextBlock (UMG components)
//  - FJsonSerializer / FJsonSerializer::Deserialize (Json module, already a module dependency)
//  - FFileHelper::LoadFileToString / FPaths::ProjectDir()
//
// The catalog only displays the 7 proven fields from Docs/recon/c-c03.json
// (logical_path, type, version_base, rows, uniform_columns, status, encoding_heuristic).
// It never names columns, never infers semantics, never creates gameplay values or DataTables.

#pragma once

#include "CoreMinimal.h"

class UCanvasPanel;
class UClass;
class UWidgetTree;

struct FLXJCatalogEntry
{
	FString LogicalPath;
	int64 Type = 0;
	int64 VersionBase = 0;
	int64 Rows = 0;
	bool bUniformColumnsNull = true;
	int64 UniformColumns = 0;
	FString Status;
	FString EncodingHeuristic;
};

struct FLXJCatalogDocument
{
	bool bStagingOnly = false;
	bool bColumnIdentityProven = true;
	FString SourceSha256;
	FString SourcePath;
	TArray<FString> HoldoutIds;
	TArray<FString> DisplayFields;
	TArray<FLXJCatalogEntry> Entries;
	TMap<FString, int32> GroupCounts;
	TArray<FString> Groups;
	int32 UniformWidthCount = 0;
	int32 VaryingWidthCount = 0;
};

namespace LXJCatalog
{
	constexpr int32 ExpectedFieldCount = 7;
	constexpr int32 ExpectedTableCount = 110;
	constexpr const TCHAR* StagingRelPath = TEXT("Assets/OriginalClient/staging/c03-shape-catalog.json");

	/** The seven proven field names, in display order. */
	const TCHAR* FieldName(int32 Index);

	/** True for widget classes living under /Game/OriginalClient/P3/ (catalog UI). */
	bool IsP3CatalogClass(const UClass* WidgetClass);

	/** Loads and validates the shape-only staging JSON; fails closed on any contract violation. */
	bool LoadStagingFile(const FString& FilePath, FLXJCatalogDocument& Out, FString& OutError);
	bool LoadProjectStaging(FLXJCatalogDocument& Out, FString& OutError);

	/** Directory part of logical_path (the catalog grouping key). */
	FString GroupOf(const FString& LogicalPath);

	/** "field=value" text for one proven field; null uniform_columns is shown as "null". */
	FString FormatField(const FLXJCatalogEntry& Entry, int32 FieldIndex);

	/** Fixed read-only / offline hint shown at the top of the catalog. */
	FString HintText();
	FString TitleText();

	/**
	 * Builds the catalog widget tree with official UMG APIs under RootCanvas.
	 * Returns the number of entry rows built (110 on success).
	 */
	int32 BuildWidgetTree(UWidgetTree* WidgetTree, UCanvasPanel* RootCanvas, const FLXJCatalogDocument& Document);
}
