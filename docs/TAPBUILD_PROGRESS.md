# Tap Build Progress (1.7.16, offline)

Living checkpoint file. Update it at every checkpoint so work can be picked up without wasting time.

## Goal
Offline play for 1.7.16: guest login, lobby, bots, full match. Private, personal use only.

## Setup
- Base: TapGame release on this repo: `1.7.16.apk` (~39 MB) and `The.obb` (~195 MB). OBB stays separate (pasted after install).
- Test device: Xiaomi Pad 6. Builds come from the GitHub release link. No PC, no Termux.
- Build output: `1.7.16-srv-test.apk` on the TapGame release (overwritten each run).

## Pipeline (confirmed)
- Push to `main` triggers `srv-build` (`.github/workflows/localurl-build.yml`). Each run publishes within about 2 minutes. If a run does not publish, push a small change to `tools/srv_1716.py` to re-trigger.
- Steps: `apply_localurl.py` (server URL redirect) -> `apply_no_version_check.py` -> `apply_matchmaker.py` (port 8088, host 127.0.0.1) -> manifest edit (SrvBootProvider, exported=true) -> `build_srv.py` (Chaquopy runtime, classes2/3.dex, localConfig.json, libs from the Alpha-1.0.4 hybrid in release tag `work`) -> sign with `tools/ci-debug.keystore.b64` (fixed key, SHA-256 `0b81ec07...`, installs update in place).
- Check a published build with curl on the direct download URL when the GitHub API is rate-limited.

## Status (2026-12-25)
- Game boots, loads, reaches the main menu.
- HTTP server answers login and the game's HTTP endpoints with the right shapes. Gold and gems show 9999.
- Tester log (11:10): Play sends Login again, then the same four requests (friend requests, announcements, CBT gifts, attendance), then the dialog "Error occurred when connecting to server, please re-login". No matchmaker request ever arrives.
- Matchmaker stage built and published (port 8088, host 127.0.0.1, `/json/reply`). It is not reached yet, because the failure comes before matchmaking.

## ROOT CAUSE of the re-login dialog (decoded, not yet fixed)
- The dialog text is `TXT_ERR_IN_NETWORK`, shown by `UICOWBaseScene.ShowNetworkErrorMessageBox`, which is called only from `ServiceConnectionManager.SendMessageToLobby`. So the re-login is a LOBBY (TCP) failure, not an HTTP failure.
- After a successful login, `UIModelLogin.ProcessLoginRes` (`0xAEB908`) tail-calls `ServiceConnectionManager.ConnectToLobbyService(url)` (`0xA1EDD4`), with `url = res + 0x40`. In the login reply layout, offset `0x40` is `notification_channel`.
- Our login reply sends `notification_channel = ""`. `ConnectToLobbyService` calls `NetworkUtils.ParseUrlAddrAndPort` (`0xD1D0E8`, which uses `String.Split` and `Int32.TryParse`). An empty string fails the parse, so the error path runs and shows the dialog.
- Fix (step 1): set `notification_channel` to `127.0.0.1:10020` in the Login override. Then the client parses the address and connects over TCP.
- Step 2 (needed after step 1): a TCP lobby server on `127.0.0.1:10020`. The client connects with `ServiceConnectionHandler.Connect` and sends a token from `HttpManager.GetToken`. The server must confirm the connection, or `OnServerConfirmed` never runs.

## TCP lobby protocol (decoded so far)
- Framing (`TCPMsgPacket`): `Cmd` (1 byte), `Region` (1 byte), `Length` (int32), `Data` (`Length` bytes). `TCPMESSAGE_HEADER_SIZE = 5` in the constants; the exact Serialize field order still needs one check.
- Reserved commands (`TCPMessageIDReserved`): `TCP_INIT = 1`, `TCP_HEARTBEAT = 2`, `TCP_USER = 3`.
- User commands (`ServiceMessageTypeTCP`): MatchMaking 3, MatchStats 4, Group 5, FriendRequest 6, FriendConfirm 7, Inventory 8, Backpack 9.
- `ServiceClient` runs the receive loop (`HandleRecvPacket`). `TCPSession` runs the keep-alive thread (heartbeat) and `OnServerConfirmed` handles the confirmation.

