# Tap Build plan (1.7.16)

Base: TapGame release, `1.7.16.apk` + `The.obb`. OBB stays separate.
Goal: offline, guest login, lobby, bots, full match. Private, no redistribution.

## What we know

- Engine: Unity 5.6.3f1, IL2CPP, armeabi-v7a.
- Offline button: `UILoginController.OnBtnLoginOfflineClick` at RVA `0x94AC90`. It builds a device ID (MD5 path), same idea as Smokey-Alpha.
- Guest: `UILoginController.LoginGuest` at RVA `0x94BDFC`.
- Server URL: `SelectServer` at RVA `0xE4C000` copies the URL from the region config (`ServerSettingsData.serverUrl`). That config lives in the OBB, encrypted, so we don't edit it.
- Alpha 1.0.4 hybrid: Python server (`alpha_srv.py`) on `127.0.0.1:8088` for HTTP login, TCP `9006` for lobby, UDP `10010` for match and bots. It was written for 1.0.4 packets.
- Protocol drift: `HTTP_LoginRes` in 1.7.16 adds `region` before `nickname`. `TCP_MatchMakingRes` is not in 1.7.16, so matchmaking needs rebuilding, not porting.

## Stages (one change set per build)

1. **Login reachable.** Redirect the client to `127.0.0.1:8088` (done as `1.7.16-localurl` build, untested). Local HTTP answers the login. Pass when the offline button gets past the login screen.
2. **Startup checks.** Find out if version or CDN checks block the lobby. Patch only what blocks.
3. **Lobby.** Rebuild the TCP lobby against the 1.7.16 dump. Pass when the lobby screen shows.
4. **Match and bots.** Rebuild UDP match and bot spawn. Pass when a full match runs with bots.

## Verification before every build

- Static: disassemble each patch and confirm the bytes, call targets and branch range.
- Compare the message layouts against the 1.7.16 dump before writing any server code.
- No build without a written expected result for the test.

## Test report (from the device)

- Screen reached (login, lobby, match).
- Any error text on screen.
- Time to fail, if it fails.

## Open questions

- Does 1.7.16 do version or CDN checks before login?
- Which login reply fields does the client actually require?
