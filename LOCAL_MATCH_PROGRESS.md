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


## Run #174 device feedback and revised blockers — 2026-12-30

### Device result

Tested run #174 on Xiaomi Pad 6, clean install, Guest → Start:
- Guest login reaches the main screen; guest grant and MajorLogin are local.
- Server logs needs_nickname=True, but no name-creation screen appears.
- In-app build shows a network error when external network is disabled. User reports older tests on the same game did not show this error.
- Lobby and waiting island replay the captured NeymarBBJr Barbosa character/actions, not a new locally controlled character.
- Clash Squad and Zombie enter captured locked-camera scenes: no controls, HUD or map; only mic/speaker icons and music.
- Attendance repeats day 2 after restart; currency changes spontaneously; Adam is the only character; GetBackpack reports local_items=0.
- Barbosa announcements/banners remain. /Purchase returns an empty reply.
- User's srv139.log summary: ~9,600 lines; every HTTP request to 127.0.0.1:8088; no server errors/rejects; SelectProfile called five times with saved=True. Empty UNKNOWN replies: /Purchase, /pay/options/get, /pay/rebate/options/get, /GetInstallmentItems, /GetPlatformFriends, /GetPlatformFriendIDs, /GetDailyRankingReward, /GetFreshActivityInfo, /GetEPSubscriptionBonusStatus, /GetBingoRewardsInfo.

### Nickname registration: current evidence and gap

The local needs_nickname=True value is derived from the blank saved nickname by GuestAccountStore.major_login() and is only logged; it is not included in the response. The current MajorLogin response rewrites UID field 1, session token field 8 and server URL field 10. GetLoginData rewrites top-level UID field 1, nested UID under field 35/inner field 1, and nickname field 4 to the saved value (blank on first install). Device behavior proves blank field 4 alone does not trigger name creation.

Exact 1.39 metadata exposes UIModelLogin.RequestPlatformRegister(String nickname, UInt32 avatar_id) and result/property constants PropID_LoginRetNewUser=4, PropID_LoginRetOK=2, PropID_RegisterSuccess=256, plus PlatformRegisterReq and PlatformRegisterRes(success, reason). These are the strongest leads for the new-user branch. The value 4 is not yet proven to be a protobuf tag or literal response byte. The actual login-result callback, registration invocation, request transport/command, and success transition still need runtime tracing. /PlatformRegister is provisional and was not seen in this device log.

### Offline error

All HTTP requests in the supplied summary target local loopback, so no external HTTP request explains the offline error. A separate native login server-status check is a candidate: tools/patches/barbosa_skip_serverstatus.json contains an isolated UIModelLogin_RequestServerStatus void stub at RVA 0xF53BE4. This is not yet proven causal. HTTP logs do not capture OS connectivity checks, DNS, or unserved TCP service discovery. Research has identified TCP 8012, 6674, 13006, 8006, 11006 and 12006 beyond the currently hosted 8088/10701/10702/10112 services. Next compare online/offline logcat and trace RequestServerStatus plus connection attempts; test the stub separately, not bundled with unrelated changes.

### Captured replies vs account-backed state

Current local/dynamic paths:
- OAuth grant/inspect: generated and validated against the per-install guest account.
- MajorLogin: local UID/session JWT/server URL rewrite.
- GetLoginData: local UID/nested UID/nickname rewrite over a captured base response.
- SelectProfile: saves selected profile ID and returns a locally generated profile response.
- ChooseLoadout: saves submitted clothes/loadout selection and returns local selected-items data.
- GetBackpack: generates wallet/selected items/inventory from local profile; current default state correctly explains local_items=0 and no owned cosmetics, while default clothing slots are zeroed.

Captured/static or incomplete:
- Login description/splash/broadcast, friend/mail/clan/attendance and bootstrap/catalog data are table-backed; their account-specific fields must be sanitized or generated from the local profile where applicable.
- Attendance must read saved attendance day, last-claim date and claim history; a captured day-2 reply will repeat after restart.
- Wallet must read saved coins/gems; no server-side random balance changes should occur.
- Gacha info may use static account-independent prize catalog data, but per-account draw counts, free timers, limits and owned rewards must be saved. PurchaseGacha is currently a static captured result; it must parse the request, validate cost, debit wallet, select a valid prize, add it to owned inventory, update counters and return the actual result atomically.
- /Purchase currently falls through to empty UNKNOWN; it needs a verified request schema, local validation, wallet debit and item grant/state response. Payment-option endpoints can return a valid local/offline policy response once their schemas are mapped.
- Empty platform-friend/ranking/activity/subscription/bingo/installment routes need schema-correct empty/local responses based on the actual client contract.
- Main lobby and mode-specific TCP schedule frames are captured replays. The observed NeymarBBJr identity/actions are capture content, not the account's selected avatar or a local controlled player. Replace them with local profile/player identity plus a genuine owner/object-spawn path and live input.
- Broadcast/announcement/banner data should use local configuration or a local announcement record rather than Barbosa's captured account branding.