## Still missing
- Step 1 (login reply `notification_channel`) and step 2 (TCP lobby server: init confirm, heartbeat, then group and matchmaking replies).
- Store, backpack, clothes, collection, male/female selection, name creation.
- Item tables are encrypted asset bundles. The password comes from `AssetBundleManager.set_BundleEncryptionKey` (caller `0x875FB4`, passes `DynamicAssetLoader+0x20`). The serialized value is empty, so the runtime source is still unknown.
- Announcement text, events, and player name also come from the config tables, so they stay empty until those are decrypted.

## Play / Group decode (HTTP side, confirmed)
- Matchmaking is Unity's UNet matchmaker: `POST /json/reply` with `requestType` (CreateMatch, ListMatches, JoinMatch, DropConnection). Replies carry `success`, `extendedInfo`, `networkId`, `address`, `port`, `domain`, `accessTokenString`, `nodeId`, `usingRelay`, `matches`.
- `NetworkManager.ctor` (`0x47EADC`) sets port 443 at `0x47EC18` (now 8088). `StartMatchMaker` (`0x48F780`) loads the host at `0x48F864` (now a stub returning `127.0.0.1`).
- Game server join messages (after the match address is returned): `C2S_RUDP_JoinMatch_Req` (`Size`, `UserID`, `RoomID`, `MatchType`, `ServiceRoomID`, `Token`) and `S2C_RUDP_JoinMatch_Res` (`Size`, `Reason`, `RoomID`, `MatchTime`, `MatchMode`). The UDP packet header and message IDs are not decoded yet.

## Confirmed facts (code addresses in 1.7.16)
- Server URL redirect: call site `0xE4C060`, stub `0x123FE88`. The stub must preserve `r0` and `r5`.
- "Download Failed" dialog: `UILauncher<CheckVersion>m__0`, error path. Cleared by `NoVersionCheck` (`ResHotUpdaterContext +0x34`, `mov r1,#1` at `0x92C5C4`), the same flag Alpha uses.
- `IsUnauthorized` (`0xD13584`) is true only for HTTP 401 (`0x191`). Our server never sends 401, so the re-login is NOT from that path.
- Local config loader: `GameConfig.ReadUrlFromLocalConfig` (`0xE5232C`). It reads only `serverUrl` and `CDNAddr`.
- Name creation: `UILoginController.ShowIfFirstLogin` checks byte `[obj+0x104]`. Writer not traced yet.

## Mistakes not to repeat
- Guessing patches without decoding first. Skip flags, forced callback results, and download-start skips all failed. The re-login root cause was found from the dialog's text key, then its callers.
- Exact-match grep (`grep -cx`) missed the local config string. Use substring search.
- YAML: no `: ` inside a workflow step name. It silently broke the whole workflow.
- Patch stubs that clobber a register the next instruction uses. Save an even number of registers for stack alignment.
- Python `start()` arity: the boot provider passes an argument, so accept `*args`.
- Claiming a feature works from a log that doesn't show it.
- Push order: workflow first, server file last, so the final build has everything.
- Do not merge the APK. Alpha works unmerged.
- One change set per build. Validate locally first.

## Next steps
1. Step 1: add `notification_channel = "127.0.0.1:10020"` to the Login override. Check locally that the string parses (`Split` then `TryParse`).
2. Step 2: TCP lobby server on 10020 with the framing above. Confirm the init and heartbeat, then answer group and matchmaking messages with success replies.
3. Decode the UDP game-server packet header and message IDs for the match join.
4. Trace the runtime source of the bundle encryption password, then decrypt the config tables.
5. Trace the name-creation flag.
6. Build once, after local checks.

## Changelog
- 2026-12-25: schema-driven server live. Tabs get reply shapes; gold and gems show 9999.
- 2026-12-25 (corrected): Group, Play, and full match are NOT working (tester report).
- 2026-12-25: Matchmaker stage built and published (port 8088, host 127.0.0.1).
- 2026-12-25: Root cause of the re-login dialog found: empty `notification_channel` in the login reply breaks the lobby address parse. TCP framing decoded.
