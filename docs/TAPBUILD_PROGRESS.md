# Tap Build Progress (1.7.16, offline)

Living checkpoint file. Update it at every checkpoint so work can be picked up without wasting time.

## Goal
Offline play for 1.7.16: guest login, lobby, bots, full match. Private, personal use only.

## Setup
- Base: TapGame release on this repo: `1.7.16.apk` (~39 MB) and `The.obb` (~195 MB). OBB stays separate (pasted after install).
- Test device: Xiaomi Pad 6. Builds come from the GitHub release link. No PC, no Termux.
- Build output: `1.7.16-srv-test.apk` on the TapGame release (overwritten each run).

## Pipeline (confirmed)
- Push to `main` triggers `srv-build` (`.github/workflows/localurl-build.yml`). Each run publishes within about 2 minutes. If a run does not publish, push a small change to `tools/srv_1716.py`.
- Steps: `apply_localurl.py` (server URL redirect) -> `apply_no_version_check.py` -> `apply_matchmaker.py` -> manifest (SrvBootProvider, exported=true) -> `build_srv.py` (Chaquopy runtime, classes2/3.dex, localConfig.json, libs from the Alpha-1.0.4 hybrid, release tag `work`) -> sign with `tools/ci-debug.keystore.b64` (fixed key, SHA-256 `0b81ec07...`, installs update in place).

## Status (2026-12-26)
- Boots, loads, main menu. Login and HTTP endpoints answered with reply shapes. Gold and gems 9999.
- Group: CREATE answered; the group UI accepts it. A later re-login dialog appears when the lobby drops.
- Lobby: TCP 10020 handshake works (init confirmed, heartbeat answered).
- Play: START answered with a match-found notification (cmd 5) after a 6 s delay. The client does not cancel, but waits, then shows "Error occurred during matchmaking". No UDP packet reaches 10010. No HTTP request reaches 8088 after the notification.

## ROOT CAUSE of the match failure (decoded)
- The match client is `MatchGameClient : NetworkClient`, i.e. Unity's networking transport (LLAPI / UNet), not the custom UDP path decoded earlier.
- `NetworkManager.StartClient(MatchInfo)` -> `NetworkClient.Connect(matchInfo)` connects to `matchInfo.address:port`. The server must then accept the LLAPI connection and send a scene-change message (`NetworkManager.ClientChangeScene`) that loads the match scene.
- The match scene (`MultiplePlayerGame.OnAwake`) creates `MatchGameClient`. The three entry points (SG button, MG button, match-found handler) all require that object to exist before they act. Without it they return, or take the error path.
- So the match server on 10010 has to speak Unity's LLAPI wire protocol (connection handshake, then the scene-change message). That protocol lives in native `libunity.so`.
- The UDP diagnostic listener and the RUDP header/CRC decode are still useful for game-level messages after the connection, but they are not the first step.

## Confirmed facts (code addresses in 1.7.16)
- Server URL redirect: call site `0xE4C060`, stub `0x123FE88`. The stub must preserve `r0` and `r5`.
- "Download Failed" dialog: `UILauncher<CheckVersion>m__0`. Cleared by `NoVersionCheck` (`ResHotUpdaterContext +0x34`, `mov r1,#1` at `0x92C5C4`).
- `IsUnauthorized` (`0xD13584`) is true only for HTTP 401. Our server never sends 401.
- Lobby address: login reply `notification_channel` (`res+0x40`) is parsed by `ConnectToLobbyService` (`0xA1EDD4`) with `NetworkUtils.ParseUrlAddrAndPort`. Fixed with `127.0.0.1:10020`.
- Match-found handler: `OnMsgMatchMakingSussNtf` (`0xA1A650`). Its check on `[singleton+0x50]` (`0xA1A884`) gates the shared connect routine `0x579DD0`. The same gate is in the single-game and match-game buttons.
- Match-found data class `TCP_MatchmakingSussNtfData {server_addr, secret, match_id, prepare_token}` matches our JSON exactly.
- TCP packet: cmd(1), region(1), length(4, big-endian), data. Matchmaking request: `TCP_ReqHolder {cmd, data}`.
- UDP reliable header: msgkey(1)=108, crc7(1), sendopt(1), cmd(2), seq(2), order(2), flags(1), length(2). CRC7 table at metadata offset 2932754 (256 bytes). CRC = table[((crc<<1)^v)&0xFF] over sendopt, cmd, seq, order, flags, length, payload. Not yet confirmed against real client packets.
- Offline button does not set `GameFacade.OfflineMode` (static at `GameFacade+0x18`). Offline is not a simple switch.
- Asset bundles are all plain UnityFS containers. Encryption is inside the text assets, not the bundle container.

## Mistakes not to repeat
- Building before the trace is finished. Several builds went to guesses (skip flags, forced callbacks, delays, address changes).
- Assuming the transport from the first symptom. The match client is LLAPI, not the UDP path decoded first.
- Exact-match grep misses concatenated strings. Use substring search.
- YAML: no `: ` inside a workflow step name.
- Stub patches must preserve every register the next instruction uses, and save an even number of registers.
- Python `start()` must accept `*args`.
- Push order: workflow first, server file last.

## Next steps
1. Decode the LLAPI handshake the match client expects. Start from `NetworkClient.Connect` and `NetworkTransport` calls in `libunity.so`, and from the connect messages Unity sends.
2. Decide how the server answers: a native LLAPI server on 10010, or a client-side change that skips the transport for the match (larger patch).
3. After the handshake, send the scene-change message to load `MultiplePlayerGame`, then the game-level messages (battle start, bots, match).
4. Config tables (encrypted) for items, store, characters, rewards, collection.

## Changelog
- 2026-12-25: schema-driven server live. Tabs get reply shapes; gold and gems 9999.
- 2026-12-25: Lobby handshake and group create working. Matchmaking reaches match-found; no connection.
- 2026-12-26: Root cause of the match failure: the match connection is Unity LLAPI (`MatchGameClient : NetworkClient`). Next: LLAPI handshake decode. No build until the handshake is known.
