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

## Status
- Game boots, loads, reaches the main menu.
- Login answered by the in-app server (`tools/srv_1716.py`).
- Gold and gems show 9999 (login override).
- Full offline match reported working by the tester.
- Tabs fixed structurally: every endpoint returns its reply shape (generated from the 1.7.16 HTTP_*Res classes).

## Still missing
- Store, backpack, clothes, collection, male/female selection, name creation.
- Lobby and matchmaking through a server: this build has HTTP only (no TCP lobby or UDP match server). Status of group/play flow still to be confirmed from logs.
- Item tables are encrypted asset bundles. The password comes from `AssetBundleManager.set_BundleEncryptionKey` (caller `0x875FB4`, passes `DynamicAssetLoader+0x20`). The serialized value is empty, so the runtime source is still unknown.

## Confirmed facts (code addresses in 1.7.16)
- Server URL redirect: call site `0xE4C060`, stub `0x123FE88` (zero padding). The stub must preserve `r0` and `r5`.
- "Download Failed" dialog: `UILauncherController.<CheckVersion>m__0`, error path. Cleared by `NoVersionCheck` (`ResHotUpdaterContext +0x34`, `mov r1,#1` at `0x92C5C4`), the same flag Alpha uses (`skipVersionCheck`).
- Local config loader: `GameConfig.ReadUrlFromLocalConfig` (`0xE5232C`). It reads only `serverUrl` and `CDNAddr`.
- Name creation: `UILoginController.ShowIfFirstLogin` checks byte `[obj+0x104]`. Writer not traced yet.

## Mistakes not to repeat
- Guessing patches without decoding first. Skip flags, forced callback results, and download-start skips all failed.
- Exact-match grep (`grep -cx`) missed the local config string. Use substring search.
- YAML: no `: ` inside a workflow step name. It silently broke the whole workflow.
- Patch stubs that clobber a register the next instruction uses (`r0` in SelectServer).
- Python `start()` arity: the boot provider passes an argument, so accept `*args`.
- Do not merge the APK. Alpha works unmerged.
- One change set per build. Validate locally first (disassemble patched bytes, parse YAML, run the server against sample requests).

## Next steps
1. Trace the runtime source of the bundle encryption password.
2. Decrypt the item tables offline and confirm the item IDs.
3. Generate store, backpack, clothes, and collection replies from them.
4. Trace the name-creation flag so the first-login name screen appears.
5. Confirm matchmaking and lobby behaviour from logs before deciding whether a lobby server is needed.
6. Build once, after local checks.

## Changelog
- 2026-12-25: schema-driven server live (every endpoint returns its shape). Tester confirmed 9999 gold/gems and offline full match.
