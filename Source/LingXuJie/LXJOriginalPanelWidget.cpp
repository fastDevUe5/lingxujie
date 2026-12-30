// P2-03 original UI panel sample (LXJ-716). See the header for the why.
//
// Official mechanisms used:
//  - UUserWidget::Initialize(): Engine/Source/Runtime/UMG/Private/UserWidget.cpp:135 creates the
//    transient UWidgetTree (line 162) when it is null.
//  - UUserWidget::RebuildWidget(): UserWidget.cpp:1190 is the sanctioned place to build the tree.
//  - UWidgetTree::ConstructWidget<T>(): Engine/Source/Runtime/UMG/Public/Blueprint/WidgetTree.h:106.
//  - UDataTable::GetAllRows<FLXJOriginalPanelRow>(): Engine/Classes/Engine/DataTable.h.

#include "LXJOriginalPanelWidget.h"

#include "LXJCatalog.h"

#include "Blueprint/WidgetTree.h"
#include "Components/CanvasPanel.h"
#include "Components/MultiLineEditableText.h"
#include "Components/TextBlock.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace
{
	const TCHAR* const DefaultPanelTablePath = TEXT("/Game/OriginalClient/P2/ui/DT_P2UIPanel.DT_P2UIPanel");
}

void ULXJOriginalPanelWidget::EnsureStaticTree()
{
	if (!WidgetTree)
	{
		Initialize();
	}
	BuildStaticTree();
}

void ULXJOriginalPanelWidget::BuildStaticTree()
{
	if (!WidgetTree)
	{
		return;
	}

	// Idempotent: a previously built root is rebuilt from the table.
	WidgetTree->RootWidget = nullptr;
	WidgetTree->ForEachWidget([](UWidget* Widget)
	{
		if (Widget)
		{
			Widget->RemoveFromParent();
		}
	});

	// P3-02 (LXJ-719): catalog widgets live under /Game/OriginalClient/P3/ and are built from
	// the shape-only staging JSON with the official UMG API. No DataTable is created or read.
	if (LXJCatalog::IsP3CatalogClass(GetClass()))
	{
		UCanvasPanel* CatalogRoot = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("P3Root"));
		WidgetTree->RootWidget = CatalogRoot;
		FLXJCatalogDocument Catalog;
		FString CatalogError;
		if (CatalogRoot && LXJCatalog::LoadProjectStaging(Catalog, CatalogError))
		{
			LXJCatalog::BuildWidgetTree(WidgetTree, CatalogRoot, Catalog);
		}
		return;
	}

	if (!PanelDataTable)
	{
		PanelDataTable = LoadObject<UDataTable>(nullptr, DefaultPanelTablePath);
	}
	if (!PanelDataTable)
	{
		return;
	}

	TArray<FName> RowNames = PanelDataTable->GetRowNames();
	RowNames.Sort([](const FName& A, const FName& B)
	{
		return A.ToString() < B.ToString();
	});

	UCanvasPanel* RootCanvas = nullptr;
	TArray<UWidget*> Children;
	for (const FName& RowName : RowNames)
	{
		const FLXJOriginalPanelRow* Row = PanelDataTable->FindRow<FLXJOriginalPanelRow>(RowName, TEXT("LXJOriginalPanelWidget"), false);
		if (!Row)
		{
			continue;
		}
		const FName WidgetName = RowName;
		if (Row->WidgetClass == TEXT("CanvasPanel"))
		{
			if (!RootCanvas)
			{
				RootCanvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), WidgetName);
				WidgetTree->RootWidget = RootCanvas;
			}
			continue;
		}
		if (Row->WidgetClass == TEXT("TextBlock"))
		{
			UTextBlock* Widget = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), WidgetName);
			Widget->SetText(FText::FromString(Row->DisplayText));
			Children.Add(Widget);
		}
		else if (Row->WidgetClass == TEXT("MultiLineEditableText"))
		{
			UMultiLineEditableText* Widget = WidgetTree->ConstructWidget<UMultiLineEditableText>(UMultiLineEditableText::StaticClass(), WidgetName);
			Widget->SetText(FText::FromString(Row->DisplayText));
			Children.Add(Widget);
		}
	}
	if (RootCanvas)
	{
		for (UWidget* Child : Children)
		{
			if (Child)
			{
				RootCanvas->AddChild(Child);
			}
		}
	}
}

