// GENERATED FILE - do not hand edit.
//
// The creation screen's option lists with the client's own Chinese labels, from
// moxiang-study/tables/char_make_options.csv (CMID_SexType / CMID_ManHairType /
// CMID_ManFaceType / CMID_WeaponType). Value is the client's dwData: sex 0/1, hair and face the
// style index, weapon the item id it starts with.
//
//   py Tools/creation_data.py            regenerate
//   py Tools/creation_data.py --check    exit 1 if this no longer matches the table

#pragma once

#include "CoreMinimal.h"

namespace LXJCharMakeOptions
{
	struct FOption
	{
		const TCHAR* Label;
		int32 Value;
	};

	struct FGroup
	{
		const TCHAR* Key;
		const TCHAR* Label;
		int32 Count;
		const FOption* Options;
	};

	static const FOption SexOptions[] = {
		{ TEXT("侠士"), 0 },
		{ TEXT("侠女"), 1 },
	};

	static const FOption HairOptions[] = {
		{ TEXT("啡色短发"), 0 },
		{ TEXT("晴空长发"), 1 },
		{ TEXT("飞龙在天"), 2 },
		{ TEXT("黑夜飘逸"), 3 },
		{ TEXT("绿草如茵"), 4 },
		{ TEXT("啡色凤冠"), 5 },
		{ TEXT("深绿芍药"), 6 },
		{ TEXT("黄色饿狼"), 7 },
	};

	static const FOption FaceOptions[] = {
		{ TEXT("鹰眼"), 0 },
		{ TEXT("慈祥"), 1 },
		{ TEXT("杀戮"), 2 },
		{ TEXT("豪侠"), 3 },
		{ TEXT("刀疤"), 4 },
		{ TEXT("冷静"), 5 },
		{ TEXT("纹身"), 6 },
		{ TEXT("奇特"), 7 },
	};

	static const FOption WeaponOptions[] = {
		{ TEXT("剑"), 12050 },
		{ TEXT("拳"), 14050 },
		{ TEXT("刀"), 16050 },
		{ TEXT("枪"), 18050 },
		{ TEXT("弓"), 20050 },
		{ TEXT("暗器"), 22050 },
	};

	static const FGroup Groups[] = {
		{ TEXT("sex"), TEXT("性别"), 2, SexOptions },
		{ TEXT("hair"), TEXT("发型"), 8, HairOptions },
		{ TEXT("face"), TEXT("脸型"), 8, FaceOptions },
		{ TEXT("weapon"), TEXT("武器"), 6, WeaponOptions },
	};

	static const int32 GroupCount = 4;
}
