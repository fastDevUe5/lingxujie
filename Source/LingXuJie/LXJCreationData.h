// GENERATED FILE - do not hand edit.
//
// Written by Tools/creation_data.py from the client's models (man.chx declares these five parts).
//
//   py Tools/creation_data.py            regenerate this header and Assets/UI/character_creation.json
//   py Tools/creation_data.py --check    exit 1 if either file no longer matches the models
//
// The JSON beside it stays the readable copy; this header is what the game loads, so the screen does
// not need the Json module at runtime (a Build.cs dependency cannot be added by Live Coding) and a
// packaged build does not depend on a file under Assets/, which the cooker never ships.

#pragma once

#include "CoreMinimal.h"

namespace LXJCreationData
{
	struct FCategory
	{
		const TCHAR* Key;
		const TCHAR* Label;
		int32 Default;
		int32 OptionCount;
		const TCHAR* const* Options;
	};

	static const TCHAR* const BodyOptions[] = {
		TEXT("m_body00"),
		TEXT("m_body01"),
		TEXT("m_body02"),
		TEXT("m_body03"),
		TEXT("m_body04"),
		TEXT("m_body05"),
	};

	static const TCHAR* const HairOptions[] = {
		TEXT("m_hair01"),
		TEXT("m_hair02"),
		TEXT("m_hair03"),
		TEXT("m_hair04"),
		TEXT("m_hair05"),
		TEXT("m_hair06"),
		TEXT("m_hair07"),
		TEXT("m_hair08"),
		TEXT("m_hair_11"),
		TEXT("m_hair_12"),
		TEXT("m_hair_13"),
	};

	static const TCHAR* const FaceOptions[] = {
		TEXT("m_face01"),
		TEXT("m_face02"),
		TEXT("m_face03"),
		TEXT("m_face04"),
		TEXT("m_face05"),
		TEXT("m_face06"),
		TEXT("m_face07"),
		TEXT("m_face08"),
	};

	static const TCHAR* const HandOptions[] = {
		TEXT("m_hand01"),
		TEXT("m_hand02"),
		TEXT("m_hands"),
	};

	static const TCHAR* const ShoesOptions[] = {
		TEXT("m_shoes01"),
		TEXT("m_shoes02"),
	};

	static const FCategory Categories[] = {
		{ TEXT("body"), TEXT("BODY"), 1, 6, BodyOptions },
		{ TEXT("hair"), TEXT("HAIR"), 0, 11, HairOptions },
		{ TEXT("face"), TEXT("FACE"), 0, 8, FaceOptions },
		{ TEXT("hand"), TEXT("HAND"), 0, 3, HandOptions },
		{ TEXT("shoes"), TEXT("SHOES"), 0, 2, ShoesOptions },
	};

	static const int32 CategoryCount = 5;
}
