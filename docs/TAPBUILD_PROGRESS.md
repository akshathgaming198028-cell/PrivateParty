# Tap Build Progress (1.7.16, offline)

Living checkpoint file. Update it at every checkpoint so work can be picked up without wasting time.

## Goal
Offline play for 1.7.16: guest login, lobby, bots, full match. Private, personal use only.

## Setup
- Base: TapGame release on this repo: `1.7.16.apk` (~39 MB) and `The.obb` (~195 MB). OBB stays separate (pasted after install).
- Test device: Xiaomi Pad 6. Builds come from the GitHub release link. No PC, no Termux.
- Build output: `1.7.16-srv-test.apk` on the TapGame release (overwritten each run).

## Pipeline (confirmed)
- Push to `main` triggers `srv-build` (`.github/workflows/localurl-build.yml`). Each run publishes to the release within about 2 minutes. If a run does not publish, push a small change to `tools/srv_1716.py` to re-trigger.
- Steps: `apply_localurl.py` (server URL redirect) -> `apply_no_version_check.py` -> `apply_matchmaker.py` (port 8088, host 127.0.0.1) -> manifest edit (SrvBootProvider, exported=true) -> `build_srv.py` (Chaquopy runtime, classes2/3.dex, localConfig.json, libs from the Alpha-1.0.4 hybrid in release tag `work`) -> sign with `tools/ci-debug.keystore.b64` (fixed key, SHA-256 `0b81ec07...`, installs update in place).
- Check a published build with curl on the direct download URL when the GitHub API is rate-limited.

## Status (2026-12-25 05:30 UTC)
- Game boots, loads, reaches the main menu.
- In-app HTTP server answers login and all the game's HTTP endpoints with the right reply shapes. Gold and gems show 9999.
- Matchmaker stage BUILT and published (tester result pending): UNet matchmaker points at `127.0.0.1:8088` over HTTP; `/json/reply` answers CreateMatch and JoinMatch (both return `127.0.0.1:10010`), ListMatches (empty), DropConnection.
- NOT working yet: Group, Play, full match. The next failure is expected to be the connection to the game server at `127.0.0.1:10010`, which is not built yet.

## Game server protocol (decode in progress)
- Match messages are UDP messages (`UDPClientMessageBase`, `USER_MESSAGE_ID_START = 100`), serialized with `BinaryWriter`.
- Each message starts with a `ushort Size` field, then the fields. Strings are written with `WriteString` and read with `ReadString`. Reads track size with `ref ushort readsize`.
- `C2S_RUDP_JoinMatch_Req`: `Size`, `UserID` (ulong), `RoomID` (ulong), `MatchType` (byte), `ServiceRoomID` (ulong), `Token` (string). Methods: `Serialize`, `UnSerialize`.
- `S2C_RUDP_JoinMatch_Res`: `Size`, `Reason` (MatchUDPMessageErrorCode), `RoomID` (ulong), `MatchTime` (int), `MatchMode` (byte).
- Also seen: `S2C_RUDP_PlayerJoin_Res`, `S2C_RUDP_BattleStart_Res`, `S2C_RUDP_SyncSceneInfo_Res`, `S2C_RUDP_MatchEnd_Res`.
- Still to decode: the message ID for each type (dispatch table), the packet header and the reliable-UDP layer (`RUDP`) handshake, and what the client does with `Reason`.
- `RobotClient` (`0xD...`, class in the dump) is the built-in stress-test client that connects to `GameServerAddr`. It is a useful reference for the connect sequence.

## Still missing
- Game server on `127.0.0.1:10010`: packet header, message IDs, reliable layer, join reply, then the first state messages.
- Store, backpack, clothes, collection, male/female selection, name creation.
- Item tables are encrypted asset bundles. The password comes from `AssetBundleManager.set_BundleEncryptionKey` (caller `0x875FB4`, passes `DynamicAssetLoader+0x20`). The serialized value is empty, so the runtime source is still unknown.