TSharedRef<SWidget> ULXJOriginalPanelWidget::RebuildWidget()
{
	EnsureStaticTree();
	return Super::RebuildWidget();
}

FString ULXJOriginalPanelWidget::ReadStaticTreeJson() const
{
	TSharedRef<FJsonObject> Obj = MakeShared<FJsonObject>();
	Obj->SetBoolField(TEXT("has_widget_tree"), WidgetTree != nullptr);
	Obj->SetStringField(TEXT("widget_class"), GetClass() ? GetClass()->GetName() : FString());
	TArray<UWidget*> Widgets;
	if (WidgetTree)
	{
		WidgetTree->GetAllWidgets(Widgets);
	}
	Widgets.Sort([](const UWidget& A, const UWidget& B)
	{
		return A.GetName() < B.GetName();
	});
	TArray<TSharedPtr<FJsonValue>> WidgetValues;
	TMap<FString, int32> ClassCounts;
	for (const UWidget* Widget : Widgets)
	{
		if (!Widget)
		{
			continue;
		}
		const FString ClassName = Widget->GetClass() ? Widget->GetClass()->GetName() : FString();
		TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
		Entry->SetStringField(TEXT("name"), Widget->GetName());
		Entry->SetStringField(TEXT("class"), ClassName);
		const UPanelWidget* Parent = Widget->GetParent();
		Entry->SetStringField(TEXT("parent"), Parent ? Parent->GetName() : FString());
		Entry->SetStringField(TEXT("text"), FString());
		if (const UTextBlock* TextWidget = Cast<UTextBlock>(Widget))
		{
			Entry->SetStringField(TEXT("text"), TextWidget->GetText().ToString());
		}
		else if (const UMultiLineEditableText* MultiLineWidget = Cast<UMultiLineEditableText>(Widget))
		{
			Entry->SetStringField(TEXT("text"), MultiLineWidget->GetText().ToString());
		}
		WidgetValues.Add(MakeShared<FJsonValueObject>(Entry));
		ClassCounts.FindOrAdd(ClassName)++;
	}
	Obj->SetNumberField(TEXT("widget_count"), WidgetValues.Num());
	Obj->SetArrayField(TEXT("widgets"), WidgetValues);
	Obj->SetStringField(TEXT("root_widget"), WidgetTree && WidgetTree->RootWidget ? WidgetTree->RootWidget->GetName() : FString());
	Obj->SetStringField(TEXT("root_class"), WidgetTree && WidgetTree->RootWidget && WidgetTree->RootWidget->GetClass() ? WidgetTree->RootWidget->GetClass()->GetName() : FString());
	TSharedRef<FJsonObject> Counts = MakeShared<FJsonObject>();
	for (const TPair<FString, int32>& Pair : ClassCounts)
	{
		Counts->SetNumberField(Pair.Key, Pair.Value);
	}
	Obj->SetObjectField(TEXT("class_counts"), Counts);

	FString Output;
	TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
	FJsonSerializer::Serialize(Obj, Writer);
	return Output;
}

FString ULXJOriginalPanelLibrary::ReadPanelStaticTree(UClass* WidgetClass)
{
	UClass* TargetClass = WidgetClass ? WidgetClass : ULXJOriginalPanelWidget::StaticClass();
	if (!TargetClass || !TargetClass->IsChildOf(ULXJOriginalPanelWidget::StaticClass()))
	{
		TSharedRef<FJsonObject> Error = MakeShared<FJsonObject>();
		Error->SetStringField(TEXT("error"), TEXT("WidgetClass is not a ULXJOriginalPanelWidget subclass"));
		FString Output;
		TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&Output);
		FJsonSerializer::Serialize(Error, Writer);
		return Output;
	}

	ULXJOriginalPanelWidget* Widget = NewObject<ULXJOriginalPanelWidget>(GetTransientPackage(), TargetClass, NAME_None, RF_Transient);
	if (!Widget)
	{
		return TEXT("{\"error\":\"NewObject failed\"}");
	}
	Widget->AddToRoot();
	Widget->EnsureStaticTree();
	const FString Result = Widget->ReadStaticTreeJson();
	Widget->RemoveFromRoot();
	return Result;
}
