// Authoritative client ServerList reader (LXJ-662).
//
// Reads /Game/Data/DT_ServerList (official UDataTable asset imported from the fixed CN2025
// client's Ini/ServerList.bin by Tools/authoritative_tables.py). A missing table is reported once
// and returns an empty catalog / null. The table has 3 rows; the prototype does not connect to
// any listed endpoint and no prototype behaviour reads this catalog.

#pragma once

#include "CoreMinimal.h"

struct FLXJServerListDef
{
	/** Row name = decimal ServerNo (4, 1, 3 in source order) */
	FString Name = TEXT("");

	/** Derived EntryIndex = 0-based source order of the *USERSERVER line (0..2) */
	int32 EntryIndex = 0;

	/** Authoritative ServerNo = GetWord after the quoted server name */
	int32 ServerNo = 0;

	/** Authoritative Enter = GetBool payload (1 = enabled) */
	int32 Enter = 0;

	/** Authoritative DistributeIP = GetString payload */
	FString DistributeIP = TEXT("");

	/** Authoritative DistributePort = GetWord payload */
	int32 DistributePort = 0;

	/** Authoritative ServerName = GetStringInQuotation payload, quotes stripped */
	FString ServerName = TEXT("");
};

namespace LXJServerLists
{
	/**
	 * All 3 client rows in ascending EntryIndex (source) order.
	 * Built once from the DT_ServerList table.
	 */
	const TArray<FLXJServerListDef>& All();

	/** Looks a row up by its ServerNo; nullptr when missing. */
	const FLXJServerListDef* FindByServerNo(int32 ServerNo);
}
