# PrivateParty 1.39 — Local Match Progress

Last updated: 2026-12-30
Branch: `feature/legendary-139-aux-tcp`

## Objective

Restore the private offline 1.39 client flow using the integrated local server and captured local match data. The hardcoded login-host packaging blocker has now been fixed and passed CI verification. The next proof point is Android guest login.

## Current device symptom (older run #170 candidate)

The previously installed run #170 candidate launched and showed Guest Start, but tapping Start produced: `Error occurred when connecting to server, please re-login`. The embedded local server logged repeated `POST /MajorLogin` requests but no `/oauth/guest/token/grant` or `/oauth/token/inspect` calls. This symptom predates the corrected DEX redirect and must be retested with run #174 before changing account logic.

## Known server setup

- HTTP: `127.0.0.1:8088`
- TCP: `127.0.0.1:10701`
- AUX TCP: `127.0.0.1:10702`
- UDP match service: `127.0.0.1:10112`
- Guest account module: `docs/server/guest_accounts.py`
- Local login grant/inspect/MajorLogin account flow passed PC-side regression tests previously, but that is not Android device acceptance.

## Redirect source and fix

Claude's reference implementation on branch `claude-139-plan`, workflow `.github/workflows/build-139.yml`, commit `9313b904`, decodes without apktool's `-s` flag and replaces:
- Old: `https://connect.barbosasmobile.com`
- New: `http://127.0.0.1:8088`

The active workflow now:
1. Decodes the integrated APK with apktool.
2. Replaces all four occurrences in `smali/com/beetalk/sdk/SDKConstants.smali`.
3. Rebuilds with AAPT2 and verifies rebuilt DEX counts.
4. Uses the redirected rebuilt APK as the incremental patcher's base.
5. Signs the candidate and verifies every final DEX.

## Active workflow commits

Workflow: `.github/workflows/update-139-aux-tcp.yml`

- `74f360f8974ad80ab9eefd7bb6838bf9a7b8e6b8` — initial redirect and final DEX gate.
- `9422f2f3fe894cc3e1590f59a101b42bc7dfda1e` — workspace initialization.
- `ae3e6e415a5588594a83e250b4164469878e1cfb` — Python replacement across smali, rebuilt-base verification.
- `72767bf0cf7a4ba438d0f3addacca8f01360868d` — use redirected APK as incremental patcher's `--base`. This fixed the issue where the original DEX was copied back into the candidate.

## CI history

- Run #170, ID `52676591693`: earlier candidate; app launched but guest login failed on device. It did not contain the corrected DEX redirect.
- Run #171, ID `52692555492`: final DEX check failed.
- Run #172, ID `52692580020`: final DEX check failed.
- Run #173, ID `52693907073`: rebuilt base passed (old=0/new=1), but final DEX failed (old=1/new=0). Root cause: incremental patcher still used original `Barbosa139-srv.apk` as `--base`, discarding the redirected DEX.
- Run #174, ID `52695147485`: SUCCESS. Corrected `--base` input preserved the redirected DEX through final signing.

### Run #174 exact DEX counts

Rebuilt base APK:
- `classes.dex`: old=0, new=1
- `classes2.dex`: old=0, new=0
- `classes3.dex`: old=0, new=0
- `classes4.dex`: old=0, new=0
- `classes5.dex`: old=0, new=0
- TOTAL old=0, new=1

Final signed APK:
- `classes.dex`: old=0, new=1
- `classes2.dex`: old=0, new=0
- `classes3.dex`: old=0, new=0
- `classes4.dex`: old=0, new=0
- `classes5.dex`: old=0, new=0
- TOTAL old=0, new=1

### Run #174 artifact

- Name: `legendary-barbosa-139-match-replay-candidate`
- Artifact ID: `18218785103`
- Artifact size: 719,342,848 bytes
- Artifact archive SHA-256: `b4dad65b48063a16758bc2572be5f3bbb3524f9a6896cf15e3a15365b112f61a`
- APK SHA-256: `a3335d64123af8bdd87926bb4e379ed3e26c6c13e987854be0a12e78cb42caa3`
- APK size: 788 MiB
- Signature verification passed.
- Native ABIs listed: `armeabi-v7a`, `x86`.

## Next steps

1. Test run #174 candidate on Android. Confirm app launch and guest Start.
2. Capture logcat and server logs during Start. Check for guest token grant/inspect requests and MajorLogin response.
3. If login succeeds, proceed to lobby and then modes, matchmaking, waiting-island character appearance/camera, and match flow.
4. If login fails, diagnose from fresh device/server evidence. Do not assume the old routing issue remains and do not alter guest-account protocol logic without evidence.
5. Keep Markdown checkpoints current after meaningful changes.

## Important distinction

- PC regression tests prove local Python protocol/account behavior only.
- CI success proves packaging/signing and that the redirect survived.
- DEX counts prove the old host is absent from DEX and the local host is present in DEX.
- Android device testing is still required to prove guest login, lobby, and match behavior.


## Cross-chat continuity protocol

Use this exact instruction in a new chat to resume:

> Continue PrivateParty 1.39. Read CONTINUE_HERE.md and LOCAL_MATCH_PROGRESS.md from the latest feature/legendary-139-aux-tcp branch. Verify the latest commits and continue exactly where work stopped.

The assistant must re-read both checkpoint files from the latest branch, verify branch HEAD and the newest Actions run (status, conclusion, jobs/steps and artifact), inspect newer commits, and resume from the latest verified state. The latest GitHub branch and these committed Markdown files—not an earlier chat's memory—are the source of truth.

Checkpoint rule: after each meaningful code change, investigation, test, build, or handoff, update BOTH files and commit them to this branch. Record what changed, evidence/results, commit SHA, run number/ID, artifact/hash, unresolved questions, exact next action, and any required user/device input. Before ending or handing off, record the exact stopping point. New chats can restore everything committed here, but cannot infer unrecorded work or device results; user-provided test feedback and logs must be added when received.

Current resume instruction is therefore safe to reuse verbatim across chats, provided the assistant performs the verification steps above before acting.
