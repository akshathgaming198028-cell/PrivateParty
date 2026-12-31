# 1.39 RUDP join handler registration trace — Capstone run #193

Date: 2026-12-31  
Workflow run: #193, run ID `52915285463`  
Artifact ID: `18309158243`  
Artifact ZIP SHA-256: `4eb70a4ea7aa5f97d1209d9c0e0ba38c229b02fcedb830f370c4f8a1547e0f9e`  
Disassembly text SHA-256: `e1442da3b88c7e3b1a5498c1be963b4f086d6c9d50fe75a6780d0a2651c8dd17`

## Registration method found

`UekDT_u_oZhEIs_` at `0x00AD886C` is the handler-registration routine: its body contains repeated delegate-construction sequences followed by calls to the shared generic `NetworkClient_1_RegisterHandler` native body at `0x01BACCA8`. Each registration block loads a command ID into `r1`, a handler delegate into `r2`, and the generic method-info pointer into `r3`.

The first registrations in the body include:

| Call site | Command ID passed in r1 | Evidence |
|---|---:|---|
| `0x00AD8C34` | 3 | Calls `0x01BACCA8` |
| `0x00AD8CA0` | 100 (`0x64`) | Calls `0x01BACCA8` |
| `0x00AD8D0C` | 149 (`0x95`) | Calls `0x01BACCA8` |
| `0x00AD8D78` | 101 (`0x65`) | Calls `0x01BACCA8` |

The 1.39 enum declares `RUDP_JOIN_MATCH = 100` and `RUDP_PLAYER_JOIN = 101`.

## Command 100 is distinguished from command 101

Metadata lists these generic instantiations at the shared native entry `0x01BACCA8`:

- `NetworkClient_1_RegisterHandler_5` handles DTO `i_u0080u0080tuP`.
- `NetworkClient_1_RegisterHandler_6` handles DTO `xSu007FX_Sq`.
- `NetworkClient_1_RegisterHandler_7` handles DTO `EfBQTtW`.

The registration sequence aligns as follows:

- Command 100 is registered using the `i_u0080u0080tuP` handler type. The matching UekDT method is `UekDT_u_u0080qUe_u0081m` at `0x00AD35C4`. Its body directly calls `uMXDrLu_l__fu0081_J` at `0x00AD3A0C`.
- Command 149 is registered using the `xSu007FX_Sq` handler type. The matching UekDT method is `UekDT_u_F_jaWu0080K` at `0x00AE7DCC`.
- Command 101 is registered at `0x00AD8D78`. The corresponding generic type is strongly indicated to be `EfBQTtW`, whose matching UekDT method is `UekDT_u_Oku0081dGRK` at `0x00AEE9A0`.

**Evidence status:** the command-101 registration callsite and command value 101 are confirmed. The `EfBQTtW` → `UekDT_u_Oku0081dGRK` pairing is a strong inference from the generic instantiation sequence and matching method signature, but the static delegate method pointer at that callsite still needs direct resolution before calling the pairing fully confirmed.

## Command-101 DTO layout candidate

`EfBQTtW` (TypeDefIndex 4590) derives from `UDPClientMessageBase` and contains:

- `y_XoMu0081o`: `FHztu0082I*` at `+0x08`
- `Eu0081nPccr`: `uint` at `+0x0C`

Nested `FHztu0082I` (TypeDefIndex 4528) contains:

- `erCfu007Fm_`: `ulong` at `+0x08`
- `QWiJtu0081D`: `uint` at `+0x10`
- `euQ_lnf`: `bool` at `+0x14`

This is a more plausible player-join payload candidate than `i_u0080u0080tuP`, which is command 100. The actual semantics of these obfuscated fields are not yet decoded.

## Important correction to earlier interpretation

`UekDT_u_u0080qUe_u0081m` is **not** the command-101 PlayerJoin handler. It is the command-100 JoinMatch handler candidate. Its DTO has `x_ya_u0080F`, a uint, and `NaLeUvx` fields; its body updates session/profile-related state. Do not use it as the source of a synthetic `RUDP_PLAYER_JOIN` packet.

## Next extraction

The next narrow run adds `UekDT_u_Oku0081dGRK` and its related session/player-creation/camera callers:

- `uMXDrLu.OnSceneLoaded/OnAwake/OnPreloadLoaded`
- PVE subclass `yOHrnqZ` preload/scene methods
- `ArenaPlayerManager.CreatePlayers/OnUmaDCReady`
- `PlayerNetwork` constructor/profile getter and `Player.CreatePlayer`
- `GameFacade.CurrentLocalPlayer/CurrentCameraControllerManager/LoadMPBattleGame`
- `MatchGameClient.HandleRecvPacket/Update/OnConnected`

This should establish what command 101 actually does and which method passes the local Player into `CameraControllerManager.ChangeCamera`.

No J7 dump, no Pad 6 test, no candidate/APK build. Static route remains active; weapon ownership remains paused.
