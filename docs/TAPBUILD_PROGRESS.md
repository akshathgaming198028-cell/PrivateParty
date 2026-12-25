# Tap Build Progress (1.7.16, offline)

Living checkpoint file. Update it at every checkpoint so work can be picked up without wasting time.

## Goal
Offline play for 1.7.16: guest login, lobby, bots, full match. Private, personal use only.

## Setup
- Base: TapGame release on this repo: `1.7.16.apk` (~39 MB) and `The.obb` (~195 MB). OBB stays separate (pasted after install).
- Test device: Xiaomi Pad 6. Builds come from the GitHub release link. No PC, no Termux.
- Build output: `1.7.16-srv-test.apk` on the TapGame release (overwritten each run).

## Pipeline (confirmed)
- Push to `main` triggers `srv-build` (`.github/workflows/localurl-build.yml`).
- Steps: `tools/apply_localurl.py` (server URL redirect) -> `tools/apply_no_version_check.py` -> manifest edit (SrvBootProvider, exported=true) -> `tools/build_srv.py` (Chaquopy runtime, classes2/3.dex, localConfig.json, libs from the Alpha-1.0.4 hybrid in release tag `work`) -> sign with `tools/ci-debug.keystore.b64` (fixed key, SHA-256 `0b81ec07...`, installs update in place).
- Check a published build with curl on the direct download URL when the GitHub API is rate-limited.

## Status (corrected 2026-12-25)
- Game boots, loads, reaches the main menu.
- Login answered by the in-app HTTP server (`tools/srv_1716.py`).
- Tabs get reply shapes (every endpoint returns its shape, generated from the 1.7.16 HTTP_*Res classes). Gold and gems show 9999 (login override).
- NOT working: Group, Play, and full match. The tester confirmed Group and Play fail, so the offline full match is not working either. An earlier note saying it worked was a misreading and is withdrawn.
- Current build has HTTP only. No TCP lobby server and no UDP match server.

## Still missing
- Group, Play, lobby, matchmaking, full match (see the play decode below).
- Store, backpack, clothes, collection, male/female selection, name creation.
- Item tables are encrypted asset bundles. The password comes from `AssetBundleManager.set_BundleEncryptionKey` (caller `0x875FB4`, passes `DynamicAssetLoader+0x20`). The serialized value is empty, so the runtime source is still unknown.

## Play / Group decode (confirmed from the 1.7.16 dump, strings and disassembly)
- Matchmaking is Unity's UNet matchmaker. The client sends `POST /json/reply` (a JSON body with the request type: CreateMatch, ListMatches, JoinMatch, DropConnection). Responses carry `success`, `extendedInfo`, and match fields: `address`, `port`, `domain`, `networkId`, `accessTokenString`, `nodeId`, `usingRelay`.
- Matchmaker host is set in `NetworkManager.ctor` (`0x47EADC`): `m_MatchPort = 443` at `movw r0,#0x1bb` (`0x47EC18`), and `m_MatchHost` is the constant `mm.unet.unity3d.com`.
- `NetworkManager.StartMatchMaker` (`0x48F780`) calls `SetMatchHost(m_MatchHost, m_MatchPort, https)`, where https = (port == 443). It reads the port at `0x48F85C` and compares with `movw r0,#0x1bb` at `0x48F860`.
- Plan (not built yet): change the default port to 8088 (so https becomes false, plain HTTP to our server), and swap the host to `127.0.0.1` with an il2cpp string stub at `0x48F864` (same method as the URL redirect stub; the stub must preserve `r0`, `r2`, `r3`).
- After a join, the client connects to `address:port` over Unity's transport, and then runs the game's own protocol (`C2S_RUDP_*`, e.g. `C2S_RUDP_JoinMatch_Req`). A local game server for that is not built yet. This is the largest remaining piece.

## Confirmed facts (code addresses in 1.7.16)
- Server URL redirect: call site `0xE4C060`, stub `0x123FE88` (zero padding). The stub must preserve `r0` and `r5`.
- "Download Failed" dialog: `UILauncher<CheckVersion>m__0`, error path. Cleared by `NoVersionCheck` (`ResHotUpdaterContext +0x34`, `mov r1,#1` at `0x92C5C4`), the same flag Alpha uses (`skipVersionCheck`).
- Local config loader: `GameConfig.ReadUrlFromLocalConfig` (`0xE5232C`). It reads only `serverUrl` and `CDNAddr`.
- Name creation: `UILoginController.ShowIfFirstLogin` checks byte `[obj+0x104]`. Writer not traced yet.

## Mistakes not to repeat
- Guessing patches without decoding first. Skip flags, forced callback results, and download-start skips all failed.
- Exact-match grep (`grep -cx`) missed the local config string. Use substring search.
- YAML: no `: ` inside a workflow step name. It silently broke the whole workflow.
- Patch stubs that clobber a register the next instruction uses (`r0` in SelectServer).
- Python `start()` arity: the boot provider passes an argument, so accept `*args`.
- Claiming a feature works from a log that doesn't show it. Ask the tester to confirm the screen, and check the log for the matching request first.
- Do not merge the APK. Alpha works unmerged.
- One change set per build. Validate locally first (disassemble patched bytes, parse YAML, run the server against sample requests).

## Next steps
1. Matchmaker stage: patch the port and host (plan above), and answer `POST /json/reply` for CreateMatch, ListMatches, JoinMatch with a local address.
2. Get a logcat from one press of Play to confirm the matchmaker request and what the game does next.
3. Game server stage: decode the `C2S_RUDP_*` join and first messages enough to run a local match.
4. Trace the runtime source of the bundle encryption password, then decrypt the item tables.
5. Generate store, backpack, clothes, and collection replies from the tables.
6. Trace the name-creation flag so the first-login name screen appears.
7. Build once, after local checks.

## Changelog
- 2026-12-25: schema-driven server live. Tabs get reply shapes; gold and gems show 9999.
- 2026-12-25 (corrected): Group, Play, and full match are NOT working (tester report). The earlier offline-match note was wrong.
- 2026-12-25: Play decode: Unity UNet matchmaker is the blocker. Matchmaker host/port/https route identified from disassembly (not built yet).