### Graphics gates

Known 1.39 methods:
- ShowHighFrameOption 0x0126F3F8
- HasHighFPSSetting 0x0126F268
- ShowShadowOption 0x0126F4EC
- IsHighFramerate 0x0126F0AC
- IsHDGraphics 0x0126F648
- GetGraphicQuality 0x0126EE40
- SetQuality 0x0126E884
- GameFacade.SetFrameRate 0x015FA1AC

Enums: EHighFPS.On=0, Off=1; EShowShadow.On=0, Off=1. Pad 6 runtime return values have not been collected. It may be possible to expose hidden UI controls by adjusting the visibility gates, but that does not prove a stable high frame rate or shadow rendering path. Capture all gate returns and current quality/device values first, then decide whether a UI-only override or capability override is justified.

### Evidence boundary and next actions

The raw srv139.log was not accessible as an attachment in this chat; the above is based on the user's detailed summary and current source/metadata. Request the raw log before claiming an exact route sequence or per-request body/status comparison. Next: inspect raw log + paired logcat; trace login result/new-user branch and registration command; isolate RequestServerStatus/offline path; then replace replay identity and add account-backed progression mutations. Run #174 is still the latest successful APK; this feedback does not yet pass nickname creation, fully offline, persistent economy, local player spawn, or playable mode acceptance.


## Ordered login/offline/graphics investigation — 2026-12-30

User-approved order:
1. Trace the login callback after login result and identify exact reply field, value and bytes for PropID_LoginRetNewUser. Report only; no patch.
2. Test only UIModelLogin_RequestServerStatus stub and report whether offline error remains and whether native connection attempts are logged.
3. Determine HasHighFPSSetting, ShowShadowOption and IsHighFramerate values and their device-check dependencies; separate static file evidence from Pad 6 runtime trace.
Purchase and account-state work is explicitly deferred until these three questions are answered.

Research targets added in docs/ghidra/139_feature_targets.txt:
- Login: RequestLogin 0x00F54744, CreateLoginReqInfoData 0x00F55D64, ProcessSuccessfulLogin 0x00F5AB64, RequestPlatformRegister 0x00F56F20, registration callback 0x00F605BC, after-register callbacks 0x00F61398 and 0x00F6156C.
- Offline: RequestServerStatus 0x00F53BE4.
- Graphics: ShowHighFrameOption 0x0126F3F8, HasHighFPSSetting 0x0126F268, ShowShadowOption 0x0126F4EC, IsHighFramerate 0x0126F0AC, IsHDGraphics 0x0126F648, GetGraphicQuality 0x0126EE40, SetQuality 0x0126E884, GameFacade.SetFrameRate 0x015FA1AC.

Ghidra workflow debugging:
- The Research libil2cpp .text is XOR-encoded with key 0x4B. run_map.py now decrypts a temporary copy before Ghidra import.
- These method RVAs are ARM-state; run_map.py now selects TMode=0, not Thumb.
- The first attempt to publish login metadata failed because build/metadata.json and build/types.cs were never generated. The workflow was amended to download global-metadata.dat, build Il2CppInspector, generate both metadata files, then publish login method/type candidates and decompilation.
- Current corrected run #9 is ID 52718488751 on branch feature/legendary-139-aux-tcp, head 0ff09a958a8efbd0aedafe869fc87f3e6cedbb33; in progress at last check. Runs #7/#8 failed due missing metadata generation; run #6's output remains unreliable despite success because it decoded target addresses in the wrong instruction mode. Ignore those pseudocode results.

Do not mistake PropID_LoginRetNewUser=4 for a protobuf field tag or literal byte. That enum is currently only a candidate client result/property identifier. The actual callback branch, response message member/tag and encoded bytes remain to be proven from the generated metadata and corrected decompilation. needs_nickname is server-side logging only.

The server-status test must be applied as a single change to the run #174 integrated candidate. Existing tools/patches/barbosa_skip_serverstatus.json targets only RVA 0xF53BE4, but its source_asset is OG.Reference.apk; that would not preserve the #174 localhost redirect/local server and therefore is not a valid isolation test. No APK has been built. A proper test needs a run-174-derived base with only this stub applied, followed by the user's offline/online device test and logcat/native trace. The user must report the on-device result; CI cannot prove the error disappeared.

No exact gate return values can be obtained from the files without a runtime trace. Corrected static analysis should identify dependencies/call paths; Pad 6 values for HasHighFPSSetting, ShowShadowOption and IsHighFramerate still require a device trace. No device probe or APK patch has been applied.

Run #174 remains the latest successful APK build. Purchase/economy/progression implementation is deferred until all three requested investigations are answered.
