# PrivateParty blueprint (1.0.4 offline, for porting to 1.39 later)

Target build: Free Fire 1.0.4 (`v1.0.4.xapk`, inner `com.dts.freefire.apk`).
Native library: `lib/armeabi-v7a/libil2cpp.so`, 32-bit ARM, ARM mode, not XOR-encoded.
All addresses are RVAs in that library. Patches are plain ARM instructions written
at the same file offset as the RVA.

Method names come from the Il2CppDumper method map (`script.json`, published on the
work release as `alpha-1.0.4-script.json.zip`).

## 1. Completed patches

### Patch A: Guest button runs the offline login
- Spec: `tools/patches/alpha104_play_singleplayer.json` (patch 1), also in the earlier `alpha104_guest_offline.json`.
- Where: `UILoginController.OnBtnLoginClick` at RVA 0xED4F40.
- Change: first instruction replaced with `b 0xED52A0` (bytes `d6 00 00 ea`).
- Target: `UILoginController.OnBtnLoginOfflineClick` at RVA 0xED52A0.
- Logic in plain English: the original Guest button sends a server login request.
  The offline handler builds a guest identity on the device (device data, MD5 hash,
  random numbers) and opens the lobby without any server call.
- Result on device: Guest → lobby works offline.

### Patch B: Play button starts the singleplayer match
- Spec: `tools/patches/alpha104_play_singleplayer.json` (patch 2).
- Where: `UILobbyController.OnBtnLoginClick` at RVA 0xED197C. This is the lobby's Play button.
- Change: first instruction replaced with `b 0xED1898` (bytes `c5 ff ff ea`).
- Original Play behavior: calls `UIModelMatch.RequestStartMatchMaking` (RVA 0xED1CAC),
  which sends `TCP_MatchMakingStartData` to the server. Offline, that fails with "Lỗi mạng:4".
- Target: `UILobbyController.OnBtnEnterGameSGClick` at RVA 0xED1898 (the existing singleplayer entry).
- Logic in plain English:
  1. Runs a one-time class-initialization check (`bl 0x10a47e4`).
  2. Gets the `GameEngine` instance from its static storage (`[class + 0x50]` → `[+0]`).
  3. If the instance is null, shows an error popup (`UIHudPopupView`).
  4. Otherwise, tail-calls the generic loader `GameEngine.LoadAndRun<...>` at RVA 0x574CBC with the singleplayer method-info (record at VA 0x14B5C50 for `LoadAndRun<SingleplayerGame>`).
- Result on device: Play → loading → full map offline match. Parachute, landing, shooting work.
- Known gaps: few bots (they stand still), few loot items (only AWM, knife, UMP), loot can't be picked up, the backpack doesn't drop items, no waiting room or countdown, greyed-out lobby buttons.

### Port notes for 1.39
- Find the 1.39 equivalents by name in its method map, not by address. The 1.0.4 RVAs will not match.
- The same two-branch idea applies: guest → offline handler, Play → singleplayer handler.
- Check that 1.39 has no anti-cheat that checks native code (the Barbosa build had one and crashed when native code was changed; 1.0.4 does not appear to).

## 2. Account naming: findings (not yet implemented)

Goal: after a guest login, show a name screen, then enter the lobby.

- `UILoginController.OnBtnRegisterClick` (RVA 0xED566C): validates the name field.
  Checks for empty input (`System.String.IsNullOrEmpty`), special characters
  (`IllegalWordDetection.ContainsSpecialCharacters`), and illegal words
  (`IllegalWordDetection.ContainsIllegalWords`). Reads field text with `UIInput.get_value`.
  Then calls the request. Current scene check: `GameFacade.CurrentUIScene`.
- `UIModelLogin.RequestRegister` (RVA 0xED5EAC): builds `message.HTTP_RegisterReq`
  using `SystemInfo.deviceUniqueIdentifier`. If the nickname is empty, it calls
  `PlayerNickNameGen.GetRandomNickName` (RVA 0xA47C6C).
- Response callback (RVA 0xEDCB5C):
  - On success: calls `UIModelLogin.RequestLoginByDeviceID` (RVA 0xED5044), which logs in with the device ID.
  - On error: `UICOWBaseScene.ShowNetworkErrorMessageBox` (RVA 0xD13834) or an error popup.
- `UILoginController.OnDataChanged` (RVA 0xED6554): data-change handler. Checks model
  flags with `GCommon.BitArray.HasFlag` (RVA 0xDE6428), opens UI with
  `UIBaseScene.OpenUI` (RVA 0xADB530), and shows or hides GameObjects with
  `GameObject.SetActive` (RVA 0xC87DFC). This is where the register panel is shown.
  The exact model flag that shows the name panel is not yet identified.
- Player name storage: `COW.Player.set_NickName` (RVA 0xA45EB8), `COW.Player.get_NickName` (RVA 0xA45EB0).
- Random name helper: `UILoginViewExt.SetRandomName` (RVA 0xED7224).
- Login view fields: `InputNickName`, `InputCode`, `BtnRegister`, `RegisterPanel`.

