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

## Play / Group decode (confirmed from the 1.7.16 dump and strings)
- Matchmaking is Unity's UNet matchmaker (`UnityEngine.Networking.Match`): `CreateMatchRequest`, `JoinMatchRequest`, `ListMatchRequest`, `NetworkManager.StartMatchMaker`. Unity retired that service (`mm.unet.unity3d.com`, `staging-mm.unet.unity3d.com`), so Play and Group fail there.
- The UI has a matchmaker choice: "Local / Internet / Staging" (`Change MM server`). A local matchmaker is possible if the base address is pointed at our server.
- Match responses carry: `address`, `port`, `domain`, `networkId`, `accessTokenString`, `nodeId`, `usingRelay`. So a local matchmaker can return `127.0.0.1` plus a port for the local game server.
- After joining, the game speaks its own protocol (`C2S_RUDP_*`, e.g. `C2S_RUDP_JoinMatch_Req`, `C2S_RUDP_StartFire_Req`). That layer is the big part and needs its own decode. `GameFacade` holds `GameServerAddr`, `GameServerPort`, `GameServerMatchID`, `GameServerToken`, `GameServerSecretKey`.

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
1. Find where the matchmaker base address is set (the "Local / Internet / Staging" choice) and what the Local value is.
2. Get a logcat from pressing Play once, to see which matchmaker URL and request the game sends.
3. Serve the matchmaker answers from the local HTTP server (create, list, join) with a local address.
4. Decode the `C2S_RUDP` game protocol enough to run a local game server for a full match.
5. Trace the runtime source of the bundle encryption password, then decrypt the item tables.
6. Generate store, backpack, clothes, and collection replies from the tables.
7. Trace the name-creation flag so the first-login name screen appears.
8. Build once, after local checks.

## Changelog
- 2026-12-25: schema-driven server live. Tabs get reply shapes; gold and gems show 9999.
- 2026-12-25 (corrected): Group, Play, and full match are NOT working (tester report). The earlier offline-match note was wrong.
- 2026-12-25: Play decode: Unity UNet matchmaker is the blocker; local matchmaker route identified (not built yet).
