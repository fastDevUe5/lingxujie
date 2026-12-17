# Project Context

## Overview

LingXuJie (灵虚界) — Unreal Engine 5.8.4 cultivation (xianxia) MMO prototype built with C++ and editor Python.
Current phase: recreating Moxiang (墨香) map 17 (Lanzhou) as a vertical slice, with a 103 creation scene (L_CharMake) in progress.

## Key Systems

- Gameplay: `LXJGameMode`, `ALXJCharacter` (camera, dash/dodge/glide), `LXJCombatComponent` (3 skills, mana, cooldowns), `LXJHealthComponent`, `LXJProgressComponent` (XP/level), `LXJMonster*` + `LXJMonsterBrain.h`, `LXJProjectile`, `LXJItems`/`LXJPickup`, `LXJInventoryComponent`.
- HUD/UI: C++ `LXJHUD` (Canvas) legacy; new creation UI is `LXJCreationWidget` / `ALXJCharMakeHUD` (LXJ-50x work).
- World: level truth is `Tools/build_level.py` + `Assets/Map/p0_world.json` (rebuild is clear-and-rebuild); map `Content/Maps/LingXuJie.umap` is versioned.
- Data: `LXJCreationData.h` / `LXJCharMakeOptionsData.h` generated headers (legacy), Moxiang source tables under `Assets/`.
- Validation: `Content/Python/lingxujie_tools/validators.py` (DataValidation rules), `Tools/*.py` + `Tools/*.sh` tooling.

## Conventions

- Assets: `/Game/Moxiang/...`, `/Game/Characters/...`, `/Game/UI/CharMake/...`; textures T_*, materials M_*/MI_*, static meshes SM_*.
- Workflow: one change at a time -> rebuild -> screenshot -> `bash Tools/log_scan.sh` -> update `Docs/NEXT-SESSION.md` -> commit.
- Chinese art direction: Eastern ancient/xianxia (唐宋木构/青瓦/朱砂/黛青), realistic PBR, no cartoon.
- Details: see `AGENTS.md`, `Docs/PLAN.md`, `Docs/DECISIONS.md`, `Docs/LEARNING-INDEX.md`.
