# PrivateParty 1.39 — Continue Here

Last updated: 2026-12-30
Active branch: `feature/legendary-139-aux-tcp`

## Resume instruction

Read this file and `LOCAL_MATCH_PROGRESS.md` on the latest `feature/legendary-139-aux-tcp` branch. Verify the branch HEAD and latest GitHub Actions run before changing anything. Continue from the exact state recorded below; do not assume a candidate APK passed validation.

## Current task

Fix the hardcoded 1.39 guest/login host routing so the Android client sends its login traffic to the embedded local server at `http://127.0.0.1:8088`. Do not alter guest-account or login protocol logic while fixing routing.

## Latest verified commits

- `74f360f8974ad80ab9eefd7bb6838bf9a7b8e6b8` — first port of the smali redirect step and final per-DEX gate.
- `9422f2f3fe894cc3e1590f59a101b42bc7dfda1e` — ensured the build workspace exists.
- `ae3e6e415a5588594a83e250b4164469878e1cfb` — replaced shell-only sed editing with explicit Python smali replacement and added a DEX verification gate immediately after apktool rebuild.

## Latest build status

- Run #171 (run ID `52692555492`): failed final DEX check.
- Run #172 (run ID `52692580020`): failed final DEX check.
- Both reached signing successfully, but neither candidate was uploaded.
- Run #172 final DEX counts:
  - `classes.dex`: old=1, new=0
  - `classes2.dex`: old=0, new=0
  - `classes3.dex`: old=0, new=0
  - `classes4.dex`: old=0, new=0
  - `classes5.dex`: old=0, new=0
  - TOTAL old=1, new=0
- Therefore the required condition is NOT yet met. Do not install either run's candidate.

## Immediate next action

Inspect the workflow run triggered by commit `ae3e6e415a5588594a83e250b4164469878e1cfb`. The revised redirect stage now:
1. Decodes the integrated APK using `apktool d -f` (without `-s`).
2. Replaces the URL in all decoded smali files using Python and reports exact replacement counts.
3. Verifies no old URL remains in smali.
4. Rebuilds with AAPT2.
5. Checks the rebuilt base APK's DEX files for old=0 and new>0 before proceeding.
6. The existing final signed-APK per-DEX gate remains in place.

If the rebuilt-base check fails, diagnose the apktool/smali assembly output before changing any account logic. If it passes but the final check fails, compare rebuilt-base DEX counts against final candidate DEX counts to identify which later stage reintroduced or preserved the original DEX.

## Acceptance criteria before asking user to install

- GitHub Actions run succeeds.
- Logs show per-DEX counts for the final signed APK.
- Total old host count is exactly 0.
- Total new local host count is greater than 0.
- Artifact is uploaded successfully.
- Report run number, artifact name, SHA-256, and exact per-DEX counts.
- User's device test is still required; CI success is not runtime acceptance.

## Related document

See `LOCAL_MATCH_PROGRESS.md` for broader project state, device symptom, server ports, and technical context.
