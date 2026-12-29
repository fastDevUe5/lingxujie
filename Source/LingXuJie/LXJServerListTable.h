// Rows of the authoritative client ServerList (LXJ-662).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The table
// lives in /Game/Data/DT_ServerList, imported from Assets/Data/ServerList.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The rows are the 3 '*USERSERVER' lines of
// the fixed CN2025 client's Ini/ServerList.bin (CMHFile version base 20230131, aes-256-ecb-zero-key,
// decoded 153 B, strict GBK, 3 CRLF lines without a trailing CRLF).
//
// Row name = decimal ServerNo (4, 1, 3 in source order). Column meaning comes from the decompiled
// reference client's LoadServerList reader; the prototype does not connect to any listed endpoint.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJServerListTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJServerListRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Derived EntryIndex = 0-based source order of the *USERSERVER line (0..2) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ServerList")
	int32 EntryIndex = 0;

	/** Authoritative ServerNo = GetWord after the quoted server name */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ServerList")
	int32 ServerNo = 0;

	/** Authoritative Enter = GetBool payload (1 = enabled) */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ServerList")
	int32 Enter = 0;

	/** Authoritative DistributeIP = GetString payload */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ServerList")
	FString DistributeIP = TEXT("");

	/** Authoritative DistributePort = GetWord payload */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ServerList")
	int32 DistributePort = 0;

	/** Authoritative ServerName = GetStringInQuotation payload, quotes stripped */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "ServerList")
	FString ServerName = TEXT("");
};