Open questions for later:
1. Which model flag makes `OnDataChanged` show the register panel after the offline guest login?
2. Where the nickname is written offline (`Player.set_NickName` needs the player instance).

## 3. Waiting room (in progress)

- Scene type: `GameEngine.LoadAndRun<MultiplePlayerGameWaiting>` exists (same shared generic at RVA 0x574CBC).
- Waiting UI: `UIMatchMakingWatingController` (ctor 0xED9778, OnUIInit 0xED9800, Update 0xED9940, OnBtnCancel 0xED9B10),
  `UIMatchMakingWaitingView` (ctor 0xED9664, OnInit 0xED966C).
- Matchmaking start: `UIModelMatch.StartMatch` (RVA 0xEDD3D8).
- Matchmaking success callback: `UIFrontEndScene.OnStartMatchMaking` (RVA 0xD229DC).

## Tools and workflows
- `tools/patch_apk.py` with spec files under `tools/patches/`. Workflow: `.github/workflows/patch-apk.yml` (reads `.xapk` sources; `inner_apk` key selects the APK).
- `recover-alpha.yml`: Il2CppDumper recovery and publishes `alpha-1.0.4-script.json.zip`.
- `inspect-alpha.yml`: Il2CppInspector. It still fails on 1.0.4 with IndexOutOfRange; use the Il2CppDumper method map instead.
- Verify every patch by downloading the APK through the REST API and comparing bytes at the RVA.

## 4. Match chain (confirmed from the scene-loader callers, 1.0.4)

All scene loads go through `GameEngine.LoadAndRun<T>` at RVA 0x574CBC. The only callers are:
- `LobbyServiceConnectionHandler.OnMsgMatchMaking` (0xA30678), call at 0xA30A1C → loads `MultiplePlayerGameWaiting` (warehouse waiting room). Triggered by the server's matchmaking reply.
- `MultiplePlayerGameMessageHandler.OnMsgBattleStart` (0xA3DC30), call at 0xA3DE58 → loads `MultiplePlayerGameBattle` (the match). Triggered by the server's battle-start message, which is what ends the waiting countdown.
- `UILobbyController.OnBtnLoginClick` (Play, 0xED197C), call at 0xED1B40 → our patched entry.
- `COWGameEntry.Start` (0xFB4B34) → app start.

Offline, both server messages are missing. The current build skips the waiting room and the battle-start message by loading `SingleplayerGame` directly from Play (patch B).

Countdown: `UIMatchMakingWatingController.Update` (0xED9940) is a count-up timer for the search screen only. The 40–45 second warehouse countdown is not in the code paths traced so far; it is presumably tied to the waiting room state after `OnMsgSyncGRIData` (0xA41068) → `CheckMatchStarted` (0xA3A2CC), which reads `GameFacade.CurrentMatch`.

Open for the waiting room: a local stand-in for `OnMsgBattleStart` (or a direct `LoadAndRun<MultiplePlayerGameWaiting>` followed by a local timer) needs a native stub, because the loader call needs its own MethodInfo pointer.

## 5. Waiting room and overlay (findings, 1.0.4)

- Warehouse waiting room (`MultiplePlayerGameWaiting`): loads only after the server's matchmaking reply. It joins by `SendJoinGame` (`C2S_RUDP_JoinMatch_Req`), and its scene load depends on match data the server sends. Stubbing the join and the scene-load did not prevent a crash; a SIGBUS occurred in the class setup of `LoadAndRun<MultiplePlayerGameWaiting>` (inside `0x10B9288`, the call at 0x574D38).
- Search overlay (`UIMatchMakingWatingController`): opened from `UIFrontEndScene.OnStartMatchMaking` (0xD22AE8, `UIBaseScene.OpenUI`), which runs on the server's matchmaking reply. Its `Update` (0xED9940) counts up elapsed seconds into `[this+0x2C]` and writes the label. It starts with a one-time init check at 0xED9940..0xED996C.
- Key open issue: Play never triggers the server reply, so the overlay never opens in our build.

## 6. Singleplayer match: why it feels like a dev sandbox (static findings)

- `SingleplayerGame.OnGameSetup` (0xD13FA8):
  - `AddAI(10)`: requests 10 bots (argument `mov r1, #0xA`).
  - `AddVehicle(1)` and three more `AddVehicle` calls: vehicles.
  - `AddPickup(...)` is called once (0xD14008) at `Vector3.zero`, then `PutOnGround`. So there is one ground pickup spawn per match, not a loot table.
