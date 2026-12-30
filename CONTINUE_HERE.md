# PrivateParty 1.39 — Continue Here

Last updated: 2026-12-30
Active branch: `feature/legendary-139-aux-tcp`

## Resume instruction

Read this file and `LOCAL_MATCH_PROGRESS.md` on the latest branch. Verify branch HEAD and latest Actions run before changing anything. Continue from the exact state recorded below.

## Current task

The hardcoded 1.39 login host routing has now been corrected in the CI packaging path. The incremental patcher must use the apktool-rebuilt redirected base APK, not the original base APK.

## Latest verified commits

- `74f360f8974ad80ab9eefd7bb6838bf9a7b8e6b8` — first smali redirect and final DEX gate.
- `9422f2f3fe894cc3e1590f59a101b42bc7dfda1e` — initialize build workspace.
- `ae3e6e415a5588594a83e250b4164469878e1cfb` — robust Python smali replacement and rebuilt-base DEX gate.
- `72767bf0cf7a4ba438d0f3addacca8f01360868d` — critical fix: pass `input/Barbosa139-srv-redirected.apk` as `--base` to `tools/update_embedded_server.py`, preventing the original DEX from replacing the redirected one.

## Latest build: run #174 — PASS

- Run ID: `52695147485`
- Job ID: `163081055823`
- Conclusion: `success`
- All 13 workflow steps completed, including final DEX verification and artifact upload.
- Redirect stage: `SMALI_REDIRECT files=1 replacements=4`
- Source smali: `build/redirect-dec/smali/com/beetalk/sdk/SDKConstants.smali`
- Rebuilt base DEX gate:
  - `classes.dex`: old=0, new=1
  - `classes2.dex`: old=0, new=0
  - `classes3.dex`: old=0, new=0
  - `classes4.dex`: old=0, new=0
  - `classes5.dex`: old=0, new=0
  - TOTAL old=0, new=1
- Final signed APK DEX gate:
  - `classes.dex`: old=0, new=1
  - `classes2.dex`: old=0, new=0
  - `classes3.dex`: old=0, new=0
  - `classes4.dex`: old=0, new=0
  - `classes5.dex`: old=0, new=0
  - TOTAL old=0, new=1
- Artifact: `legendary-barbosa-139-match-replay-candidate`
- Artifact ID: `18218785103`
- Artifact archive size: 719,342,848 bytes
- Artifact SHA-256: `b4dad65b48063a16758bc2572be5f3bbb3524f9a6896cf15e3a15365b112f61a`
- APK SHA-256 from signing log: `a3335d64123af8bdd87926bb4e379ed3e26c6c13e987854be0a12e78cb42caa3`
- APK size: 788 MiB
- Signing verification passed. Native ABIs listed: armeabi-v7a and x86.

## Next action

The candidate is now eligible for device testing. CI success and DEX counts prove the redirect survived packaging; they do NOT prove Android guest login or lobby behavior. Install/test this run #174 candidate and capture logcat plus embedded server logs around tapping Start. Do not change guest-account or login protocol logic until the new device evidence is reviewed.

## Acceptance criteria for runtime

1. App launches and guest Start proceeds without the connection error.
2. Local server receives the expected guest token grant/inspect calls, followed by MajorLogin.
3. Login reaches the main lobby.
4. Then investigate mode selection, matchmaking, waiting-island character spawn/camera, and match flow.

See `LOCAL_MATCH_PROGRESS.md` for broader project state and device symptom.


## Cross-chat continuity and checkpoint rule

The following exact restart instruction is the supported handoff for a new ChatGPT chat:

> Continue PrivateParty 1.39. Read CONTINUE_HERE.md and LOCAL_MATCH_PROGRESS.md from the latest feature/legendary-139-aux-tcp branch. Verify the latest commits and continue exactly where work stopped.

On every resume, the assistant must re-read BOTH files from the latest branch, verify the current branch HEAD and newest Actions run (including status/conclusion, jobs/steps, and artifact where relevant), inspect commits made after the recorded checkpoint, then continue from the newest verified state. Do not rely on an old chat transcript or assume the previously reported run is still latest.

After every meaningful implementation, investigation, build, test, or handoff milestone, update BOTH Markdown checkpoints with: date, branch and resulting commit, what changed, evidence/results, run number and ID if applicable, artifact identity/hash if applicable, known failures/unknowns, exact next action, and whether user/device input is required. Commit the checkpoint updates to this branch. If work is interrupted, record the precise stopping point and next operation before stopping whenever possible.

This makes the repository the durable source of truth across chats. A new chat can recover the recorded project state and resume the workflow, but it cannot recover unrecorded work, transient tool state, or a device test that has not been reported. Therefore, checkpoint before handoff and record user-provided device feedback/logs as soon as received.
