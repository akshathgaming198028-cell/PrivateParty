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
- Group, Play, lobby, matchmaking, full match (needs a lobby and match path; see decode notes below).
- Store, backpack, clothes, collection, male/female selection, name creation.
- Item tables are encrypted asset bundles. The password comes from `AssetBundleManager.set_BundleEncryptionKey` (caller `0x875FB4`, passes `DynamicAssetLoader+0x20`). The serialized value is empty, so the runtime source is still unknown.

## Confirmed facts (code addresses in 1.7.16)
- Server URL redirect: call site `0xE4C060`, stub `0x123FE88` (zero padding). The stub must preserve `r0` and `r5`.
- "Download Failed" dialog: `UILauncherController.<CheckVersion>m__0`, error path. Cleared by `NoVersionCheck` (`ResHotUpdaterContext +0x34`, `mov r1,#1` at `0x92C5C4`), the same flag Alpha uses (`skipVersionCheck`).
- Local config loader: `GameConfig.ReadUrlFromLocalConfig` (`0xE5232C`). It reads only `serverUrl` and `CDNAddr`.
- Name creation: `UILoginController.ShowIfFirstLogin` checks byte `[obj+0x104]`. Writer not traced yet.
- Match path clues: `UIModelMatch.StartMatch` (`0xAEFB50`), `message.C2S_RUDP_JoinMatch_Req` (reliable UDP join request), and `GameFacade` holds `GameServerAddr`, `GameServerPort`, `GameServerMatchID`, `GameServerToken`, `GameServerSecretKey`.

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
1. Decode the group and play flow: `UIModelMatch.StartMatch` -> matchmaking -> join. Identify the server address and protocol it expects.
2. Decide between serving the match locally (UDP RUDP, like the Alpha lobby server) and an offline path in the client.
3. Trace the runtime source of the bundle encryption password, then decrypt the item tables.
4. Generate store, backpack, clothes, and collection replies from the tables.
5. Trace the name-creation flag so the first-login name screen appears.
6. Build once, after local checks.

## Changelog
- 2026-12-25: schema-driven server live. Tabs get reply shapes; gold and gems show 9999.
- 2026-12-25 (corrected): Group, Play, and full match are NOT working (tester report). The earlier offline-match note was wrong.
