// LXJ-525: shared title-bar drag helpers for the three fixed-client dialogs (#MOVEABLE 1, caption 19 px).
//
// The fixed client's scripts mark CharMakeNewDlg.bin / CharSelectDlg.bin / IDDlg.bin with #MOVEABLE 1 and
// #CAPTIONRECT 0 0 W 19. Each UMG widget puts a transparent visible hit target over that caption rect and
// overrides UUserWidget::NativeOnMouseButtonDown / NativeOnMouseMove / NativeOnMouseButtonUp: the press
// captures the mouse through FReply::Handled().CaptureMouse(TakeWidget()), the move shifts the dialog's
// UCanvasPanelSlot position by the local mouse delta clamped to the viewport, and the release frees the
// capture. No engine widget class is replaced and buttons/text boxes outside the caption keep their input.

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/SizeBox.h"
#include "Components/Widget.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "Layout/Geometry.h"

namespace LXJDialogDrag
{
	/** The canvas slot of the named dialog size box, or null while the tree is not built. */
	inline UCanvasPanelSlot* DialogSlot(UUserWidget* Owner, const TCHAR* SizeBoxName)
	{
		if (!Owner)
		{
			return nullptr;
		}
		if (USizeBox* Box = Cast<USizeBox>(Owner->GetWidgetFromName(FName(SizeBoxName))))
		{
			return Cast<UCanvasPanelSlot>(Box->Slot);
		}
		return nullptr;
	}

	/** The mouse position in the owning UUserWidget's local space (same units as CanvasPanelSlot). */
	inline FVector2D MouseLocal(const FGeometry& Geometry, const FPointerEvent& MouseEvent)
	{
		return Geometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition());
	}

	/** True when the event position is inside the named title-bar hit target (restricts drag to caption). */
	inline bool IsUnderHandle(UUserWidget* Owner, const TCHAR* HandleName, const FPointerEvent& MouseEvent)
	{
		if (!Owner)
		{
			return false;
		}
		if (UWidget* Handle = Owner->GetWidgetFromName(FName(HandleName)))
		{
			return Handle->GetCachedGeometry().IsUnderLocation(MouseEvent.GetScreenSpacePosition());
		}
		return false;
	}

	/** Keep the whole dialog inside the viewport while preserving its anchor/alignment mapping. */
	inline FVector2D ClampPosition(const FGeometry& Geometry, const UCanvasPanelSlot* Slot,
		const FVector2D& DesiredPosition)
	{
		if (!Slot)
		{
			return DesiredPosition;
		}
		const FVector2D ParentSize = Geometry.GetLocalSize();
		const FAnchors Anchors = Slot->GetAnchors();
		const FVector2D Alignment = Slot->GetAlignment();
		const FVector2D Size = Slot->GetSize();
		if (ParentSize.X <= 0.0 || ParentSize.Y <= 0.0 || Size.X <= 0.0 || Size.Y <= 0.0)
		{
			return DesiredPosition;
		}
		const double AnchorX = Anchors.Minimum.X;
		const double AnchorY = Anchors.Minimum.Y;
		double Left = AnchorX * ParentSize.X + DesiredPosition.X - Alignment.X * Size.X;
		double Top = AnchorY * ParentSize.Y + DesiredPosition.Y - Alignment.Y * Size.Y;
		Left = FMath::Clamp(Left, 0.0, FMath::Max(0.0, ParentSize.X - Size.X));
		Top = FMath::Clamp(Top, 0.0, FMath::Max(0.0, ParentSize.Y - Size.Y));
		return FVector2D(Left - AnchorX * ParentSize.X + Alignment.X * Size.X,
			Top - AnchorY * ParentSize.Y + Alignment.Y * Size.Y);
	}
}
