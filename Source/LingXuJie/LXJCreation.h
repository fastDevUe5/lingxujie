// Character-creation screen: the option table, the cursor arithmetic and the selection state.
//
// The option list is NOT hand-written here and not read from disk: LXJCreationData.h is generated from the
// client's models by Tools/creation_data.py (5 parts / 30 options, defaults = what man.chx declares), and
// `py Tools/creation_data.py --check` fails as soon as the two disagree. A generated table rather than a
// JSON read because adding the Json module to LingXuJie.Build.cs is a build-rule change Live Coding cannot
// apply (AGENTS 2b forbids restarting the editor to compile), and a packaged build never ships Assets/.
//
// Why a plain struct and not a UObject: the interface is a static transition stub (characters do not
// enter the level yet, per Docs/CREATION-UI.md), and a UCLASS here would add a second class for a screen
// that will be rebuilt once character generation lands. Keeping the state non-reflected also lets the HUD
// grow it without a class-layout change, which Live Coding cannot patch.
//
// Everything below is header-only and inline on purpose: LXJChooseAnimState (LXJCharacter.h) is the
// precedent - the cursor rule is a pure function so tests can pin it down instead of a human watching the
// viewport.

#pragma once

#include "CoreMinimal.h"
#include "HAL/IConsoleManager.h"
#include "LXJCreationData.h"

/** What the screen is doing. Confirmed means "the choice was logged"; nothing else happens yet. */
enum class ELXJCreationState : uint8
{
	Browsing,
	Confirmed,
	Cancelled
};

/** One row of the screen: a body part and its options, expanded from the generated table. */
struct FLXJCreationCategory
{
	FString Key;
	FString Label;
	TArray<FString> Options;
	int32 Default = 0;
};

/** The generated table, in the order the client's man.chx lists the parts. */
struct FLXJCreationTable
{
	TArray<FLXJCreationCategory> Categories;

	int32 OptionCount() const
	{
		int32 Total = 0;
		for (const FLXJCreationCategory& Category : Categories)
		{
			Total += Category.Options.Num();
		}
		return Total;
	}
};

namespace LXJCreation
{
	/**
	 * Move a cursor by Delta inside [0, Count), wrapping at both ends.
	 *
	 * Pure so the wrap rule is testable: a screen where Down on the last row does nothing, or where a
	 * single-option part can be stepped past option 01, is a bug a machine can find faster than I can.
	 * Out-of-range Current is normalised first instead of being trusted; Count <= 0 returns 0 because a
	 * category with no models is a data problem, not a crash.
	 */
	inline int32 StepIndex(int32 Current, int32 Delta, int32 Count)
	{
		if (Count <= 0)
		{
			return 0;
		}
		const int32 Wrapped = ((Current % Count) + Count) % Count;
		return (((Wrapped + Delta) % Count) + Count) % Count;
	}

	/**
	 * The switch from Docs/CREATION-UI.md section 4. Default 0: the screen stays out of the way.
	 *
	 * Defined in LXJCreation.cpp at namespace scope so it is registered when the module loads: a
	 * function-local static would only exist after the HUD had already drawn a frame, and
	 * `LingXuJie.ShowCreation 1` typed before that would be "unknown console variable" and silently do
	 * nothing (measured: the variable was absent from SearchCVars until PIE started).
	 */
	extern TAutoConsoleVariable<int32> CVarShowCreation;

	inline bool IsOpen()
	{
		return CVarShowCreation.GetValueOnGameThread() != 0;
	}

	/** Expands the generated table. False (with a reason) instead of drawing an empty screen. */
	inline bool BuildTable(FLXJCreationTable& Out, FString& OutError)
	{
		Out.Categories.Reset();
		for (int32 Index = 0; Index < LXJCreationData::CategoryCount; ++Index)
		{
			const LXJCreationData::FCategory& Source = LXJCreationData::Categories[Index];
			if (Source.OptionCount <= 0 || !Source.Options || !Source.Key)
			{
				OutError = FString::Printf(TEXT("generated category %d is empty"), Index);
				return false;
			}

			FLXJCreationCategory Category;
			Category.Key = Source.Key;
			Category.Label = Source.Label ? Source.Label : Source.Key;
			for (int32 Option = 0; Option < Source.OptionCount; ++Option)
			{
				Category.Options.Add(Source.Options[Option]);
			}
			Category.Default = FMath::Clamp(Source.Default, 0, Category.Options.Num() - 1);
			Out.Categories.Add(MoveTemp(Category));
		}

		if (Out.Categories.Num() == 0)
		{
			OutError = TEXT("LXJCreationData.h has no categories - run py Tools/creation_data.py");
			return false;
		}
		return true;
	}
}

/**
 * What the player picked, and where the cursor is.
 *
 * Deliberately dumb: no drawing, no input reading, so the tests can drive it with numbers and the HUD
 * only has to translate keys into StepRow/StepChoice/Confirm/Cancel.
 */
struct FLXJCreationModel
{
	ELXJCreationState State = ELXJCreationState::Browsing;
	FLXJCreationTable Table;
	TArray<int32> Choices;
	int32 Row = 0;
	bool bLoaded = false;
	FString LoadError;

	bool Load()
	{
		bLoaded = LXJCreation::BuildTable(Table, LoadError);
		if (bLoaded)
		{
			ResetToDefaults();
			Row = 0;
			State = ELXJCreationState::Browsing;
		}
		return bLoaded;
	}

	/** Every row back to what man.chx declares; used on load and on Esc. */
	void ResetToDefaults()
	{
		Choices.Reset();
		for (const FLXJCreationCategory& Category : Table.Categories)
		{
			Choices.Add(Category.Default);
		}
	}

	void StepRow(int32 Delta)
	{
		Row = LXJCreation::StepIndex(Row, Delta, Table.Categories.Num());
	}

	void StepChoice(int32 Delta)
	{
		if (!Table.Categories.IsValidIndex(Row) || !Choices.IsValidIndex(Row))
		{
			return;
		}
		Choices[Row] = LXJCreation::StepIndex(Choices[Row], Delta, Table.Categories[Row].Options.Num());
	}

	void Confirm()
	{
		State = ELXJCreationState::Confirmed;
	}

	void Cancel()
	{
		ResetToDefaults();
		State = ELXJCreationState::Cancelled;
	}

	const FLXJCreationCategory* CurrentCategory() const
	{
		return Table.Categories.IsValidIndex(Row) ? &Table.Categories[Row] : nullptr;
	}

	FString CurrentOption() const
	{
		const FLXJCreationCategory* Category = CurrentCategory();
		if (!Category || !Choices.IsValidIndex(Row) || !Category->Options.IsValidIndex(Choices[Row]))
		{
			return FString();
		}
		return Category->Options[Choices[Row]];
	}

	/** `body=m_body01 hair=m_hair01 face=... ` - the line the acceptance check greps for. */
	FString DescribeSelection() const
	{
		TArray<FString> Parts;
		for (int32 Index = 0; Index < Table.Categories.Num(); ++Index)
		{
			const FLXJCreationCategory& Category = Table.Categories[Index];
			const int32 Choice = Choices.IsValidIndex(Index) ? Choices[Index] : Category.Default;
			const FString Name = Category.Options.IsValidIndex(Choice) ? Category.Options[Choice] : FString();
			Parts.Add(FString::Printf(TEXT("%s=%s"), *Category.Key, *Name));
		}
		return FString::Join(Parts, TEXT(" "));
	}
};