## Play / Group decode (confirmed from the 1.7.16 dump, strings and disassembly)
- Matchmaking is Unity's UNet matchmaker. The client sends `POST /json/reply` with a JSON body: `requestType` (CreateMatch, ListMatches, JoinMatch, DropConnection), `name`, `size`, `publicClientAddress`, `privateClientAddress`, `eloScoreForMatch`, `advertise`, `password`, `matchAttributes`. Replies carry `success`, `extendedInfo`, `networkId`, `address`, `port`, `domain`, `accessTokenString`, `nodeId`, `usingRelay`, and `matches`.
- `NetworkManager.ctor` (`0x47EADC`) sets `m_MatchPort = 443` at `movw r0,#0x1bb` (`0x47EC18`), now `movw r0,#0x1F98` (8088). `StartMatchMaker` (`0x48F780`) uses https = (port == 443), so it is now false.
- `StartMatchMaker` loads `m_MatchHost` at `0x48F864` (`ldr r1,[r4,#0x68]`), now a `bl` to stub2 at `0x123FEC0`, which returns `"127.0.0.1"` via `il2cpp_string_new` (`0xF635D4`).

## Confirmed facts (code addresses in 1.7.16)
- Server URL redirect: call site `0xE4C060`, stub `0x123FE88` (zero padding). The stub must preserve `r0` and `r5`.
- "Download Failed" dialog: `UILauncher<CheckVersion>m__0`, error path. Cleared by `NoVersionCheck` (`ResHotUpdaterContext +0x34`, `mov r1,#1` at `0x92C5C4`), the same flag Alpha uses (`skipVersionCheck`).
- Local config loader: `GameConfig.ReadUrlFromLocalConfig` (`0xE5232C`). It reads only `serverUrl` and `CDNAddr`.
- Name creation: `UILoginController.ShowIfFirstLogin` checks byte `[obj+0x104]`. Writer not traced yet.

## Mistakes not to repeat
- Guessing patches without decoding first. Skip flags, forced callback results, and download-start skips all failed.
- Exact-match grep (`grep -cx`) missed the local config string. Use substring search.
- YAML: no `: ` inside a workflow step name. It silently broke the whole workflow.
- Patch stubs that clobber a register the next instruction uses (`r0` in SelectServer). Also check the stack alignment: save an even number of registers.
- Python `start()` arity: the boot provider passes an argument, so accept `*args`.
- Claiming a feature works from a log that doesn't show it. Ask the tester to confirm the screen, and check the log for the matching request first.
- Push order: when several files change, push the workflow first and the server file last, so the final build has everything.
- Do not merge the APK. Alpha works unmerged.
- One change set per build. Validate locally first (disassemble patched bytes, run the server against sample requests).

## Next steps
1. Tester: press Play once on the new build and send the logcat plus `srv1716.log`. Expected: matchmaker requests logged, then a connection attempt to `127.0.0.1:10010`.
2. Decode the message ID table and the packet header and reliable-UDP handshake (start from `NetworkMessageDispatcher` and `RobotClient`).
3. Build the local game server on `10010` for the join handshake, then iterate to a full match.
4. Trace the runtime source of the bundle encryption password, then decrypt the item tables.
5. Generate store, backpack, clothes, and collection replies from the tables.
6. Trace the name-creation flag so the first-login name screen appears.

## Changelog
- 2026-12-25: schema-driven server live. Tabs get reply shapes; gold and gems show 9999.
- 2026-12-25 (corrected): Group, Play, and full match are NOT working (tester report). The earlier offline-match note was wrong.
- 2026-12-25: Matchmaker stage built and published (port 8088, host 127.0.0.1, `/json/reply` answers). Awaiting tester result.
- 2026-12-25: Game server join messages decoded (layouts, serialization). Message IDs and packet header still to decode.
