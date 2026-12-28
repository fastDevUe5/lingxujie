// Rows of the authoritative cash shop item list (LXJ-617).
//
// Official shape: UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h). The rows live in
// /Game/Data/DT_DealCashItem, imported from Assets/Data/DealCashItem.csv by
// Tools/authoritative_tables.py through UDataTableFunctionLibrary::FillDataTableFromCSVFile
// (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183). The values are the fixed CN2025 client's
// Resource/DealCashItem_N.bin lines (CMHFile version base 20230131, GBK, 402 lines): 11 #TAB
// blocks of #CASHITEM rows separated by "#TAB_END" and a blank tab-only line. Each #CASHITEM line
// has 13 tab fields: #CASHITEM, CashID, pos, ItemIdx, Count, Name(Line1), Name(Line2),
// CashPrice, CouponPrice, OriginalPrice, BuyRight, LimitKind, LimitCount. The row name is the
// decimal CashID. The runtime meaning of Pos, BuyRight, LimitKind/LimitCount, the *...* tab
// wrappers, the '|' tab separator and the NameLine1/NameLine2 layout is deliberately NOT
// interpreted, and no prototype behaviour reads this table.

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "LXJDealCashItemTable.generated.h"

USTRUCT(BlueprintType)
struct FLXJDealCashItemRow : public FTableRowBase
{
	GENERATED_BODY()

	/** Client line field 1: the cash shop row id; also the decimal row name (368 distinct). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 CashId = 0;

	/** Client #TAB block index (0..10); 11 blocks in source order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 TabIndex = 0;

	/** Client #TAB label kept literally (11 distinct strings, e.g. "*..." and "...|..."). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	FString TabName;

	/** Position inside the tab; unique within each tab, 0..84 overall (header declares pos(0~149)). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 Pos = 0;

	/** ItemList id; resolves in DT_Item on all 368 rows (315 distinct items). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 ItemIdx = 0;

	/** Stack size of one purchase (1 on 346 rows; also 5, 10, 50 and 100). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 Count = 0;

	/** Client line field 5: display line 1 (GBK in the source, UTF-8 in the CSV). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	FString NameLine1;

	/** Client line field 6: display line 2 (literal "NONE" on 39 rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	FString NameLine2;

	/** Client line field 7: cash price; > 0 on 290 rows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 CashPrice = 0;

	/** Client line field 8: coupon price; > 0 on 78 rows (exactly one of the two prices is > 0). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 CouponPrice = 0;

	/** Client line field 9: 0 on all 368 rows (kept literally; meaning NOT proven). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 OriginalPrice = 0;

	/** Client line field 10: 0 on all 368 rows (kept literally; meaning NOT proven). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 BuyRight = 0;

	/** Client line field 11: purchase-limit kind, values 0/1/3/9 (meaning NOT proven). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 LimitKind = 0;

	/** Client line field 12: purchase-limit count, 0/1/3/5/10/20 (nonzero on 18 rows). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "DealCashItem")
	int32 LimitCount = 0;
};
