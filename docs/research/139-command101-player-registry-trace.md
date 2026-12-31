# 1.39 command-101 PlayerJoin → MatchGame registry trace

Date: 2026-12-31  
Capstone workflow run #194: `52916122304`  
Capstone artifact ID: `18309901284`  
Capstone ZIP SHA-256: `03c630a89285c66c9f0c13cd1ddc691fa33c8202346ef2fec744d089ff5a5883`  
Capstone text SHA-256: `e1c4f76f904d1a4105a32a679d5fe69ad5ce96b0d8c244df4b099209fa49da6d`  
Ghidra workflow run #5: `52916155798`  
Ghidra artifact ID: `18309092894`  
Ghidra ZIP SHA-256: `bd5b256c0f93f92d136172b2d9c96a19f9455cbeddb6735a718d9e6a9d6b448d`  
Input library SHA-256: `2c940d89b4ae6ca5e8733a3adc258fc63ececae384fdc8551cfe21508e50b011`

## Command 101 handler candidate

The registration routine `UekDT_u_oZhEIs_` contains a registration call at `0x00AD8D78` with command ID `0x65` (101). The matching generic registration instantiation is strongly indicated to be `NetworkClient_1_RegisterHandler_7`, whose DTO type is `EfBQTtW`. The matching UekDT method signature is:

`UekDT_u_Oku0081dGRK(UekDT_u*, EfBQTtW*, MethodInfo*)` at `0x00AEE9A0`.

The numeric command-101 registration site is confirmed; the exact static delegate method pointer still awaits the registration-table resolver (workflow run #196). Therefore the `EfBQTtW` → `UekDT_u_Oku0081dGRK` pairing remains a strong inference until that resolver reports the actual pointer.

## What the command-101 handler does

Capstone instruction trace of `UekDT_u_Oku0081dGRK` shows:

1. Calls `UekDT_u__X_ro_m` at `0x00AC4674` and exits early unless the session/game state check passes.
2. Reads `EfBQTtW.y_XoMu0081o` (nested `FHztu0082I*`) from DTO offset `+0x08`.
3. Reads nested fields:
   - 64-bit value at `FHztu0082I+0x08` (`erCfu007Fm_`)
   - uint at `FHztu0082I+0x0C` (the next field is at managed offset `+0x10`; the assembly uses the relevant word from the nested DTO)
   - bool at `FHztu0082I+0x14` (`euQ_lnf`)
4. Calls `GameFacade_CurrentMatch` at `0x015F5E44` and then calls `yTXBUny_Oc_rVNO` at `0x00E655C4` with the current MatchGame object and the nested 64-bit/uint identity values.
5. If the match method reports success, it updates UI model state through `UIModelManager_GetModel` generic instantiations, `UIModelSpectator_set_GroupIconEnabled` (`0x0156EDE4`), and `UIModelSpectator_RecordMatchInfo` (`0x01575A8C`).

This is much stronger than the earlier profile-only DTO consumer: command 101 reaches the active MatchGame object and invokes a method on its player registry type. It is the current own/remote player-join registration path to investigate.

## Why the MatchGame call matters

`yTXBUny` (TypeDefIndex 3957) contains these fields:

- `clPeVU_`: `Player*` at `+0x10`
- `saaZt_z`: `Dictionary<QWiJtu0081D, Player>*` at `+0x1C`
- `HIcq_Gi`: `Dictionary<QWiJtu0081D, Player>*` at `+0x20`
- `jvIcx_B`: `Dictionary<byte, Player>*` at `+0x24`
- `Ie__bu0082U`: `Dictionary<QWiJtu0081D, Player>*` at `+0x28`
- `wwFjhNj`: `Dictionary<QWiJtu0081D, NetworkAIPawn>*` at `+0x2C`
- Additional dictionaries for other player/entity categories follow.

So `yTXBUny_Oc_rVNO` is a method on the actual MatchGame/player-registry object, not merely a lobby UI model. Its signature is `bool yTXBUny_Oc_rVNO(yTXBUny*, uint64_t, QWiJtu0081D)`.

**Still not proven:** whether this method creates a Player entity, adds an existing Player to a dictionary, identifies the local player and assigns `clPeVU_`, or only records a join entry. Its native entry is only 8 bytes in the metadata map, likely a thunk to a shared implementation. The next extraction adds this method and the related `yTXBUny` player lookup/add/set methods to trace its actual implementation.

## Command 100 correction: it is time synchronization

The command-100 handler `UekDT_u_u0080qUe_u0081m` calls `uMXDrLu_l__fu0081_J` at `0x00AD3A0C`. The actual ARM body:

- calls `TimeService_get_TickCount` at `0x01ACACAC`
- subtracts the DTO uint argument from the tick count as a 64-bit value
- stores the result at `uMXDrLu+0x70` (managed field `_VFjICd`, type `long`).

This is a server/client tick offset update, **not** a player ID setter. The previous provisional interpretation has been corrected.

## Remaining work

- Resolve the exact command-101 delegate method pointer from the registration static-data chain (run #196).
- Follow `yTXBUny_Oc_rVNO` through its thunk/shared implementation and inspect `yTXBUny_u0082aSTHWo`, `yTXBUny_qAdmgNQ`, `yTXBUny__Uu0080zkrO`, `yTXBUny_PJJPuBJ`, and related player dictionary methods.
- Determine whether the command-101 path sets `yTXBUny.clPeVU_` (local Player) and which code calls `CameraControllerManager.ChangeCamera` with that Player.
- Trace player construction/registration and the scene-load path; then confirm `COWReplicationEntity.RegisterEntity` and `MatchGame.RegisterRepEntity` are reached for the local Player.
- No J7 dump, Pad 6 test, APK/candidate build, or weapon work.

Ghidra run #5 emitted 122/122 bounded target bodies with zero context-reset or decompile-failure messages. This confirms the clean-context pipeline is now working, though PIC/shared-method pseudocode still needs Capstone cross-checks.
