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