- `SingleplayerGame.AddAI` (0xD14014): loops over the count, creates a `PlayerID` and calls `Match.AddPlayer` (0xA324CC). Some iterations exit early (conditional branches around 0xD14090..0xD14110), which may explain fewer bots actually spawning.
- `AI_FindPickup` (0xFA2CC4..0xFA2CE0): the bot state that searches for pickups. With one pickup, bots have little to find; their movement/roam states are not yet traced.
- Infinite ammo: `Weapon.IsInfinityAmmo` (0x35A5A8). It reads `[weapon+0x20]` (owner) and returns true when `[owner+0x74] == 0`. Offline, that field is 0, so ammo is treated as infinite.
- Safe zone: `SafeZone.OnFixedUpdate` (0xD0F20C) needs `GameFacade.CurrentMatch` and a registered zone. Zone setup is driven by the server message `OnMsgSafeZoneChanged` (0xA3DEC0) and `SafeZone.InitByMessage` (0xD0FC9C). Offline, nothing calls it, so the zone is probably never initialized (not yet confirmed at runtime).
- Backpack drops: only online paths found (`PlayerNetwork.SyncDropInventory`, `MultiplePlayerGameMessageHandler.OnMsgDropInventory`). No offline drop handler found yet.
- Ground pickups: `InventoryManager.DoActionPickupItemOffline` (0xA1EC08) exists; online pickup goes through `DoActionPickupItem` and the server reply `OnResActionPickupItem`. Why the offline pickup doesn't work is not yet traced.

## 7. Pickups and routing (static, 1.0.4)

- `SingleplayerGame.AddPickup(position, dataID, count)` (0xD1437C) is called once in `OnGameSetup` with dataID = 0 and count = 0. That single call is a placeholder, not a loot table.
- `LevelContainer` keeps the map's real pickup list at field offset 0x38. `LevelContainer.GetPickUpList` (0xA29C58) is a plain getter for it. The list is filled by the function at 0xA29C60, which reads level data (map object at `[r4+0x10]`, data at `[r4+0xC]`). So the map's spawn data is loaded from the game's level files, not from the server.
- `MapMsgid2PickUp` (0xA2A048) builds a `PickUp` from (uid, dataID, count). This is the online path the server message feeds into. Offline, the same creation could be called locally.
- Routing: `InventoryManager.DoActionPickupItemOffline` (0xA1EC08) is wired in `Player.InitProperties` and `PlayerNetwork.InitProperties`. The choice comes from `GameFacade.IsOnlineGame` (0xA1ABF8). When no game object exists, it returns false (offline). `SingleplayerGame.IsOnlineGame` (0xD13AD4) returns false. So routing is offline, and the "online handler wired by mistake" theory is ruled out.
- Working theory: the ground loot seen visually is map props that are not registered in the pickup list, so tapping them does nothing. To confirm this on the tablet, the pickup list needs to be filled and checked.
- Mimic-online plan (agreed): feed the same creation path (`MapMsgid2PickUp` and the level filler) locally, the way the server would, instead of replacing features one by one.

## 8. Game data in the OBB (1.0.4)

- The OBB (`main.2017101020.com.dts.freefire.obb`, inside the xapk) is a zip of 2431 Unity asset bundles. UnityPy opens all of them.
- Item data (CSV text assets):
  - `ItemTable`: id, name key, type, stack, pickup prefab key. Weapons are IDs 1–8 (1 Knife, 2 M4A1, 3 USP, 4 AWM, 5 M1014, 6 AK, 7 UMP, 8 Vector). Medkits 101–103, ammo 201–205 (201 rifle, 202 handgun, 203 sniper, 204 shotgun, 205 SMG), armor 301–306, helmets, bags, attachments.
  - `WeaponTable`: per-weapon clip size, starting clip count, ammo ID.
- Pickup prefabs: `PickUp_AK47`, `PickUp_AWM`, `PickUp_UMP`, `PickUp_M4A1_3P`, `PickUp_VECTOR`, and so on.
- Map data: level bundles (e.g. `level2`) contain `spawnpoint1..4` and `Loot` objects. Not yet linked to the singleplayer map.
- Pickup test build (`Alpha-1.0.4-pickup-test.apk`): `OnGameSetup`'s single `AddPickup(0,0)` (0xD14008) is replaced by a BL to a stub at 0xED19C8. The stub calls `AddPickup(pos, id, count)` for 14 real items in a 12-unit ring around the spawn point.

## 9. Pickup tap fix (1.0.4, static + built)
- `UIHudPickupListItemController.OnBtnItemActionClick` (0xEC04C8) tail-calls `InventoryManager.DoActionPickupItem` (0xA1EE00) at 0xEC05E4.
- `DoActionPickupItem` branches on `GameFacade.IsOnlineGame`. Online sends `C2S_RUDP_PickUpInventory_Req`. The offline branch (0xA1F150) only plays a sound and dispatches event 0x2F. It never adds the item, which is why taps did nothing offline.
- `DoActionPickupItemOffline` (0xA1EC08) does the real add (`InstantiateItem` 0xA1E42C, `AddToInventory` 0xA1E6EC). `Player.InitProperties` already calls it offline as `(inv, 0, dataId, count)`.
- Build `Alpha-1.0.4-pickup-tap.apk` (spec `alpha104_pickup_tap.json`): 0xEC05E4 becomes `b 0xED1B28`. The stub at 0xED1B28 (in the dead Play-handler body, right after the pickup stub) does `bl DoActionPickupItemOffline(inv, 0, PickUp+0xC, PickUp+0x10)`. Bytes verified in the published APK.
- Not yet checked: weapon take/swap (`AddToInventory` may not swap a held weapon), ammo finiteness, safe zone, bots.
