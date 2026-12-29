// Authoritative pet speech list reader (LXJ-646).
//
// Reads /Game/Data/DT_PetSpeechList (official UDataTable asset imported from the fixed CN2025
// client's Resource/Client/PetSpeechList.bin by Tools/authoritative_tables.py). A missing table
// is reported once and returns an empty catalog / null. The 689 rows are the 689 data lines of
// the source file (no header, comment or blank line; 2 tab tokens per line). Row name = decimal
// SpeechId 1..762 (689 distinct, strictly ascending, 73 missing ids in 7 ranges); SpeechText is
// the inner text of the queried token 1. The column meaning is not interpreted and no prototype
// behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJPetSpeechListDef
{
	/** Canonical decimal SpeechId 1..762 (same as the row name). Meaning NOT interpreted. */
	int32 SpeechId = 0;

	/** Inner text of the double-quoted source token 1, stored verbatim. Meaning NOT interpreted. */
	FString SpeechText;
};

namespace LXJPetSpeechLists
{
	/**
	 * All 689 client rows in SpeechId order (ascending). Built once from DT_PetSpeechList.
	 */
	const TArray<FLXJPetSpeechListDef>& All();

	/** Looks a row up by its exact decimal SpeechId; nullptr when missing. */
	const FLXJPetSpeechListDef* FindBySpeechId(int32 SpeechId);
}
