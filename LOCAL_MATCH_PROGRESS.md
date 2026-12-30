# PrivateParty 1.39 — Local Match Progress

Last updated: 2026-12-30
Branch: `feature/legendary-139-aux-tcp`

## Objective

Restore the private offline 1.39 client flow using the integrated local server and captured local match data. Current blocker is earlier than matchmaking: guest login never reaches the local guest-token grant/inspect handlers because the client login host is not correctly redirected.

## Current device symptom (run #170 candidate)

User installed artifact `legendary-barbosa-139-match-replay-candidate.zip`, APK `Barbosa139-match-replay-candidate.apk`.

- App launches.
- Guest login screen shows Start.
- Tapping Start reports: `Error occurred when connecting to server, please re-login`.
- OK returns through a loading screen to login.
- No main lobby.

Relevant device log:
```
srv139 module loaded
loaded mode TCP schedules: [1, 15, 101]
rewrote 1 captured match endpoint reply(s) to local UDP
loaded mode-indexed UDP streams: [1, 15, 101]
start() called, args=1
HTTP listening 127.0.0.1:8088
TCP listening 127.0.0.1:10701
UDP match service listening 127.0.0.1:10112
AUX TCP listening 127.0.0.1:10702
HTTP IN POST /MajorLogin host=127.0.0.1:8088 bytes=720
HTTP MajorLogin rejected: no local guest account
```
Repeated MajorLogin requests; no `/oauth/guest/token/grant` or `/oauth/token/inspect` requests appeared. Thus the local guest-account code was not receiving the expected token bootstrap calls. This is consistent with a client-side login routing problem; do not claim the precise root cause is fully proven yet.

## Known server setup

- HTTP: `127.0.0.1:8088`
- TCP: `127.0.0.1:10701`
- AUX TCP: `127.0.0.1:10702`
- UDP match service: `127.0.0.1:10112`
- Guest account module: `docs/server/guest_accounts.py`
- Local login grant/inspect/MajorLogin account flow passed PC-side regression tests previously, but that is not Android device acceptance.

## Redirect source found on Claude branch

Claude's reference was valid. On branch `claude-139-plan`, workflow `.github/workflows/build-139.yml`, commit `9313b904`, the step named `Decode, redirect the login host in the Java code, add the boot provider, rebuild` decodes with apktool without `-s` and replaces:
- Old: `https://connect.barbosasmobile.com`
- New: `http://127.0.0.1:8088`

That step was ported to the incremental workflow. The integrated base is decoded and rebuilt before the embedded server payload is updated.

## Active workflow and changes

Workflow: `.github/workflows/update-139-aux-tcp.yml`

- Commit `74f360f8974ad80ab9eefd7bb6838bf9a7b8e6b8`: first redirect implementation and final DEX check.
- Commit `9422f2f3fe894cc3e1590f59a101b42bc7dfda1e`: create workspace directory before apktool decode.
- Commit `ae3e6e415a5588594a83e250b4164469878e1cfb`: use explicit Python replacement across every decoded smali file; verify smali is clean; rebuild; verify rebuilt-base DEX old=0/new>0; retain final signed APK DEX gate.

## CI history and failure analysis

- Run #170, run ID `52676591693`: prior candidate; APK launched but login failed on device. It did not contain the new DEX redirect stage.
- Run #171, run ID `52692555492`: redirect stage and embedded payload build passed; final DEX gate failed.
- Run #172, run ID `52692580020`: same failure.
- Run #172 final signed APK DEX counts:
  - `classes.dex`: old=1, new=0
  - `classes2.dex`: old=0, new=0
  - `classes3.dex`: old=0, new=0
  - `classes4.dex`: old=0, new=0
  - `classes5.dex`: old=0, new=0
  - TOTAL old=1, new=0
- Signing succeeded in runs #171/#172; final DEX check failed, so artifact upload was skipped. Do not install these candidates.
- Run #171 logs showed apktool found exactly one matching smali file: `smali/com/beetalk/sdk/SDKConstants.smali`. The shell sed stage completed, but final DEX still contained the old string. The new commit replaces the shell operation with explicit Python text replacement and adds a check immediately after apktool rebuild to isolate the stage where the string survives.

## Next steps

1. Check the run triggered by commit `ae3e6e415a5588594a83e250b4164469878e1cfb`.
2. Read logs for the new `SMALI_REDIRECT` report and `REBUILT classes*.dex` counts.
3. If rebuilt base DEX still has old host, inspect apktool output / smali encoding and fix only the redirect/build stage.
4. If rebuilt base is clean but final candidate is not, investigate whether incremental APK transplant or a later packaging step reintroduces old DEX.
5. Only once final signed APK shows old=0 and new>0, publish/install candidate and continue guest login, lobby, modes, matchmaking, waiting-island character spawn and match flow.
6. Keep guest account and login protocol implementation unchanged unless new evidence proves a separate defect.

## Important distinction

- PC regression tests prove local Python protocol/account behavior only.
- CI packaging success proves build/signing only.
- Final DEX host counts prove the routing string is present/absent in the packaged DEX only.
- Android device testing is required to prove login, lobby, and match behavior.
