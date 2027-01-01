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


## Latest device result — run #174 (2026-12-30)

User tested the run #174 candidate on a Xiaomi Pad 6 after a clean install: Guest → Start reaches the main screen. Local guest grant and MajorLogin are served; SelectProfile was called five times and logged saved=True. The first-name screen did not appear despite the server logging needs_nickname=True. Offline mode still displays a network error when external connectivity is disabled. Lobby and waiting-island characters replay the captured NeymarBBJr/Barbosa session actions rather than a new player-controlled local identity. Clash Squad and Zombie replay captured locked-camera scenes with no HUD/controls/map. Attendance repeats day 2 after restart; currencies change without a player action; only Adam appears; backpack reports local_items=0; Barbosa announcements remain; /Purchase is empty.

Important interpretation: needs_nickname is computed locally by GuestAccountStore.major_login() and is currently only written to the server log; it is not a client-facing protobuf field. The current GetLoginData handler blanks nickname field 4, but the device result proves that this alone does not trigger name creation. Exact 1.39 metadata identifies UIModelLogin.RequestPlatformRegister(String nickname, UInt32 avatar_id), PropID_LoginRetNewUser=4, PropID_LoginRetOK=2 and PropID_RegisterSuccess=256. Treat 4 as a candidate client result/property ID—not a confirmed protobuf field tag or byte offset. Trace the actual login-result callback and registration invocation/transport before changing a reply. The provisional /PlatformRegister route and field tags remain unconfirmed.

The current HTTP log summary says all observed HTTP requests target 127.0.0.1:8088, so the offline error is not explained by an external HTTP request in that log. A separate native pre-login server-status path is a leading candidate: the repository has an isolated test patch for UIModelLogin_RequestServerStatus at RVA 0xF53BE4 (tools/patches/barbosa_skip_serverstatus.json). This is a hypothesis to test, not a proven cause. The server log also cannot exclude OS connectivity checks, DNS, or TCP services outside the logged local HTTP handler. Existing research identifies additional 1.39 service ports 8012, 6674, 13006, 8006, 11006 and 12006 that are not served by the current local server.

Captured-vs-local state boundary:
- Local/dynamic now: guest grant/inspect and account token store; MajorLogin UID/session JWT/server URL rewrites; GetLoginData UID/nested UID/nickname rewrites; SelectProfile selected-profile persistence; ChooseLoadout equipment persistence; GetBackpack generated from local profile state.
- Still capture/static or empty: LoginGetDesc, LoginGetSplash, LoginGetBroadcast, friend/mail/clan/attendance/bootstrap/catalog replies, PurchaseGacha, and most other table-backed replies. The mode TCP schedules and lobby/waiting-island frames are captured replays. The observed NeymarBBJr motion is therefore not proof of a locally owned player.
- Empty unknown routes in this device session: /Purchase, /pay/options/get, /pay/rebate/options/get, /GetInstallmentItems, /GetPlatformFriends, /GetPlatformFriendIDs, /GetDailyRankingReward, /GetFreshActivityInfo, /GetEPSubscriptionBonusStatus and /GetBingoRewardsInfo.
- Account-backed replacements must read the durable per-install profile: identity/nickname/avatar; selected profile/banner/head picture; owned inventory and equipped clothes/pet/weapon loadouts; wallet currencies; attendance claim day/last-claim timestamp; gacha draw counts/free timers/owned rewards; mail/announcement state; purchase transaction results. Catalog/description data can remain static only where it is account-independent. Purchases/draws must atomically debit the saved wallet, add the awarded item, update progression and return the resulting state.

Graphics research: exact 1.39 gates include GameSettingData.ShowHighFrameOption (0x0126F3F8), HasHighFPSSetting (0x0126F268), ShowShadowOption (0x0126F4EC), IsHighFramerate (0x0126F0AC), IsHDGraphics (0x0126F648), GetGraphicQuality (0x0126EE40), SetQuality (0x0126E884) and GameFacade.SetFrameRate (0x015FA1AC). EHighFPS.On=0/Off=1 and EShowShadow.On=0/Off=1. No Pad 6 runtime gate return values have been captured yet. A visibility gate can potentially be exposed independently; actual supported FPS/quality must be checked separately before forcing rendering settings.

Raw srv139.log was described in the user's feedback but was not present as an accessible attachment in this chat. The findings above are recorded from the user's supplied log summary and repository source/metadata, not a direct parse of the raw file.

## Exact next investigation

1. Obtain the raw srv139.log and a matching logcat/device trace for both online and offline launch.
2. Trace UIModelLogin login-result callback and RequestPlatformRegister invocation; identify the exact response field/tag that yields PropID_LoginRetNewUser=4 and the actual HTTP command/typed request.
3. Isolate the offline error by tracing UIModelLogin.RequestServerStatus and outbound connectivity/service discovery; test the existing skip-server-status patch as a controlled one-variable experiment only.
4. Replace captured lobby/mode replay identity with a local PlayerJoin/owner/spawn path; do not treat the NeymarBBJr replay as local-player success.
5. Convert attendance, wallet, gacha and purchase replies to durable account-backed state; first map request/response schemas and command paths.
6. Capture Pad 6 graphics-gate return values before deciding whether only UI visibility or device capability needs adjustment.

Run #174 remains the latest successful APK build. This device feedback is the first successful Guest → main-screen result, but it does not pass first-install name creation, fully offline, persistent progression, local-player spawn, or playable-mode acceptance.


## Login/graphics static-analysis investigation — in progress (2026-12-30)

The user approved the investigation order: (1) identify the exact login-result field/value/bytes for PropID_LoginRetNewUser without patching; (2) test only the RequestServerStatus stub and report offline behavior/native connection evidence; (3) report HasHighFPSSetting, ShowShadowOption and IsHighFramerate return values and their device-check dependencies. Purchase/account changes are explicitly deferred until these three gates are answered. Do not produce a normal feature APK or combine unrelated changes before then.

Added exact 1.39 method targets in docs/ghidra/139_feature_targets.txt for UIModelLogin_RequestServerStatus and GameSettingData_ShowHighFrameOption, HasHighFPSSetting, ShowShadowOption, IsHighFramerate, IsHDGraphics, GetGraphicQuality, SetQuality and GameFacade_SetFrameRate. Existing login targets include RequestLogin, CreateLoginReqInfoData, ProcessSuccessfulLogin, RequestPlatformRegister, RequestPlatformRegister_callback and both after-register callbacks.

Ghidra analysis exposed two tooling issues and fixes:
- The Research ARMv7 libil2cpp .text is XOR-encoded with 0x4B. docs/ghidra/run_map.py now creates a decrypted temporary ELF copy before Ghidra loads it; original input is not modified.
- The exact method RVAs are ARM-state entries, not Thumb. run_map.py now sets TMode=0 for these 4-byte-aligned targets.
- The analysis workflow previously tried to read build/metadata.json and build/types.cs without generating them. The workflow now downloads global-metadata.dat and runs Il2CppInspector first, then publishes the login method/type inventory with the Ghidra output.

Current Ghidra workflow run #9: ID 52718488751, branch feature/legendary-139-aux-tcp, head commit 0ff09a958a8efbd0aedafe869fc87f3e6cedbb33; in progress at last check. Runs #7/#8 failed because metadata generation was absent; #6 completed but its pseudocode was not reliable (wrong execution mode). Do not use #4/#6 pseudocode to assert a wire field or return values. Re-evaluate from run #9 only after checking generated metadata and decomp output.

Step 1 remains unresolved: PropID_LoginRetNewUser=4 is a client property/result enum candidate, not yet a confirmed protobuf field number/tag or response byte. needs_nickname is only server-side logging. Do not guess a field or patch. Need correlate generated login response type/ProtoMember metadata with the exact login callback branch.

Step 2 remains untested on device. tools/patches/barbosa_skip_serverstatus.json contains only a void stub at RVA 0xF53BE4, but its current source_asset is OG.Reference.apk, not the integrated run #174 candidate. A valid one-variable test must apply only this stub to the run #174 integrated base, preserving the localhost redirect and embedded server; testing the original OG.Reference.apk would not isolate the #174 offline error. No test APK has been built or proposed. User/device report and native logcat/Frida trace are still required to say whether the error remains or a connection attempt occurs.

Step 3 return values cannot be inferred from static source alone. Exact per-device results for HasHighFPSSetting, ShowShadowOption and IsHighFramerate require a runtime trace on the Xiaomi Pad 6. Static analysis may identify their call chain and device-capability predicates once run #9 output is valid. Mark any unavailable value as requiring device trace; do not invent true/false results.

Run #174 remains the latest successful APK build. No APK build was started by this investigation. Purchase, wallet, attendance, gacha and other account-state implementation remains deferred.


## Ordered investigation results — steps 1 and 3 resolved; step 2 awaits device test (2026-12-30)

### 1) Exact new-user/name-creation trigger — resolved from 1.39 code

The name-creation trigger is not a protobuf field or nickname byte. The first RequestLogin flow posts a MajorLoginRes request (HttpManager.RequestPost<MajorLoginRes>; call at 0x00F54D4C). If the request returns HttpErrorCode == 404 (decimal 404 / 0x194), UIModelLogin.ProcessLoginError (0x00F58AA8; compare at 0x00F58F7C) calls the virtual UIBaseModel.NotifyDataChanged with property ID 4 (PropID_LoginRetNewUser). UILoginController_OnDataChanged (0x00C6D968) and UIChangeNamePopupWindowController_OnDataChanged (0x01756A98) listen for property ID 4 and enter the name-creation UI path. The first-install /MajorLogin response therefore needs HTTP status 404, not HTTP 200 with a blank nickname, for this client branch. The body is not the signal; the transport-level error code is.

Important decoy: LoginRes.nickname really is protobuf field number 4. Its protobuf key is 0x22 (field 4, wire type 2); an explicitly encoded empty string would be 22 00. But this is not the new-user trigger. That is why blanking GetLoginData nickname field 4 did not open name creation. needs_nickname=True remains server-side bookkeeping only.

No patch was made. Before implementing this flow, map the post-404 registration/retry sequence against the actual server routes and then device-test it. RequestPlatformRegister(String nickname, UInt32 avatar_id) and PlatformRegisterRes(success, reason) are the client registration contract.

### 2) Server-status patch — static trace complete; device result pending

UIModelLogin.RequestServerStatus at RVA 0x00F53BE4 issues a managed HttpManager.RequestGet<UIModelLogin.ServerStatusInfo> call at 0x00F541C8; ServerStatusInfo contains code and billboard_msg. This is a C#/Unity HTTP GET, not a direct native TCP connect. The existing barbosa_skip_serverstatus.json void stub would suppress this GET and its callback. Whether it removes the offline network error cannot be established from static code or srv139.log; it requires a one-variable device test plus Android/Unity logcat. A failed request may never reach the local Python server, so absence from srv139.log does not prove no connection attempt.

The existing patch spec currently names OG.Reference.apk as its source. That is not a valid isolation test for the run #174 build: a test must derive from the integrated run #174 candidate (preserving its localhost redirect and embedded server) and apply only this RequestServerStatus stub. No test APK has been built. The user explicitly asked not to propose an APK before the three investigations are answered; keep this deferred until the required test is approved.

### 3) Graphics gates — logic resolved; Pad 6 return values need device state

Static 1.39 code establishes:
- HasHighFPSSetting() is PlayerPrefsUtil.HasKey("HighFPS"). It checks whether a saved preference exists, not whether the hardware supports high FPS.
- ShowHighFrameOption() requires a matching DevSpecWhitelistData row with bShowHighFramerateUI=true.
- IsHighFramerate() if the HighFPS preference exists: returns true only when GetQuality()==3 and GetHighFPSSetting()==EHighFPS.On (0). If no preference exists, it uses the matching row's bEnableHighFramerateDefault.
- ShowShadowOption() returns true if the ShowShadow PlayerPrefs key exists; otherwise it requires a matching row with bEnableRTShadow=true.
- GetShadowSetting() reads the saved ShowShadow setting when present; the no-saved-key default is EShowShadow.Off (1).
- IsHDGraphics() reads the matching row's bEnableHDGraphics.
- GetMemoryLevel() separately reads SystemInfo.systemMemorySize and compares it with the game's memory thresholds.

The whitelist row contains strDeviceName, strOS, strCPU, strGPU, uRAMRange, eQualityLevel, eGraphicLevel, bShowHighFramerateUI, bEnableHighFramerateDefault, bEnableRTShadow and bEnableHDGraphics. DevSpecWhitelistDataManager.OnInit reads current device model, OS, processor type, graphics device name and system memory, scores matching rows through SetupSortPriority, and stores the best match.

File-checkable: the code formulas and the exact preference keys (HighFPS, ShowShadow); if the current app PlayerPrefs XML is available, key existence/value and current Quality can be read from it. The actual matching whitelist row must also be extracted from the client data. The current repository contains the schema and matching logic, not the Pad 6's matched row or live preference file. Exact Pad 6 booleans therefore remain unmeasured until the current preferences + row are available or a runtime trace is captured.

The device check can be satisfied by a correctly matched Xiaomi Pad 6 whitelist row (device model, Android OS, Snapdragon 870 CPU, Adreno 650 GPU, 8 GB RAM range) with the relevant UI/default flags. This only exposes settings and selects defaults; it does not prove every graphics feature will render stably. Do not force a capability flag without validating the actual rendering path.

### Current stopping point

Step 1 is answered from code; step 3's gate logic and file-vs-device boundary are answered, but live Pad 6 return values are not known. Step 2's static call path is answered, but the offline result and connection trace require a single-change device test. No APK build was started. Run #174 remains the latest successful APK. Purchase/account/economy work remains deferred.


## Clarification from corrected run #17 disassembly — 2026-12-30

The earlier shorthand “404 means new user” needs an important qualification. This is a **client-side status-code branch**, not an account classifier.

Evidence: artifact `139-feature-method-decompilation`, run #17 (ID `52723312042`, artifact ID `18229740765`, SHA-256 `e81e64d743466d9fff37b5debeb77ecaf8f1806f397558bbfb2fd53133930f82`), file `139-login-graphics-disassembly.txt`.

- `UIModelLogin_ProcessMiddleLoginRes` at `0x00F59838` checks the HTTP error argument. When nonzero, it calls `UIModelLogin_ProcessLoginError` at `0x00F58AA8` with that error code. When zero (successful HTTP 200 path), it continues into response-body deserialization and the normal login-result processing path.
- `ProcessLoginError` compares the error code with `0x194` (404) at `0x00F58F7C`. If equal, it sets `r1 = 4` and dispatches the virtual `UIBaseModel.NotifyDataChanged` call at `0x00F5913C`. Property ID 4 is `PropID_LoginRetNewUser`. If the error is not 404, it branches to the ordinary error handling path at `0x00F58FC8`.
- The 404 branch does not inspect the MajorLogin protobuf body, nickname field, account ID, or a “nickname missing” flag before raising property 4. The status/error code is the discriminator. Therefore **any account** whose MajorLogin request receives HTTP 404 is sent down the New User UI path by this client code, including an existing account if the server mistakenly returns 404. The server must reserve 404 for accounts it intentionally wants the client to treat as new/unregistered.
- The 404 branch does not deserialize or validate a special body. The response body is not the trigger; the body is not consumed by this branch before the property notification. The normal HTTP-200 path instead deserializes the response body.

Status: **code path solved; real-world account policy/runtime behavior remains a hypothesis until a device run confirms the intended first-install flow.** Existing captures showing HTTP 200 are existing-account examples and do not contradict this code path; they do not demonstrate that a first-install account should receive 404. No APK was built and no patch was applied.

### Graphics gate detail from the same corrected disassembly

The corrected run #17 artifact confirms the gate formulas, but not the live Xiaomi Pad 6 return values:

- `HasHighFPSSetting` (`0x0126F268`) calls the PlayerPrefs key-existence helper for `HighFPS`. It answers whether the preference exists, not whether the GPU supports high FPS.
- `ShowHighFrameOption` (`0x0126F3F8`) first checks whether the matching whitelist row exists, then returns that row's `bShowHighFramerateUI` flag.
- `IsHighFramerate` (`0x0126F0AC`) first calls `HasHighFPSSetting`. If true, it returns true only when quality equals 3 and the saved HighFPS enum is `On=0`; if false, it returns the matching row's `bEnableHighFramerateDefault`.
- `ShowShadowOption` (`0x0126F4EC`) returns true immediately if the `ShowShadow` PlayerPrefs key exists. If it does not, it requires a matching whitelist row and returns `bEnableRTShadow`.
- `GetShadowSetting` reads the saved ShowShadow enum when present; its no-key fallback is `Off=1`. Thus “shadow option visible” and “shadow enabled” are separate questions.
- `IsHDGraphics` (`0x0126F648`) returns the matched row's `bEnableHDGraphics` flag.

For Pad 6, actual values still require the app's current PlayerPrefs (key existence/value and quality), the actual best-matched whitelist row, or a runtime trace. The current repository does not contain that device-specific state. Do not report true/false values or force flags without it. No APK build or graphics patch was made.

Latest branch checkpoint before this addendum: `9f64067f069b104273935c615f9a6da75e0974fc`. Analysis run #17 remains successful; run #174 remains the latest successful APK build.


## Task 1 complete: first-login MajorLogin status split — 2026-12-30

Implemented in `docs/server/srv_139.py`:
- The `POST /MajorLogin` handler obtains the durable local guest account.
- If `account["needs_nickname"]` is true (no saved nickname), it returns an empty HTTP 404 immediately. This is the exact 1.39 client signal for `PropID_LoginRetNewUser`.
- If a nickname is already saved, it continues through the normal MajorLogin protobuf rewrite and returns HTTP 200 with local UID, session JWT and local server URL.
- No nickname or account data is sent in the 404 body; the client branch is status-code driven.
- The existing `/PlatformRegister` route saves the chosen nickname into the same per-install profile store, so the next MajorLogin is classified as an existing account.

Regression coverage in `tools/test_srv139_aux_tcp.py`:
- `test_guest_grant_inspect_and_major_login_http_flow`: fresh guest grant, then MajorLogin => HTTP 404 with empty body.
- `test_major_login_http_route_returns_local_account_and_session_token`: first MajorLogin => 404; save `ReturningGuest` on the same guest; second MajorLogin => HTTP 200 with valid local UID/session JWT and nickname `ReturningGuest`.
- `test_major_login_rewrite_failure_never_returns_captured_public_endpoint`: explicitly saves an existing nickname before testing the 502 rewrite-failure guard, because fresh accounts now correctly exit via 404.

Validation:
- Workflow `Test 1.39 server protocol research`, run #534, ID `52731531409`, commit `dd3c451cdb08b29593e9a0bcb64c540c3f741b06`: SUCCESS.
- Protocol regression suite: 43 tests ran, all passed. The two key status-case tests above passed; rewrite-failure guard passed; workflow compile steps passed.
- Earlier runs #532 and #533 failed during the staged test updates (initial assertions still expected 200 for a fresh account; then one existing-account rewrite-failure fixture had not yet saved a nickname). Both issues were corrected before run #534.
- Build workflow side effect: pushes to the server/test paths automatically triggered APK workflows. Run #30 (ID `52731284224`) began on code commit `af2e9585...` before the final tests passed; it is not treated as an approved/test-gated candidate. Incremental candidate run #177 (ID `52731531444`) passed its own “Syntax and protocol regression tests” step before entering its APK build stages. At checkpoint time #177 was still in progress. Do not install or call any candidate verified until its final artifact, DEX/signature gates and source commit are checked. This automation trigger was not manually requested; no further build should be started for the graphics analysis.
- No device test has yet confirmed the first-install 404 → name UI → registration → returning 200 cycle. PC tests establish the server's two status cases only.

## Task 2 graphics analysis — Pad 6 observation incorporated (analysis only)

User observation on run #174 / Xiaomi Pad 6: Graphics has Smooth, Standard and Ultra (Ultra selected); Brightness has Classic and Very Bright (Very Bright selected); High FPS and Shadow rows are absent. Treating the observed absence as the UI gate methods returning false:

- `ShowHighFrameOption() == false` means there is no matching device whitelist row, or the selected row has `bShowHighFramerateUI=false`. This method does not consult the `HighFPS` PlayerPrefs key. A missing preference key cannot explain the missing High FPS row.
- `ShowShadowOption() == false` means the `ShowShadow` PlayerPrefs key is absent **and** there is no matching row with `bEnableRTShadow=true` (either no matched row or its flag is false). If the key existed, the method would return true regardless of whether its stored value was On or Off.
- The selected Ultra graphics preset does not prove `IsHighFramerate()==true`. If the HighFPS key exists, the client requires Quality==3 and HighFPS=On(0); if it does not exist, the matched row's `bEnableHighFramerateDefault` decides. The UI preset label alone does not establish the internal Quality enum or frame-rate gate.
- `GetShadowSetting()` defaults to Off(1) when no ShowShadow key exists. Visibility and actual shadow enablement are separate.

Smallest UI visibility changes (not applied):
1. High FPS row: set `bShowHighFramerateUI=true` on the exact matched Pad 6 whitelist row; if there is no matched row, add a Pad 6 row with correct model/OS/CPU/GPU/RAM match fields and that flag. Creating a HighFPS preference key alone cannot make this row appear.
2. Shadow row: either create the `ShowShadow` PlayerPrefs key (even value Off=1 makes the row visible), or set `bEnableRTShadow=true` on the exact matched whitelist row. To actually enable shadows, the preference must be On=0 and the rendering path must be validated; setting the key to Off only exposes the option.

No-root distinction:
- The observed false Shadow gate already proves the preference key is absent under the traced method formula; it also means the whitelist fallback did not enable the row. What remains unknown is whether there is no matched whitelist row or the matched row's RT-shadow flag is false.
- The High FPS visibility result is purely a whitelist-match/flag result; PlayerPrefs key existence is a separate setting gate.
- PlayerPrefs are in app-private storage. On a non-rooted production install they are not normally readable through ordinary `adb pull`; direct inspection requires a debuggable `run-as` path, an app-provided diagnostic/export, or runtime instrumentation. No such access is established here.
- A whitelist table packaged in the APK can potentially be extracted without root by pulling the installed APK via package-manager paths and inspecting its assets. If the table is remote, encrypted, or cached in private app storage, that route may not reveal the live row. Thus root is not inherently required to inspect packaged whitelist data, but the current UI observation alone cannot distinguish “no matched row” from “matched row flag false.” A runtime trace of the selected row is the definitive route.

No graphics source, preferences, whitelist row, or APK was changed for Task 2. No graphics build is authorized or required. Run #174 remains the last device-tested APK; its graphics rows remain hidden as observed.


## Final validation for first-login status split — run #177 (2026-12-30)

The test-gated incremental candidate workflow completed successfully after its own protocol regression gate passed:
- Workflow run #177, ID `52731531444`, source code commit `dd3c451cdb08b29593e9a0bcb64c540c3f741b06`.
- Step 4 “Syntax and protocol regression tests”: success.
- All remaining candidate stages passed: existing integrated APK download, login-host DEX redirect, capture extraction, reply-module generation, incremental embedded-server patch, nested Chaquopy verification, alignment/signing, final DEX verification, artifact upload.
- Rebuilt base DEX gate: `classes.dex` old=0/new=1; `classes2.dex` through `classes5.dex` old=0/new=0; total old=0/new=1.
- Final signed APK DEX gate: same counts; total old=0/new=1.
- APK signature verification: v1/v2/v3 true; one signer.
- Artifact: `legendary-barbosa-139-match-replay-candidate`, artifact ID `18232971997`, archive size 719,341,309 bytes, archive SHA-256 `1912a57696d45f0322965595deeca0edfc2fedd7a08327b9c1288d6758747853`.
- This is the integrated candidate containing the new MajorLogin 404-vs-200 server logic. It has not been installed or tested on the Pad 6.

Separate automation note: Build workflow run #30 (ID `52731284224`) also completed from earlier source commit `af2e9585f1aaaa8b6fbabc7adf7a4473672b6230`, uploaded `Barbosa139-srv-30` (artifact ID `18232981627`, archive SHA-256 `8d090188aed7e6823dd3a9351a06fdf5bf7b226354e6e7596c72e75eeba94738`) and published the `build139` release. It was auto-triggered by the source-file push before final tests passed, and is a separate fresh-base build, not the integrated run #177 candidate. Do not use it as the approved test candidate. Run #177 is the test-gated integrated candidate to use if/when device testing is approved.

Task 1 status: **server implementation and both PC status cases pass**. Runtime confirmation on a first-install Pad 6 is still outstanding. Task 2 remains analysis-only; no graphics change or graphics build was made.

Current checkpoint HEAD after these notes is expected to be updated by the two root Markdown commits. No new server code change is required before the first-install device test.


## Run #177 Pad 6 registration failure + confirmed PlatformRegister schema — 2026-12-30

### Device result supplied by user (Xiaomi Pad 6, run #177 candidate)

- Updated/installed integrated run #177 build.
- Logged out of an existing account, selected Guest, tapped Start Game.
- The “Create your identity” name-creation screen appeared. Suggested names and randomizer worked.
- Tapping Create with either a typed name or suggested name repeatedly resulted in an unavailable/already-exists style outcome, randomized the name again, and stayed on the name-creation screen. It never reached the main screen.
- This confirms the first-login HTTP-404 → New User UI path on device. It does **not** confirm successful registration.

### Confirmed request schema from exact 1.39 ARM custom-attribute generators

Evidence: analysis workflow run #19, ID `52738303444`, source commit `823f63f76ced9bc19c87cc9b52cc6961f9cf6f88`, artifact ID `18235467099`, SHA-256 `9449666e419497f3c97a0d1a4da999f46a5d01659981fe8de2cf9a5d5e7f043e`, file `139-login-graphics-disassembly.txt`. Each ProtoMember generator loads its field number into `r1` immediately before calling the ProtoMember attribute constructor.

`PlatformRegisterReq` (TypeDefIndex 5062) fields:
1. `nickname` — string, wire type 2, tag byte `0x0A`.
2. `access_token` — string, wire type 2, tag byte `0x12`.
3. `open_id` — string, wire type 2, tag byte `0x1A`.
4. `region` — string, wire type 2, tag byte `0x22`.
5. `avatar_id` — uint32, wire type 0, tag byte `0x28`.
6. `platform_type` — uint32, wire type 0, tag byte `0x30`.
7. `platform_sdk_id` — uint32, wire type 0, tag byte `0x38`.
8. `source` — `proto.EAccount.DownloadType` enum, wire type 0, tag byte `0x40`.

The body is a serialized `PlatformRegisterReq` protobuf message in the HTTP POST body. Strings are length-delimited; uint32/enum values are varints. No outer length prefix is indicated by the client request path. The observed 118–123-byte body size is plausible for these populated fields, but an actual captured body is still needed to verify the exact values and all fields on the Pad 6.

### Confirmed response schema

`PlatformRegisterRes` (TypeDefIndex 5063):
- field 1: `success`, bool, wire type 0, tag `0x08`.
- field 2: `reason`, string, wire type 2, tag `0x12`.

A minimal success response is `08 01`. An optional reason is encoded as `12 <length> <UTF-8 bytes>`.

The existing server response builder `build_platform_register_response(True)` emits `08 01`; its field encoding matches the confirmed schema. The existing request parser's field-number mapping (1–8 above) also matches the confirmed schema. Therefore the field-number assumptions in the current server code are no longer guesses.

### Client request and post-registration path

- `UIModelLogin.RequestPlatformRegister` at RVA `0x00F56F20` constructs `PlatformRegisterReq`, populates nickname, access token, open ID, region, avatar ID, platform type, platform SDK ID and source, then calls the closed generic `HttpManager.RequestPost<PlatformRegisterRes>` at `0x01BACA40` (MethodInfo `0x02E08FA4`).
- Callback `UIModelLogin_RequestPlatformRegister_c_AnonStorey2___m__0` at RVA `0x00F605BC` receives `HttpErrorCode` and response object. The HTTP-success branch (error code zero) dispatches `PropID_RegisterSuccess = 0x100`, logs the callback-success path, and calls `UIModelLogin.RequestLogin` again at RVA `0x00F54744`.
- Therefore registration success is not the end of login: the client explicitly expects a follow-up `/MajorLogin` request, after which the ordinary login-success flow should proceed to the main game UI.
- The `PlatformRegisterRes.success` and `reason` getters exist at `0x024E9770` and `0x024E9780`. The getter-xref scan in analysis run #20 (ID `52739276021`, artifact ID `18236955707`) found zero direct call sites for either getter. The registration callback's visible success branch is keyed on `HttpErrorCode == 0`; do not assume it explicitly branches on the response `success` property without further proof. Inline field access or HttpManager deserialization/error behavior remains to be checked.
- The name-create click handler is `UIChangeNamePopupWindowController.OnConfirmClick` at RVA `0x01755F18`; further UI retry/randomizer path analysis is retained in run #21 (ID `52739568550`, artifact ID `18235823934`).

### Highest-priority server mismatch to verify

The current server source `docs/server/srv_139.py` handles POST `/PlatformRegister` only. The user relayed Claude's observation that the device/server log reports `/MajorRegister` as `UNKNOWN` with an empty reply. If that exact path appears in the raw server log, this is a direct route mismatch: the current handler is never entered, so neither the confirmed request parser nor the `08 01` response builder runs. The unknown-route fallback returns an empty body. This is the leading explanation for the failed name creation, not a field-number mismatch.

Do not implement a registration handler/alias until the exact request path and response/error behavior are confirmed from the actual run #177 server log or a fresh isolated trace. The existing `/PlatformRegister` handler and parser have not been changed in this investigation.

### Build / scope status

- No new APK was built after run #177.
- No registration handler, route alias, response, or graphics code was changed.
- Purchase/account/economy work remains deferred.
- Task status: first-login 404 path is device-confirmed; registration is still broken and under investigation; request/response field numbers are now code-confirmed.


## Latest checkpoint — High FPS investigation (2026-12-30)

Branch HEAD before this checkpoint: `98adee9cdeb802c5275f1c17703ab615733ef2da`.

The user requested continued analysis to expose and enable High FPS on the Xiaomi Pad 6. Do not start an APK build, apply a native patch, alter device identity, or change graphics settings without explicit approval. Research-only commits and analysis workflows are permitted.

Verified current repository state:
- Previous APK candidate workflow run #178, ID `52742823121`, completed successfully from source commit `39c4662166262f12e355a2364dd79c24f81654c5`.
- Its artifact is `legendary-barbosa-139-match-replay-candidate`, artifact ID `18236768340`, archive SHA-256 `ae4278519027ddefd8d1d6ba285bd9cc360cb658b4d7319d7fb8cdf3dd1e141e`. This is not a graphics-patched build.
- Analysis workflow run #22, ID `52763900320`, completed successfully from commit `0adc85dd4cd3906184d0a3a2f90a971a962d2b22`; artifact ID `18246941170`, archive SHA-256 `71be5217b10b2a66ec8c3e4102a6bd2a7af60ca779ab7d74b5803390b484b106`.
- Analysis workflow run #23, ID `52764670161`, is running from commit `98adee9cdeb802c5275f1c17703ab615733ef2da`. It expands ARM disassembly targets to include High FPS preference setter, quality setters/getters, UI toggle wiring, and frame-rate application. Check its final status and artifact before continuing.
- No graphics APK build or patch has been started by this investigation.

Confirmed High FPS logic from the exact 1.39 ARM disassembly:
- `GameSettingData.ShowHighFrameOption()` at RVA `0x0126F3F8` controls whether the High FPS row is visible. It returns false if the DevSpec whitelist manager/matching row is absent, or if the selected row's `bShowHighFramerateUI` at offset `0x28` is false. It does not consult the HighFPS PlayerPrefs key.
- `GameSettingData.HasHighFPSSetting()` at `0x0126F268` calls `PlayerPrefsUtil.HasKey("HighFPS", global=false)`; it checks preference existence, not device capability.
- `GameSettingData.GetHighFPSSetting()` at `0x0126F328` calls `PlayerPrefsUtil.GetInt("HighFPS", defaultValue=1, global=false)`. Enum values are `EHighFPS.On=0`, `Off=1`; missing key defaults Off.
- `GameSettingData.IsHighFramerate()` at `0x0126F0AC` has two branches:
  1. If HighFPS key exists, `GetQuality(true)` must equal `3` (enum `Ultra=3`) and `GetHighFPSSetting()` must equal `On=0`.
  2. If the key does not exist, it returns the matched whitelist row's `bEnableHighFramerateDefault` at offset `0x29`.
- User-observed Graphics UI on Pad 6 shows Ultra selected but High FPS row absent. Therefore UI visibility is blocked by the whitelist row/match, not by a missing HighFPS preference key. The selected Ultra label is consistent with the required internal quality enum 3, but a runtime enum read has not been captured.
- A forced-true return from ShowHighFrameOption would expose the row only; it does not itself create/set the HighFPS preference or prove the actual frame-rate application path.
- Whitelist row fields: model, OS, CPU, GPU, RAM range, quality/graphic level, `bShowHighFramerateUI`, `bEnableHighFramerateDefault`, `bEnableRTShadow`, `bEnableHDGraphics`. OnInit loads rows through ConfigDataManager.LoadCSVNoCache and selects a scored row using device model, processor type, graphics device name and system memory. The actual table rows are not present in repository source/artifacts currently inspected.
- Candidate 2019 flagship model strings `ASUS_I001D` and `SM-G975F` are not present in the available metadata/disassembly. Neither is confirmed whitelisted; do not recommend spoofing either until the actual table rows or live match result are known.

Run #22 added exact analysis targets for:
`GameSettingData_SetHighFPSSetting`, `GetQuality`, `SetQuality`, `GetGraphicQuality`, `GameFacade.SetFrameRate`, `UISettingController.OnUIInit`, `UISettingToggleGroup` callbacks, and `GraphicQualityConfigData` loading. Ghidra's pseudocode for several of these was unreliable (bad-instruction/context warnings), so prefer the exact Capstone ARM instruction listing in the next analysis artifact over those pseudocode fragments.

Next action:
1. Finish and inspect run #23's `139-login-graphics-disassembly.txt` for SetHighFPSSetting, SetQuality/GetQuality, GameFacade.SetFrameRate, and UISettingController/toggle callback instructions.
2. Establish the caller path that applies the frame rate and determine the actual FPS value for HighFPS=On.
3. Determine the whitelist CSV ResourceID and obtain the actual data rows if possible. Only then assess Pad 6 match and 2019 flagship spoof candidates.
4. If whitelist data cannot be recovered, prepare a minimal, isolated ShowHighFrameOption visibility patch plus a separate preference-setting strategy for user review. Do not apply or build until the user explicitly authorizes it.

Continuity: read this file and `LOCAL_MATCH_PROGRESS.md` from the latest branch HEAD on every new chat, then verify latest commits and Actions runs. This repository checkpoint can recover recorded state, but not unrecorded runtime/device observations.


## High FPS activation chain — confirmed 2026-12-30 (run #23)

Analysis workflow run #23 succeeded:
- Run ID `52764670161`, source commit `98adee9cdeb802c5275f1c17703ab615733ef2da`.
- Artifact ID `18246467272`, `139-feature-method-decompilation`, archive SHA-256 `944f101ad348009edfb7c97c96d481f33706386aceee3ae36b925cc784b2cfc6`.
- Exact Capstone ARM disassembly now includes `GameSettingData_SetHighFPSSetting`, `GameFacade_SetFrameRate`, `UISettingToggleGroup_OnValueChange`, and UI callback methods.

New confirmed behavior:
- `GameSettingData_SetHighFPSSetting(value)` applies frame rate by calling `GameFacade.SetFrameRate`: `EHighFPS.On=0` passes 60; `Off=1` passes 30.
- `GameFacade.SetFrameRate` accepts -1, 30, 60 or 90. For input 60, it reads the static `GameFacade.IsROGPhone` bool at field offset `0x78`. If false, it applies 60; if true, it upgrades the value to 90. It then calls Unity `Application.set_targetFrameRate` at RVA `0x01F487FC`.
- Therefore the real 90-FPS capability gate is `GameFacade.IsROGPhone`, not merely the HighFPS UI or the `bEnableHighFramerateDefault` whitelist flag. The flag's initialization is not yet known.
- `UISettingToggleGroup_OnValueChange` calls `PlayerPrefsUtil.SetInt` at `0x01A9BF48`, using the group's serialized `m_SettingKey` and selected content. This is the generic preference persistence path. `GameSettingData.SetHighFPSSetting` applies the frame rate; it does not itself write the HighFPS key in its short method body.
- The UI has distinct callbacks that call `SetHighFPSSetting(1)` for Off and `SetHighFPSSetting(0)` for On. The HighFPS group therefore persists the enum and applies 30/60/90 through the callback chain.
- `GameFacade.IsROGPhone` is a static bool at `GameFacade` field offset `0x78`. The exact static-constructor logic that sets it is the next key unknown.

The user-mentioned 2019 ROG Phone II profile (`ASUS_I001D`) is now a highly relevant candidate because the game's 90-FPS gate is explicitly named `IsROGPhone`; however, no model-string match or whitelist row is yet proven. Do not spoof it until the static constructor and actual whitelist data are checked.

### ROG detection follow-up in progress
- Added `GameFacade__cctor` at RVA `0x015FACF4` to the analysis targets.
- Analysis run #24, ID `52765786267`, started from commit `4307683da87d08d19216ac58e2db356bd22acb0c`.
- Analysis run #25, ID `52765799945`, started from commit `16dfb140dc40c0bd6a1cd0c96e2b4627357509a4`; this also includes Capstone disassembly target for the static constructor.
- Both runs were in progress at checkpoint time. Prefer run #25's Capstone output for exact instructions; verify its conclusion and artifact before further claims.

No graphics patch or APK build was started. Continue with static-constructor inspection, then determine whether `ASUS_I001D` sets IsROGPhone and whether a whitelist row also exposes the High FPS control.


## High FPS / ROG detection checkpoint — 2026-12-30 (run #25 reviewed)

- Current investigation branch: `feature/legendary-139-aux-tcp`.
- Branch HEAD before this documentation checkpoint: `0c0833cc56201851f397bd420c05744319881dbe` (two docs-only checkpoint commits after the analysis source commit).
- Analysis run #25: ID `52765799945`, source commit `16dfb140dc40c0bd6a1cd0c96e2b4627357509a4`, conclusion SUCCESS.
- Artifact: `139-feature-method-decompilation`, artifact ID `18247597766`, SHA-256 `d61bb60caadf01aa22fc95b1eb432404d498a1636071b9a08dfc339e952ee817`.
- Artifact was downloaded and inspected. It contains `139-login-graphics-disassembly.txt`, `types.cs`, and `metadata.json`; no raw APK or native ELF is in this artifact.

### New exact findings
- `GameFacade__cctor` at RVA `0x015FACF4` was disassembled from run #25. It initializes GameFacade static state, but the complete function contains no store to `IsROGPhone` at field offset `0x78`. Therefore the static constructor does **not** establish the ROG flag in this build; the previous plan to infer model matching from this constructor is disproven.
- `GameFacade.SetFrameRate(60)` at `0x015FA1AC` reads `GameFacade.IsROGPhone` at static field offset `0x78`: false applies 60; true upgrades to 90; then calls Unity `Application.set_targetFrameRate` at `0x01F487FC`.
- `GameSettingData.SetHighFPSSetting` at `0x01270D98`: enum On=0 selects 60 (then possibly 90 through IsROGPhone); Off=1 selects 30.
- `GameFacade.IsROGPhone` is a static bool field at offset `0x78` in TypeDefIndex 3473. Its writer/initializer is still unidentified.
- Metadata contains the string literal `ASUS_Z01QD` at virtual address `0x02E14C10`; no `ASUS_I001D` literal was found in the run #25 metadata. This is evidence that the binary knows the ASUS_Z01QD model string, but **not** proof that it controls `IsROGPhone` or that the 2019 ROG Phone II model will qualify.
- `DevSpecWhitelistData.SetupSortPriority` at `0x01E4BD18` rejects a row when its final priority is zero. An empty device-model field is not a universal wildcard: the empty-name fallback still requires a positive final score after optional CPU/GPU/RAM constraints.

### High FPS state, kept separate
- High FPS row visibility is controlled by the matching whitelist row's `bShowHighFramerateUI` at offset `0x28`; a missing PlayerPrefs key does not hide the row.
- When HighFPS preference exists, actual enabled state requires Quality enum 3 (Ultra) and HighFPS enum On=0. If the preference is absent, the matched row's `bEnableHighFramerateDefault` at offset `0x29` supplies the default.
- The Pad 6 observation remains: Ultra selected, High FPS row absent. The exact matched whitelist row and live preference state are not recovered, so no Pad 6 runtime return values are claimed.

### Exact next work
1. Locate all code references to the `ASUS_Z01QD` string literal and identify the method that writes `GameFacade.IsROGPhone`; do not assume the static constructor does it.
2. Recover the `CONFIG_DEVICE_SPEC_WHITELIST` CSV/config resource and inspect actual candidate rows, especially Pad 6 and ASUS models. The row schema and matching logic are known, but no row has yet been recovered.
3. Trace whether the 2019 ROG Phone II profile can make the ROG flag true; do not recommend spoofing until both the flag-setting code and whitelist row are confirmed.
4. Keep the eventual visibility fix separate from actual FPS activation. Do not patch, spoof, change PlayerPrefs, or build an APK without explicit user approval.

No source/game code was changed, no native patch was applied, and no APK build was started in this checkpoint. The only pending repository changes are these Markdown progress updates.


## ROG 90-FPS detection — next trace point (2026-12-30)

Run #25 completed successfully:
- Run ID `52765799945`, source commit `16dfb140dc40c0bd6a1cd0c96e2b4627357509a4`.
- Artifact ID `18247597766`, archive SHA-256 `d61bb60caadf01aa22fc95b1eb432404d498a1636071b9a08dfc339e952ee817`.
- It includes exact Capstone ARM disassembly of `GameFacade__cctor` at `0x015FACF4`.

Static constructor finding:
- `GameFacade__cctor` initializes several other static fields, including offsets `0x04`, `0x08`, `0x0C`, `0x10`, `0x58`, and `0x5C`.
- It does **not** write `GameFacade.IsROGPhone` at static field offset `0x78`.
- Therefore the 90-FPS flag is set elsewhere (or remains false if no other writer runs). The cctor does not establish ASUS model detection.

New candidate discovered in metadata:
- `VibrateManager.isAsusRogPhone()` at RVA `0x01A58034`.
- `VibrateManager.Awake()` at RVA `0x01A57958`.
- These are the only explicit ROG-detection method names found in the 1.39 method inventory. They are now included in the Capstone target list.
- Research workflow run #26, ID `52767467723`, is queued from commit `8332173e2dce2cc84c2569d4f762f8efc16b187e`; inspect its artifact for the ROG detector implementation and direct callers. A related spawn-inspection run #158, ID `52767467634`, was also queued by the analysis-script path trigger; it is not a graphics build.

Next: inspect `VibrateManager.isAsusRogPhone()` and `Awake()`, then determine whether that result is copied into `GameFacade.IsROGPhone`. If not, scan all code references/writers to the GameFacade static field at offset `0x78`. Do not claim ASUS_I001D spoofing works until the actual comparison is confirmed.

No graphics patch, device spoof, PlayerPrefs modification, or APK build has been applied.


## Follow-up static scan checkpoint — 2026-12-30 (run #28 complete; #29 running)

- Branch at this checkpoint: `feature/legendary-139-aux-tcp`; source-analysis script commit before this docs update: `dda866340eeeb8813efc5a204544917e59d9d204`.
- Run #28, ID `52767653169`, source commit `18d600ead7da2f2ea0bbc4591448c2dc18c719fa`, SUCCESS. Artifact ID `18248086595`, name `139-feature-method-decompilation`, SHA-256 `9ccb275509bb4174f623a93fda27014d071fcdfa463f50cadaabc321bb46a188`.
- Run #28's first string-reference scanner found no direct ARM PC-relative literal-slot references to `ASUS_Z01QD`, `ASUS_I001D`, or `GameFacade__TypeInfo`. This is a limitation of the simple scanner, **not** proof that the binary has no references: IL2CPP string and type metadata can be accessed through metadata-usage indirection.
- Updated `tools/disassemble_139_methods.py` to additionally scan the full ARM .text for `STRB` and `STR` instructions whose memory displacement is `0x78`, and report the containing method names/addresses. This is a candidate-writer search for `GameFacade.IsROGPhone`; offset-only matches can include unrelated classes and must be filtered by method context.
- Run #29, ID `52768498543`, source commit `dda866340eeeb8813efc5a204544917e59d9d204`, is currently in progress. It is the analysis-only scan for all offset-`0x78` stores. It is not an APK build.

### Current verified FPS logic (unchanged)
- High FPS menu visibility still depends on the matched whitelist row's `bShowHighFramerateUI` flag (offset `0x28`).
- Selecting HighFPS On (enum 0) applies 60 FPS; if `GameFacade.IsROGPhone` is true, `SetFrameRate(60)` upgrades to 90. Off (enum 1) applies 30 FPS.
- Ultra quality (internal enum 3) is also required for `IsHighFramerate()` when the HighFPS preference key exists.
- The Pad 6's live row, preference values, and `IsROGPhone` runtime value remain unmeasured. No model spoof or patch has been applied.

### Next actions
1. Review run #29's offset-`0x78` store list; identify likely GameFacade static-field writer(s) and add those methods as precise disassembly targets.
2. Improve reference resolution for the `ASUS_Z01QD` literal through IL2CPP metadata-usage indirection or Ghidra references; do not interpret run #28's zero direct hits as absence.
3. Recover the device whitelist data resource/table and verify the Pad 6 / ASUS rows and their capability flags.
4. Only after evidence is complete, propose the minimal visibility change and a separate activation test. No patch, preference edit, spoof, or APK build without explicit approval.

No game source or APK was modified. The new script change is research tooling only. The run #29 analysis result is pending.


## ROG flag investigation update — run #26 and scanner repair

Run #26 completed successfully:
- Run ID `52767467723`, source commit `8332173e2dce2cc84c2569d4f762f8efc16b187e`.
- Artifact ID `18248207808`, SHA-256 `14ed4b2e9d109f5d175476ed3d6eaa2fc5da3268a2c05fe46619be91b105893a`.

New exact method findings:
- `VibrateManager.Awake()` at `0x01A57958` only stores the current VibrateManager instance into its own static `m_Instance` field at offset `0x00`. It does not set GameFacade.IsROGPhone.
- `VibrateManager.isAsusRogPhone()` at `0x01A58034` does not call SystemInfo, compare a model string, or perform device detection. It reads a boolean from a class static-fields block at offset `0x78` and returns it. Since `GameFacade.IsROGPhone` is also at offset `0x78`, this is likely a getter for that flag, but the class type-info pointer used by this method still needs confirmation.
- Therefore `isAsusRogPhone()` is not the missing model-detection/setter path. The actual writer of `GameFacade.IsROGPhone` remains unknown.
- The method inventory includes `PlatformUtility_Android_GetBuildDevice` at `0x01A97360` and metadata string literal `ASUS_Z01QD`; the ROG model comparison path still needs exact reference resolution. `ASUS_I001D` was not found in the run #25 metadata.

Scanner workflow status:
- Run #29 (`52768498543`) failed because the new global offset-`0x78` scan used `arm` before the Capstone decoder was initialized.
- Run #30 (`52768742989`) failed for the same ordering issue.
- Fixed in script commit `0fc262a4b162a6de46d406aa70a557ab943d9714`: moved the global store scan after ARM decoder setup and method-index initialization.
- Run #31, ID `52769374430`, is the validation run for that fix and was in progress at checkpoint time. Check its conclusion and artifact. This is analysis-only; no APK build.

Next:
1. Inspect run #31's global `STRB/STR` offset-`0x78` method list.
2. Confirm which class static-fields block `VibrateManager.isAsusRogPhone()` reads by resolving its PC-relative type-info reference.
3. Identify any actual writer to GameFacade.IsROGPhone, then inspect its device-model logic and the `ASUS_Z01QD` literal reference.
4. Keep High FPS UI visibility, HighFPS preference, and the ROG 90-FPS upgrade as separate gates. Do not spoof, patch, change preferences, or build until the user explicitly approves.

No native patch or graphics APK build has been applied.


## ROG writer-scan repair checkpoint — 2026-12-30

- Run #29 (ID `52768498543`, source `dda866340eeeb8813efc5a204544917e59d9d204`) failed during the analysis script, not during input retrieval or Il2CppInspector generation. Exact traceback: `UnboundLocalError: cannot access local variable 'arm' where it is not associated with a value` at the new global STRB/STR scan.
- The runner successfully downloaded the actual Research-release inputs: `libil2cpp.v7a.so` (47 MB) and `global-metadata.dat` (12 MB). So raw ELF and metadata are available in CI even though the earlier local ZIP artifact only contained reports.
- Fixed the scan ordering in `tools/disassemble_139_methods.py`: the global ROG-field scan now runs after Capstone ARM decoder initialization and method-address indexing; initialized the early `method_by_start` lookup before it is used.
- Triggered analysis reruns through script/workflow-path commits. Run #33 (ID `52769923768`, source `c0d972501b05294ad66401eb6f2f64f7905ea3a9`) and run #34 (ID `52769959927`, source `48f5a37a4aafe51884704a7c60fff281d7454a2d`) were both observed in progress at checkpoint time, currently in the Il2CppInspector build step. They are duplicate analysis-only runs; do not start additional duplicate runs until they report.
- Latest branch HEAD observed: `48f5a37a4aafe51884704a7c60fff281d7454a2d`.

### Important technical status
- The failed run #29 did not produce an artifact; its failure is fixed at the script-order level but the corrected full scan is not yet validated.
- Run #28's zero direct PC-relative references to ASUS strings/type-info was inconclusive because IL2CPP metadata-usage indirection may mediate references.
- The full offset-`0x78` STRB/STR scan is a candidate list only; offset matches must be tied to the correct GameFacade static-fields base before asserting a writer to `IsROGPhone`.
- No device whitelist rows have yet been recovered. No evidence yet that `ASUS_I001D` (ROG Phone II) or `ASUS_Z01QD` (ROG Phone 1) is a supported row, or that model spoofing would change Unity's model identity as required.
- No patch, spoof, PlayerPrefs edit, or APK build has been performed.

### Next steps
1. Wait for run #33/#34 to complete; inspect job logs and artifact, especially the global stores section and ASUS/type-info xrefs.
2. If the scan succeeds, classify each candidate writer by the class static-fields pointer setup, then follow the ASUS model comparison branch to the store.
3. Locate/recover `CONFIG_DEVICE_SPEC_WHITELIST` data and inspect the exact Pad 6 and ROG candidate rows/flags.
4. Continue separating menu visibility, stored selection, quality-level gating, and actual target frame-rate logic. Do not patch/build until the user explicitly approves.

## Corrected ROG scan results — 2026-12-30

The corrected analysis workflows completed:
- Run #31: ID 52769374430, source commit 0fc262a4b162a6de46d406aa70a557ab943d9714, SUCCESS. Artifact ID 18248683726, SHA-256 7adcf11bb623befd4331091f903c4e2cfff2483044630153673c4ca786af9863.
- Run #33: ID 52769923768, source commit c0d972501b05294ad66401eb6f2f64f7905ea3a9, SUCCESS.
- Run #34: ID 52769959927, source commit 48f5a37a4aafe51884704a7c60fff281d7454a2d, SUCCESS. Artifact ID 18248722319, SHA-256 9c48816fb20276b8147ec79e6ad524144d291b51048faa01dc7cd1466b6e9870.

Run #31/#34 scan interpretation:
- The global linear .text scan reported zero STRB/STR instructions at displacement 0x78. This is not evidence that the field has no writer: linear decoding across ARM code plus inline literal/data pools loses instruction alignment and misses instructions.
- The method-aware scan across GameFacade/PlatformUtility/VibrateManager/GameConfig methods found only unrelated offset-0x78 stores:
  - PlatformUtility_Android_OnRequestPermissionsResult: str r2, [sp, #0x78] (stack local).
  - PlatformUtility_Android_GetBuildManufacturer: strb r1, [r0, #0x78] (object field; not proven to be GameFacade static storage).
  - GameConfig_get_LocalNotifyLogVerbose: strb r1, [r0, #0x78] (object field; not proven to be GameFacade static storage).
- The simple PC-relative literal-slot scanner still found no direct references to ASUS_Z01QD, ASUS_I001D, or GameFacade__TypeInfo. This is inconclusive because IL2CPP metadata-usage indirection and PC-relative LDR + ADD PC sequences are not resolved by that scanner.
- No GameFacade.IsROGPhone writer has been identified yet. VibrateManager.isAsusRogPhone() reads a static boolean at offset 0x78; its class type-info pointer still needs resolution before declaring it a getter for the GameFacade field.

Next research step:
1. Replace the linear reference scan with a method-aware scan over metadata method starts. Resolve PC-relative LDR Rt, [PC, #imm] followed by ADD Rd, PC, Rt to actual type-info addresses, using decrypted .text bytes for literal pools.
2. Find all methods referencing GameFacade__TypeInfo; inspect those methods for stores to static-field offset 0x78. This should confirm whether any managed method sets GameFacade.IsROGPhone.
3. Use the same method-aware scan to locate direct uses of the ASUS_Z01QD string if possible, then inspect the exact model comparison.
4. Continue to recover CONFIG_DEVICE_SPEC_WHITELIST rows; no Pad 6 or ASUS row values have been recovered.

Latest branch HEAD before this docs checkpoint: 40e07a190ddc4ca073aa9a22fbec1395263f082d. No graphics APK build, native patch, device spoof, or PlayerPrefs edit has been performed.

## Method-aware ROG reference scan — in progress

- Implemented in script commit ab407836afd532d10529fa566cbac12879d92d69.
- The revised scanner checks metadata method starts individually, resolves ARM PC-relative LDR + ADD PC sequences using decrypted .text literal-pool bytes, and looks for references to GameFacade__TypeInfo / ASUS model literals. It then checks methods referencing GameFacade type info for reads/writes at static-field offset 0x78.
- Analysis run #35: ID 52771150537, source commit ab407836afd532d10529fa566cbac12879d92d69. It was still in progress at checkpoint time; verify final status and artifact before drawing conclusions.
- This is analysis-only. No game source, APK, native patch, device identity, or PlayerPrefs has been modified.
- Current next step: inspect run #35 output for (a) whether VibrateManager.isAsusRogPhone and GameFacade.SetFrameRate resolve to the same GameFacade__TypeInfo pointer, and (b) any methods storing to GameFacade static offset 0x78. If none, investigate native/SDK field initialization or conclude the 90-FPS flag may be externally set/unset.

## Method-aware scan refinement — 2026-12-30

- Run #35 completed successfully: ID 52771150537, source commit ab407836afd532d10529fa566cbac12879d92d69, artifact ID 18248538402, SHA-256 1e3b487d91b1f3e79d73d208525fe1847cc8b10f42f8da4b4b4ed74da736567e.
- It scanned 160,794 method starts, but found no references. This result was inconclusive: the ARM pattern uses a PC-relative offset plus a separately loaded global metadata base (LDR offset; LDR base; ADD PC+offset; LDR [base,offset]). The first method-aware scan computed only PC+offset and did not add the global base.
- Corrected in script commit 0fc84055191fdcb63abe08bfc2603f6e3ccfce67: the new scanner resolves both the PC-relative offset and the separately loaded global base, then checks the resulting metadata slot and its loaded pointer against GameFacade__TypeInfo and ASUS string-literal addresses. It inspects methods referencing GameFacade type info for reads/writes at offset 0x78.
- Analysis run #37, ID 52772024234, source commit 0fc84055191fdcb63abe08bfc2603f6e3ccfce67, is in progress. Inspect its artifact before drawing conclusions.
- No game patch, device spoof, PlayerPrefs edit, or graphics APK build has been performed.


## 2026-12-30 continuation checkpoint — ROG flag + waiting-island avatar chain

### High-FPS / ROG flag findings

- Analysis run #35 (ID `52771150537`, artifact `18248538402`, SHA-256 `1e3b487d91b1f3e79d73d208525fe1847cc8b10f42f8da4b4b4ed74da736567e`) completed successfully. It improved per-method instruction alignment, but its first metadata-usage resolver still did not follow the IL2CPP indirection far enough.
- Analysis run #36 (ID `52771893003`, artifact `18250317304`, SHA-256 `d68245c7ce9031dca7fd99d1280d85e98b2a3e309143a89b673e130ce1060ca0`) completed successfully. Method-aware scanning covered 179,697 method starts and found 138 STRB stores across 136 methods and 511 STR stores across 454 methods at displacement `0x78`. Most are ordinary instance-field or stack accesses; this raw offset alone cannot identify the GameFacade static field writer.
- Analysis run #37 (ID `52772024234`, source commit `0fc84055191fdcb63abe08bfc2603f6e3ccfce67`, artifact `18249747512`, SHA-256 `854d9410959b6f7b1be1447a0c74e1cc042458546842978320c7075d2fa19652`) completed successfully and resolved IL2CPP metadata-usage indirection. The GameFacade type-info pointer is reached through metadata slot `0x02D2970C`, which loads `0x02DF6C1C`.
- `GameFacade_SetFrameRate` at `0x015FA1AC` and `VibrateManager_isAsusRogPhone` at `0x01A58034` both reference that same `GameFacade__TypeInfo`; both read the bool at GameFacade static-fields offset `0x78`. The ROG getter is therefore confirmed as a reader of `GameFacade.IsROGPhone`.
- `GameFacade__cctor` at `0x015FACF4` writes static fields at offsets `0x04, 0x08, 0x0C, 0x10, 0x58, 0x5C`, but does not initialize `IsROGPhone` at `0x78`.
- The method-aware stores and GameFacade-reference cross-check have not identified a managed writer for `GameFacade.IsROGPhone`. The remaining candidates are indirect/reflection/native/external initialization or a flag that remains false in this build. This is unresolved, not proof that the flag is permanently false.
- `ASUS_Z01QD` exists as a metadata string; no direct code reference has been established. `ASUS_I001D` was not found. Do not spoof either model or patch the flag based on current evidence.

### Waiting-island / character creation findings

- Spawn analysis runs #166 (ID `52771150546`) and #167 (ID `52771892953`) completed successfully. Run #167 artifact `18250316738`, SHA-256 `7cf77716324eb1449c186ad124848de32954d1f1cc36d194cd1dad40a578e340`.
- Exact local-player chain in 1.39:
  `ClientScene.OnObjectSpawn` → spawn payload / identity handling → owner resolution and `NetworkIdentity.SetLocalPlayer` → `ClientScene.InternalAddPlayer` → `PlayerSetup.OnStartLocalPlayer` → `PlayerSetup.CallCmdCreateChar`.
- `CallCmdCreateChar` checks `NetworkClient.active` and server state. A client sends the command through `NetworkBehaviour.SendCommandInternal`; the server-side path calls `CallRpcCreateChar`, which serializes the RPC through `SendRPCInternal`.
- `PlayerSetup.RpcCreateChar` creates the avatar GameObject, initializes `UMAAvatarBase`, creates a `UMADynamicCharacterAvatarRecipe`, obtains `UMAContext`, and registers `PlayerSetup.UMAFinished` with `UMAData.OnCharacterCreated`.
- `PlayerSetup.UMAFinished` is the post-UMA callback: it configures the CharacterController, enables the relevant behaviour, loads/instantiates a resource, and parents the resulting object. A missing command/RPC, missing UMA component/context, or callback not firing can each break the visible-character path; none is yet confirmed as the actual runtime failure.
- `PlayerNetwork.InitProperties` separately applies network position/rotation and avatar properties through `AvatarManager.SyncAvatarProperties`, with later visibility/state calls. This is another required branch to compare against the local-player creation chain.
- `ArenaPlayerManager.CreatePlayers` creates arena NPCs from `ArenaNPCSuitData` and delegates to `ArenaNPCPlayer.CreatePlayer`; that path instantiates NPC resources and registers an UMA completion callback. Keep this distinct from the local player's `PlayerSetup` path.
- `GameFacade.LoadMPWaitingGame` itself is not the character-spawn routine; its direct calls concern animation config, flip-card UI, optional-download pause, and a helper constructor.
- Prior runtime evidence from six traces: `WaitingResponseHandler` constructor/Init ran, `PlayerSpawnRegion` constructors ran, a decrypted lobby buffer contained repeated 1,420-byte player records including the string `NeymarBBJr`, but no `PlayerSpawnPoint` constructor was observed. This proves player data reached a decrypted application buffer, not that a character was instantiated. Constructor absence is not conclusive if the probe attached after scene construction.
- Existing `tools/frida_spawn_probe_139.js` already hooks ObjectSpawn/Owner messages, ApplySpawnPayload, CheckForOwner, SetLocalPlayer, OnStartClient, InternalAddPlayer, PlayerSetup command/RPC/UMA callbacks, Player.CreatePlayer, and PlayerNetwork.InitProperties. A fresh run of this probe is the runtime discriminator; the old logs do not yet establish which gate failed.

### Current analysis queue / next steps

- Commit `26990f473720d303b768ef0c3973276577347c2e` adds `ArenaPlayerManager_Start`, `ArenaPlayerManager_OnUmaDCReady`, and NPC UMA lifecycle methods to the disassembly targets.
- Commit `ce3efadaf6a11f76122cf8891cfacca92bd66848` adds `PlayerSetup`, `ArenaPlayerManager`, `ArenaNPCPlayer`, `EPPlayerInfo`, and UMA type layouts to the selected type extractor.
- At this checkpoint, analysis run #38 (ID `52773276371`), spawn run #169 (ID `52773276350`), and spawn run #170 (ID `52773303030`) are in progress/queued against those commits. Check status and inspect artifacts before launching another duplicate.
- No APK build, game patch, PlayerPrefs edit, or device-model spoof has been performed.


## 2026-12-30 continuation checkpoint — spawn chain and generic UMA resolution

### Completed spawn analyses

- Run #169 (ID `52773276350`, artifact `18249364238`, SHA-256 `dde0e404bc213edeb72aaf70c728bc487f7fd052edf12fdbe25c9b63172eba24`) completed. It added disassembly for `ArenaPlayerManager.Start`, `OnUmaDCReady`, `ArenaNPCPlayer.UpdateTopPlayerAvatar`, and `RerenderAfterUMAChanged`.
- Run #170 (ID `52773303030`, artifact `18250662903`, SHA-256 `c66e7fb9ddcf911c29a7cc3e4a55b9c4773b082f8da5aedad0660b26530cd8e9`) completed and extracted the missing PlayerSetup/UMA layouts.
- Run #171 (ID `52774621608`, artifact `18251201311`, SHA-256 `be150c3fb5b4b653d001acc1c35ddd79be8b73cf04d47cd06016d520a1438dde`) completed. Generic MethodInfo resolution confirms `PlayerSetup.UMAFinished` uses `GameObject.GetComponent<UMADynamicAvatar>()` and `GameObject.AddComponent<CharacterController>()`. The generic call body address alone is shared by many types; use the MethodInfo resolution, not the first generic-method label from metadata.

### Exact type and event details

- `PlayerSetup` (TypeDefIndex 9269): `animController` field `0x1C`, `thisUMA` GameObject field `0x20`, command hash `0x00`, RPC hash `0x04`.
- `PlayerSetup.RpcCreateChar` creates a GameObject and stores it in `thisUMA` at `[this+0x20]`. It adds a dynamic UMA avatar component, calls `UMAAvatarBase.Initialize`, assigns `animController`, creates `UMADynamicCharacterAvatarRecipe`, loads the supplied saved-player recipe, and registers the `UMAFinished` callback on UMA data. The shared generic AddComponent/GetComponent instantiations in this method are not yet fully resolved; run #172 expands the scan past the first 0x100 bytes.
- `PlayerSetup.UMAFinished` first checks `thisUMA != null`; it then gets the `UMADynamicAvatar`, adds a `CharacterController`, sets radius/height/center from UMA data, enables the relevant behaviour, and instantiates/parents the visual resource. If `thisUMA` is null or the UMA completion event never fires, this callback exits or never runs.
- `UMAData.CharacterCreated` event is at instance offset `0x44`; UMA data also has `umaRoot` at `0x50`, `umaRecipe` at `0x54`, and renderer at `0x0C`.
- `UMAContext.Instance` is static offset `0x00`; its `dynamicCharacterSystem` field is `0x0C`, race library `0x10`, slot library `0x14`, overlay library `0x18`. Metadata contains explicit UMA failure strings for missing UMAData, missing generator/recipe/race, empty recipe slots, absent DynamicCharacterSystem, and missing race data. These are candidate failure signatures, not evidence that any one occurred at runtime.
- `ArenaPlayerManager` has `m_Created` at `0x0C` and `m_SpawnPoints` at `0x10`. `Start` resets the guard and registers `OnUmaDCReady` with `BaseGame.GameEventDispatcher` for event ID `0x250`. `OnUmaDCReady` returns if already created; otherwise sets `m_Created = true` and branches directly to `CreatePlayers`. This creates arena NPCs from `EPPlayerInfo`, not the local network player's PlayerSetup avatar.
- `EPPlayerInfo` fields: userID `0x08`, playerID `0x10`, playerName `0x14`, badgeCount `0x18`, isAI `0x1C`, avatarData `0x20`.
- `PlayerRoundSpawnPoints` stores RoundId `0x0C`, TeamIndex `0x10`, RoundSpawnPoints list `0x14`, and spawn-type enum `0x18` (PVE/CS/None). `PlayerSpawnPoint` itself has no fields and only an 8-byte trivial constructor; absence of that constructor in an earlier Frida trace is weak evidence and must not be treated as proof that no spawn point exists.
- `WaitingResponseHandler` only tracks pending string IDs; its constructor/Init firing is not proof that a network player GameObject was spawned.

### Next diagnostic gates

1. Confirm owner resolution and `NetworkIdentity.SetLocalPlayer` actually lead to `PlayerSetup.OnStartLocalPlayer`.
2. Record the saved-player string length and network ID passed from `OnStartLocalPlayer` into `CallCmdCreateChar`.
3. Confirm client command reaches server, server invokes `CallRpcCreateChar`, and client enters `RpcCreateChar`.
4. Confirm `thisUMA` is assigned, UMAData exists, and `OnCharacterCreated` fires into `UMAFinished`.
5. If UMA completion fires but the model remains invisible, compare `PlayerNetwork.InitProperties`, avatar property sync, and visibility/camera state.

- Run #172 (ID `52775486577`) completed successfully; its exact generic MethodInfo findings are recorded in the 2026-12-30 follow-up checkpoint below. Run #40 (ID `52775486590`) also completed successfully.
- No APK build, game patch, PlayerPrefs edit, or device-model spoof has been performed.


## 2026-12-30 follow-up — exact generic components and saved-player source

- Run #172 (ID `52775486577`, artifact `18251496697`, SHA-256 `480c989e850649b3e302ec1ff4dac53e0431fa8ba4dd99d012f0cc4b0d34f055`) completed successfully.
- `PlayerSetup.OnStartLocalPlayer` references `MenuScript__TypeInfo` and reads the first MenuScript static field at offset `0x00`; that value is passed as the `savedPlayer` string to `CallCmdCreateChar`. The same method obtains the network identity ID and converts it to the uint command argument; the helper at `0x00F0715C` is not yet symbol-resolved.
- `PlayerSetup.RpcCreateChar` generic instantiations are now confirmed: `GameObject.AddComponent<UMADynamicAvatar>()` and `GameObject.GetComponent<UMAData>()`.
- `PlayerSetup.UMAFinished` generic instantiations are confirmed: `GameObject.GetComponent<UMADynamicAvatar>()`, `GameObject.AddComponent<CharacterController>()`, and `GameObject.GetComponent<PlayerController>()`.
- `ArenaNPCPlayer.CreatePlayer` uses `GameObject.GetComponent<AvatarManager>()`; `ArenaPlayerManager.CreatePlayers` uses `GameObject.AddComponent<ArenaNPCPlayer>()`. This confirms the arena NPC avatar setup is a distinct path from the local PlayerSetup avatar.
- `PlayerSetup.OnStartLocalPlayer` reads MenuScript static data, so the next type-layout artifact must identify the exact MenuScript field name and type. This will tell us whether the string is directly the saved avatar recipe or a related player-data field.
- Run #173 (ID `52776520191`) adds disassembly for `UMAAvatarBase.Initialize`, `UMAContext.FindInstance/Validate`, `UMADynamicAvatar.Awake`, `UMADynamicCharacterAvatarRecipe.Load`, and UMA completion events.
- Run #174 (ID `52776550639`) adds type layouts for `MenuScript`, `DynamicCharacterSystemBase`, `RaceLibraryBase`, `SlotLibraryBase`, `OverlayLibraryBase`, `UMAGeneratorBase`, and related UMA dependencies.
- At this checkpoint, #173 and #174 are running; do not launch duplicate analysis runs. No APK build, game patch, PlayerPrefs edit, or device-model spoof has been performed.


## 2026-12-30 V6 continuation — full-method ROG reference scan queued

- Verified branch: `feature/legendary-139-aux-tcp`. Before this research change, branch HEAD was `858ff0730af2ccd73046d361ddea176368cc52af`; latest verified analysis runs #37 (ID `52772024234`) and #40 (ID `52775486590`) both completed successfully. Run #40 artifact `18252265306`, SHA-256 `a74a81d1fecdc8b01541584b8c1523d0d81fbee6099b0b1b405036419f4e4fff`.
- Run #40 reconfirmed that `GameFacade.SetFrameRate` and `VibrateManager.isAsusRogPhone` resolve to the same `GameFacade__TypeInfo` pointer (`0x02DF6C1C)); both read `GameFacade.IsROGPhone` at static-fields offset `0x78`. The static constructor does not write that field. The method-aware xref report shows no identified writer; offset-only stores remain false positives unless their base is proven to be GameFacade static storage.
- The run #40 reference resolver only scanned the first `0x100` bytes / 48 instructions of non-target methods. That made zero ASUS literal hits inconclusive for longer methods. Updated `tools/disassemble_139_methods.py` to scan complete metadata-bounded method bodies, record direct PC-relative literal references as well as metadata-usage indexed references, and include Android BuildDevice/BuildModel/Manufacturer/Brand plus Unity device-model/CPU/GPU/RAM getter methods as explicit targets.
- Research-only commit: `0693acc8e2b4633de84cfb1c7fcda11a000cbc5e` — “Scan complete 1.39 methods for ROG model and type references”. This modifies analysis tooling only. No APK build, native patch, model spoof, PlayerPrefs edit, or graphics setting change.
- Actions lookup for the new commit currently returns no associated workflow run, so the revised scan has not yet been validated. Do not treat it as a result. No duplicate analysis run is known to be active from the returned run data.
- Exact next action: execute the existing “Analyze 1.39 login registration and graphics gates” workflow on commit `0693acc8e2b4633de84cfb1c7fcda11a000cbc5e`; inspect its artifact for ASUS literal references, the method(s) that set `GameFacade.IsROGPhone`, and the full xref/store context. If the workflow is not automatically triggered, use GitHub Actions workflow dispatch. After that, recover the `CONFIG_DEVICE_SPEC_WHITELIST` resource rows and distinguish the Pad 6 visibility flag from the ROG 90-FPS flag.


## 2026-12-30 V7 — graphics gate scan completed; exact ROG writer follow-up running

- The corrected full-method scanner commit `0693acc8e2b4633de84cfb1c7fcda11a000cbc5e` did trigger the existing workflow. Run #42 (ID `52777493961`) completed successfully against that exact commit; artifact ID `18251769733`, SHA-256 `e19b225ae5819b1e56cb1eba2f313dfce008fce0c254c42d094490568b25baa4`. All 11 job steps passed, including complete Il2CppInspector metadata generation, Ghidra mapping, and the revised full-method disassembly.
- Run #42 finds the exact ASUS literal `ASUS_Z01QD` referenced from `COWGameEntry_Awake` at method address `0x01E3CE54`. That method contains a byte store at `0x01E3D790` to `[r0+0x78]`. This is a strong candidate for the ROG flag writer, but the register/base provenance still needs confirmation; do not yet call it proven to be `GameFacade.IsROGPhone`.
- `VibrateManager_isAsusRogPhone` and `GameFacade_SetFrameRate` both read the same GameFacade static storage at offset `0x78` (previous run #40 pointer correlation). The broad offset-only store inventory has 138 STRB candidates across 136 methods, so it is not sufficient by itself to identify the true writer. Run #42's metadata-usage scan ties `COWGameEntry_Awake` to both the ASUS literal and GameFacade type info; run #44 now adds full disassembly of `COWGameEntry_Awake` to prove or reject the store's base.
- Confirmed `DevSpecWhitelistData` layout: `strDeviceName` 0x0C, `strOS` 0x10, `strCPU` 0x14, `strGPU` 0x18, `uRAMRange` 0x1C, quality 0x20, graphic level 0x24, `bShowHighFramerateUI` 0x28, `bEnableHighFramerateDefault` 0x29, RT shadow 0x2A, HD graphics 0x2B. This proves the UI-visibility flag and default-enable flag are separate fields. It does not yet reveal the Pad 6 row or prove a 90-FPS entitlement.
- Run #42 artifact includes the exact metadata and full report; whitelist data rows themselves are not present in this artifact. Need locate the resource/CSV payload from the Research release or app resource pack before asserting a Pad 6 match.
- Follow-up research-only commit `c7506e7aa36f27c9415655b279cd80203ec426fe` adds `COWGameEntry_Awake`, `DevSpecWhitelistData_ParseData`, and `DevSpecWhitelistData_SetupSortPriorityForItems` as explicit disassembly targets. Its workflow run #44 (ID `52778899594`) is in progress; do not start a duplicate scan. Related spawn inspection run #179 is also in progress.
- No APK build, game patch, device spoof, PlayerPrefs edit, or graphics setting change has been performed. Primary performance target remains stable 60 FPS; do not pursue a 90-FPS modification unless device eligibility and stability are established from the whitelist and code path.


## 2026-12-30 follow-up — MenuScript recipe handoff and final ROG cross-check

### Saved-player recipe source is now identified

- Spawn run #177 (ID `52778004905`, artifact `18252263561`, SHA-256 `9875d21b6d607b3a1b67a8c67892ec0776b5ee0950d5c82ff8a568490156dd82`) completed successfully.
- `MenuScript` has static string `umaString` at offset `0x00` and static `this` at offset `0x1C`.
- `MenuScript.Start` (`0x01B60A58`) finds/caches the MenuScript instance in the static field at `0x1C`.
- `MenuScript.Update` (`0x01B60B18`) handles the menu/start condition and calls `MenuScript.SaveAndStart` (`0x01B60D5C`).
- `SaveAndStart(selectedChar)` gets `UMAAvatarBase` from the selected character, creates `UMADynamicCharacterAvatarRecipe`, loads it using the avatar's UMA recipe and context, reads the resulting recipe string at recipe offset `0x3C`, and stores it into `MenuScript.umaString` at static offset `0x00`. It then calls the network manager start method through the cached MenuScript instance.
- `PlayerSetup.OnStartLocalPlayer` reads `MenuScript.umaString` and passes it as `savedPlayer` into `CallCmdCreateChar`. This is the same value later copied into the remote/local player's UMA recipe.
- Therefore the saved recipe is not produced by the waiting-room network record. It is prepared by the menu's selected-character `SaveAndStart` path. If that method never runs, or if its selected avatar/context/recipe is invalid, `MenuScript.umaString` can be null/empty; `UMADynamicCharacterAvatarRecipe.Load` explicitly returns early for an empty recipe string. This is now the leading testable hypothesis for the missing character, not yet a confirmed runtime cause.
- The exact generic instantiation in `SaveAndStart` is `GameObject.GetComponent<UMAAvatarBase>()` (MethodInfo `GameObject_GetComponent_190`), confirming it serializes the selected avatar's base recipe.

### UMA prerequisites confirmed from native flow

- `UMAAvatarBase.Initialize` attempts to obtain `UMAContext` through `UMAContext.FindInstance`, ensures a `UMAData` component exists, and resolves an `UMAGeneratorBase`. Missing context/data/generator takes an error path.
- `UMAContext.Start` resolves race, slot, and overlay libraries and sets `UMAContext.Instance`; `UMAContext.ValidateDictionaries` checks the libraries. `UMAContext.dynamicCharacterSystem` is a separate required field used by packed DCS recipe loading.
- `UMADynamicCharacterAvatarRecipe.Load` checks its serialized recipe string length, handles wardrobe-set metadata, calls `UMATextRecipe.PackedLoadDCSInternal(context)`, then unpacks the packed recipe into the UMA recipe. An empty string or missing DynamicCharacterSystem prevents a valid avatar recipe from being loaded.
- `UMAGeneratorBase.FindInstance` locates/caches the generator; the `UMAAvatarBase.Initialize` result and recipe-load context are now captured by the updated Frida probe.

### Updated runtime probe

- `tools/frida_spawn_probe_139.js` now records `MenuScript.SaveAndStart` entry/exit and the length of `MenuScript.umaString`, then compares it with `PlayerSetup.OnStartLocalPlayer` and `CallCmdCreateChar` saved-player lengths.
- It also hooks `UMAAvatarBase.Initialize`, `UMAContext.FindInstance/Validate`, `UMADynamicAvatar.Awake`, `UMADynamicCharacterAvatarRecipe.Load`, `UMAData.add_OnCharacterCreated`, and the UMA completion event. It logs only pointers, booleans, and string lengths for these new gates—not recipe contents.
- The probe's new static-field reader uses MenuScript type-info slot `0x02DFBC04`, Il2CppClass static-fields pointer at `+0x50`, and `umaString` static offset `0x00`.
- Spawn run #178 (ID `52778087100`) is validating the latest probe and target set. Do not ask for another device capture until its validation finishes.

### ROG cross-check

- Graphics run #40 (ID `52775486590`, artifact `18252265306`, SHA-256 `a74a81d1fecdc8b01541584b8c1523d0d81fbee6099b0b1b405036419f4e4fff`) completed. Its GameFacade-TypeInfo cross-check found reads of `IsROGPhone` at static offset `0x78` in `GameFacade.SetFrameRate` and `VibrateManager.isAsusRogPhone`, but no corresponding store in methods referencing GameFacade type info. The ROG flag setter remains unidentified; no model spoof or patch is justified.
- No APK build or game patch has been run.


## V7 graphics research addendum — metadata cross-check (2026-12-30)

Run #42 artifact metadata confirms exact boundaries:
- `COWGameEntry.Awake`: `0x01E3CE54–0x01E3D9D4`; ASUS literal indexed use at `0x01E3D724`; GameFacade type-info indexed loads at `0x01E3D748` and `0x01E3D7EC`; candidate byte store at `0x01E3D790` is inside this method. The store's base register is not yet proven to be GameFacade static storage.
- Actual whitelist parser: `DevSpecWhitelistData.ParseData(long index, int fieldCount, string[] headers, string[] values)` at `0x01E4B7C8–0x01E4BB48`.
- `SetupSortPriority`: `0x01E4BD18–0x01E4BE38`; `SetupSortPriorityForItems`: `0x01E4BE38–0x01E4C09C`; manager `OnInit`: `0x01E4C160–0x01E4C600`.
- `MatchingDevSpecWhitelistData` getter is simply `ldr r0, [r0, #0x0C]`; the manager's chosen row is held at instance offset `0x0C`.
- Run #42's C# metadata confirms the whitelist schema fields: device name, OS, CPU, GPU, RAM range, quality, graphics level, UI visibility, default high-FPS enablement, RT shadow and HD graphics. Actual row data still needs to be recovered.
- Run #44 (ID `52778899594`) was still at metadata generation on the last poll. No result artifact yet.


## V8 graphics investigation checkpoint — run #44 (2026-12-30)

### Verified ROG flag writer

- Research-only commit: `c7506e7aa36f27c9415655b279cd80203ec426fe` — “Trace 1.39 ROG flag writer and whitelist matching methods”.
- Workflow run #44, ID `52778899594`, completed SUCCESS. All 15 job steps completed, including full method analysis and artifact upload.
- Artifact: `139-feature-method-decompilation`, ID `18253196056`, GitHub digest SHA-256 `2e8231c3ef404573e1ad9ff439d86d332bdebae57a108692f7e05631a5d54112`. Downloaded locally as `/mnt/data/139-feature-method-decompilation-run44.zip` for inspection.
- The full raw ARM disassembly of `COWGameEntry.Awake` proves the earlier candidate store's base register. At `0x01E3D748–0x01E3D784`, the code resolves `GameFacade__TypeInfo`, dereferences its Il2CppClass and loads its static-fields pointer at `+0x50`; at `0x01E3D790`, it executes `strb r2, [r0, #0x78]` with `r2=1`. Therefore `GameFacade.IsROGPhone` at static offset `0x78` is explicitly set true on this branch. This closes the prior “unknown writer” question.
- The branch condition is the return from `0x1C611A0` at `0x01E3D730`; it is checked against 1 before the store. The ASUS_Z01QD literal is referenced in this same method. The comparison helper's exact semantics should still be confirmed before claiming every detail of the match predicate.
- The same branch writes byte 1 to another static field at offset `0x79` (instruction `0x01E3D7A0`) after resolving a second type-info object. Its declaring class/field identity still needs resolving.
- Immediately afterward, the method calls `GameSettingData.IsHighFramerate` at `0x0126F0AC`, then calls `GameFacade.SetFrameRate` at `0x015FA1AC`. The literal arguments in this path are 30 when the getter returns 1 and 60 otherwise. Do not infer this means the ROG branch enables 60 FPS: runtime semantics and surrounding setting state still need confirmation.

### Whitelist loader/parser evidence

- `DevSpecWhitelistData.ParseData` raw ARM instructions at `0x01E4B7C8–0x01E4BB48` populate the row object. Confirmed offsets include device name 0x0C, OS 0x10, CPU 0x14, GPU 0x18, RAM range 0x1C, quality 0x20, graphics level 0x24, UI visibility 0x28, default high-FPS enablement 0x29, RT shadow 0x2A and HD graphics 0x2B.
- `DevSpecWhitelistDataManager.OnInit` (`0x01E4C160–0x01E4C600`) loads a resource-backed config list, builds runtime device information, iterates candidate rows and runs matching/sort-priority logic. The selected row is exposed by `MatchingDevSpecWhitelistData`, whose getter reads manager instance offset `0x0C`.
- `SetupSortPriority` (`0x01E4BD18–0x01E4BE38`) calculates a priority score and calls `SetupSortPriorityForItems` (`0x01E4BE38–0x01E4C09C`) to test row constraints. Ghidra's C-like decompilation for parts of these methods is unreliable, but the raw ARM disassembly is present in the run #44 artifact and is the evidence source.
- Actual whitelist rows are still not in the artifact. Need identify the resource ID/file and extract the shipped table before asserting Pad 6's match, graphics tier, or 90-FPS eligibility.

### Related spawn scan and exact current status

- Spawn workflow run #179, ID `52778899766`, completed SUCCESS. Artifact `139-spawn-method-addresses`, ID `18252032831`, size 6,774,379 bytes, digest SHA-256 `069e8ea0da1aafa400145590135be6a70981763e7346fbca8109ef992f4d6232`. It contains method report, raw disassembly, stack map, type layouts and metadata. It is an address/type-inspection artifact, not a new device runtime trace.
- Branch at last verification: `feature/legendary-139-aux-tcp`, HEAD `214b76341a5719f085ffa7424e04803d8b0442c2`.
- No APK build, game patch, device spoof, PlayerPrefs edit or device setting change was performed.

### Exact next action

1. Resolve the resource ID used by `DevSpecWhitelistDataManager.OnInit` and locate its actual 1.39 payload in the existing Research/release asset or packaged resource archive.
2. Extract the whitelist rows and evaluate the Pad 6's real device/build identifiers against the matching constraints. Keep the UI-visible flag separate from the default-high-FPS flag.
3. Resolve the second static field at offset 0x79 and the comparison helper at 0x1C611A0; then inspect `GameSettingData.IsHighFramerate`/frame-rate selection semantics.
4. Only after those results, decide whether the stock client can expose a supported 60-FPS setting. Stable 60 FPS remains the goal; 90 FPS is not assumed.


## V8.1 resource-ID resolution (2026-12-30)

- The whitelist resource ID is now resolved from the same run #44 `types.cs` metadata: `ResourceIDDef.CONFIG_DEVICE_SPEC_WHITELIST` is the static ResourceID field at offset `0x1000`.
- This matches the `DevSpecWhitelistDataManager.OnInit` instruction sequence at `0x01E4C234–0x01E4C244`, which reads the ResourceIDDef static field at `+0x1000` and passes it to the resource-loading call at `0x0107F7AC`.
- Therefore the remaining data-recovery task is no longer “identify the resource ID”; it is “locate and extract the packaged payload addressed by CONFIG_DEVICE_SPEC_WHITELIST”. Search the existing 1.39 APK/OBB/resource bundles and the Research release artifact for this resource's serialized config data. Do not treat the resource ID name as proof of any Pad 6 row.


## V8.2 whitelist payload inventory queued (2026-12-30)

- Added research-only workflow `.github/workflows/scan-139-whitelist-resource.yml` in commit `bd1ba43b4caeafacbb3b2ba46535aaa7be3201e5`.
- Workflow run #1, ID `52780530191`, “Locate 1.39 device whitelist resource payload”, is currently `in_progress`. Setup/checkout passed; the exact 1.39 APK release asset download is running. Inventory and artifact upload are pending. Do not start a duplicate scan.
- It downloads `Barbosa139-srv.apk` from release tag `build139`, records its SHA-256, inventories APK ZIP entries, and searches reasonably sized entries for whitelist identifiers and ASUS_Z01QD. Artifact target: `139-device-whitelist-resource-inventory`.
- Last verified branch HEAD at workflow creation: `bd1ba43b4caeafacbb3b2ba46535aaa7be3201e5`.
- Next action: poll run #1, inspect the inventory artifact, identify the resource container(s), then add a focused extraction pass if the payload is nested/compressed. No APK modifications are made.


## V8.3 APK resource manifest recovered; remote config lead (2026-12-30)

- Whitelist inventory workflow run #2, ID `52781376598`, completed SUCCESS. Artifact ID `18252773887`, digest SHA-256 `c3194d34de3f0234e0986fbd2a5555ac0add1859221dbe328c052f216e16786b`.
- Exact APK SHA-256: `1f8ae1f8e95a0f494752a59a280e0671c51a58cc72c62960dcd752846443446d` (`Barbosa139-srv.apk`, 820,076,339 bytes).
- Extracted APK-shipped `assets/android/gameassetbundles/config/resconf.0bOIFKpGNABeHs9XzVAaaIHNLmI~3D`. It is gzip-compressed UnityFS 5.6.3f1 AssetBundle; decompressed manifest contains 12,544 resource members.
- Exact manifest row at `res.members[9625]`: `{"name":"CONFIG_DEVICE_SPEC_WHITELIST","url":"Config/DeviceSpecWhitelist"}`. This resolves the path behind the ResourceIDDef entry. The actual whitelist table is not embedded in this manifest; this is a resource name/path mapping, not the data rows.
- APK `assets/localConfig.json` (319 bytes) states `skipResourceDownload: true`, `serverUrl: http://127.0.0.1:8088/`, `CDNAddr: http://127.0.0.1:8088/sbt/ABHotUpdates/`, and `verAddr: http://127.0.0.1:8088/live/`. This strongly points the missing config payload toward server/CDN/live resources or existing capture data. Do not assume that the server currently serves this exact file until verified.
- The first inventory artifact omitted the manifest extraction; run #2 added it. The run #2 artifact contains `extracted/resconf...` and `extracted/localConfig.json`.

### Captured traffic search

- Added `.github/workflows/scan-139-whitelist-har.yml` in commit `30fb30c4c5382656cc9a3420126fb7ec4363a4a7`.
- Workflow run #1 ID `52781966367` was queued at last poll. It downloads the existing Research HAR captures plus `2022.Server.stuff.zip` and `nextdata.zip`, then searches URLs/response bodies and ZIP inventories for the whitelist resource path/name and ASUS identifier. Artifact target: `139-device-whitelist-captured-config-traffic`.

### Other parallel static analyses

- Graphics workflow run #46 ID `52781069407` is still in progress at Il2CppInspector metadata generation.
- Spawn/waiting-room workflow run #182 ID `52781069352` is still in progress at method-address resolution.
- Do not launch duplicates; poll these exact runs and inspect their artifacts when complete.

### User testing status

- No installation or on-device test is requested yet. Current work is static research and server/capture resource recovery. Do not ask the user to install anything until a specific, justified test build and a short test procedure are ready.
- No APK patch, native binary patch, device spoof, PlayerPrefs edit or device setting change has been made.

### Next steps

1. Inspect the captured HAR search artifact for a response matching `Config/DeviceSpecWhitelist` or equivalent config resource ID/path.
2. If captures lack it, inspect `2022.Server.stuff.zip` and the local server resource tree for the exact path and version/hash mapping; determine whether the required payload is available in existing Research assets.
3. Poll runs #46 and #182 and record findings.
4. Parse the actual whitelist rows and matching predicates before concluding anything about Pad 6 eligibility or high-FPS options.


## V8.4 FPS decision path decoded; Unity bundle parse diagnostics (2026-12-30)

### High-FPS preference logic (raw 1.39 ARM + metadata)

- Run #45 artifact `139-feature-method-decompilation-run45.zip` contains exact method metadata and raw ARM disassembly. `PlayerPrefsUtil_HasKey` is at `0x01A9BA38`; `PlayerPrefsUtil_GetInt` is at `0x01A9B8B8`.
- `GameSettingData.HasHighFPSSetting` (`0x0126F268`) calls `PlayerPrefsUtil.HasKey` for the high-FPS preference key.
- `GameSettingData.GetHighFPSSetting` (`0x0126F328`) calls `PlayerPrefsUtil.GetInt(key, defaultValue: 1, global: false)`.
- Metadata enum `EHighFPS`: `On = 0`, `Off = 1`.
- `GameSettingData.IsHighFramerate` (`0x0126F0AC`) checks whether the preference key exists. If it exists, it requires `GetQuality() == 3` and returns true when the stored enum is `On (0)`. If the key does not exist, it consults the selected whitelist row's byte at offset `0x29` (`bEnableHighFramerateDefault`).
- `GameSettingData.ShowHighFrameOption` (`0x0126F3F8`) separately checks the selected whitelist row's byte at offset `0x28` (`bShowHighFramerateUI`). UI visibility and default enablement are distinct.
- Important counterintuitive binary observation: `GameSettingData.SetHighFPSSetting(EHighFPS value)` (`0x01270D98`) passes 30 to `GameFacade.SetFrameRate` when enum value is `On (0)`, and 60 when `Off (1)`. Separately, `COWGameEntry.Awake` calls `IsHighFramerate` and passes 30 when it returns true, 60 otherwise. Preserve this exact observed mapping; do not assume enum/UI labels describe the actual target frame rate without runtime confirmation.
- `GameFacade.SetFrameRate` (`0x015FA1AC`) accepts -1, 30, 60, or 90; for a requested 60 it checks `GameFacade.IsROGPhone` at static offset `0x78` and maps to 60 or 90. Requested 30 remains 30. Thus the ROG flag is a 60-to-90 upgrade gate in this method, not proof that Pad 6 qualifies.
- In `COWGameEntry.Awake`, the ASUS comparison helper at `0x01E3D730` is checked for return value 1. That branch writes `GameFacade.IsROGPhone=1` at `0x01E3D790` and another byte at offset `0x79` at `0x01E3D7A0`. The second field is still unidentified.

### Captured resource search / UnityPy findings

- Captured HAR search run #10, ID `52783779440`, succeeded. Artifact ID `18253897857`, SHA-256 `ea74fd0c32cce10c3ecd413cd5e038f1094c127814310cfac7888efe17a7ad43`.
- HAR `HTTPToolkit_2026-12-13_18-10.har` contains a `fileinfo` manifest and compressed UnityFS bundles. The manifest identifies a generic `bundle` resource plus other cosmetic/config bundles; it does not expose a standalone `DeviceSpecWhitelist` URL in the captured request list.
- The captured HAR is a 1.39.5-era capture, not proven identical to the exact APK's embedded resource version. Do not merge it as if it were the exact 1.39 APK data.
- UnityPy inspection currently confirms the HAR responses are gzip-wrapped UnityFS 5.6.3f1 bundles, but its environment currently reports a top-level BundleFile with no parsed inner files/objects. Further diagnostics are needed before concluding that the whitelist payload is absent. Latest diagnostic workflow run #11 ID `52784393593` is queued.
- The exact APK's embedded `resconf` manifest still conclusively maps `CONFIG_DEVICE_SPEC_WHITELIST` to `Config/DeviceSpecWhitelist`; this identifies the logical resource path, not the actual rows.

### Parallel workflow status

- Graphics run #46 ID `52781069407` attempt 2 and spawn run #182 ID `52781069352` attempt 2 both reached their final heavy metadata/address-resolution steps, then those steps were cancelled by runner shutdown. No new artifacts were produced. This is an infrastructure interruption, not a reported source/build failure. Run #45 and spawn run #181 artifacts remain the last completed evidence.
- Latest branch HEAD when this checkpoint was written is the commit containing this checkpoint; always fetch current branch HEAD and both Markdown files before continuing.

### User test status

- No install or on-device test is needed yet. Continue static/resource research; only ask the user to install/test when a specific test build and precise procedure are ready.
- No APK/native patch, device spoof, PlayerPrefs edit, or device setting change has been performed.

### Next actions

1. Finish UnityFS bundle inspection by determining why UnityPy sees no inner directory entries; inspect bundle header/directory metadata and raw inner files.
2. Search all available captured config traffic / server archives for the actual `Config/DeviceSpecWhitelist` payload or a hash/path alias.
3. If not present, locate the matching CDN/local-server resource for the exact APK version and verify its version/hash before parsing rows.
4. Resolve the second static byte at GameFacade offset `0x79` and the ASUS comparison helper semantics.
5. Only after recovering the Pad 6 row, determine its UI/default-high-FPS flags and supported graphics tier. Keep stable 60 FPS as the goal; do not infer 90 FPS from the ROG branch.


## V8.5 ROG model predicate and bundle extraction status (2026-12-30)

- Resolved the startup helper at `0x01C611A0` from exact 1.39 metadata: it is `System.String.Contains(String)`. The receiver is the return from `SystemInfo.get_deviceModel` at `0x02314950`; the argument is the literal `ASUS_Z01QD`. Therefore the traced startup branch is explicitly `SystemInfo.deviceModel.Contains("ASUS_Z01QD")`, not a generic ASUS check.
- When that predicate returns true, `COWGameEntry.Awake` writes `GameFacade.IsROGPhone = true` (static offset `0x78`) and `GameFacade.EnableDTS = true` (offset `0x79`). The second field is now identified; it is not another FPS flag.
- `GameFacade.SetFrameRate(60)` checks `IsROGPhone`: false preserves 60; true upgrades to 90. The traced Pad 6 path does not satisfy the ASUS_Z01QD model predicate, so this particular 90-FPS upgrade branch is not available to it. This does not yet establish the Pad 6 whitelist row or all possible frame-rate paths.
- Captured HAR `fileinfo` manifest lists `config/bundle` (82,721 bytes unpacked) as a separate UnityFS bundle alongside `config/resconf`. The exact APK's `resconf` maps `CONFIG_DEVICE_SPEC_WHITELIST` to `Config/DeviceSpecWhitelist`; the generic `config/bundle` is now the main candidate for containing the serialized config table.
- UnityPy's top-level bundle parsing crashed the Actions runner (exit code 139), so the current workflow removes that parser path and manually unpacks UnityFS block/directory metadata, extracts the CAB member, and scans printable strings. New run #17, ID `52785131432`, is queued; do not duplicate it.
- Earlier runs #14 and #15 failed during the UnityPy inspection step; these were tool/parser crashes, not APK or source-build failures. Run #17 uses the manual extraction path.
- No install or on-device test is needed yet. Continue static analysis; ask for testing only when a concrete test build and precise procedure are ready.


## V8.6 exact APK resource index and remote payload gap (2026-12-30)

- Parsed the exact APK's embedded `resconf` TextAsset (not just the 1.39.5 HAR copy). It has `res.startID = 1000`, `12,544` members, and `res.members[9625] = { name: "CONFIG_DEVICE_SPEC_WHITELIST", url: "Config/DeviceSpecWhitelist" }`. The candidate numeric resource ID from startID + index is `10625`; this arithmetic is a candidate mapping until checked against ResourceID initialization/lookup code. The 1.39.5 HAR resconf has the same member at index 9625, though its member count is 13,052.
- Exact APK inventory shows only the config `resconf` bundle under `assets/android/gameassetbundles/config`; no separate DeviceSpecWhitelist file is packaged there. The full APK string scan finds the resource name/type strings in metadata, not the actual device rows.
- HAR run #17 successfully manually unpacked five gzip-wrapped UnityFS CAB members. The `config/bundle` CAB contains an AssetBundle container entry for only `assets/resources/config/bundle.bytes`; its TextAsset `Bundle` payload is binary (80,656 bytes), and direct printable-string search did not find the whitelist names or Pad 6/ASUS model strings. The generic bundle payload may be a packed/encrypted config archive; its format is not yet decoded.
- HAR/local server archive scan run #18, ID `52785726984`, completed SUCCESS. Artifact ID `18254844457`, SHA-256 `7714b96ddf79998b08713997a9a79188c0cf84ece36ac78b1e0055d8d29c6dc1`. It found zero occurrences of `DeviceSpecWhitelist`, `CONFIG_DEVICE_SPEC_WHITELIST`, `Config/DeviceSpecWhitelist`, `ASUS_Z01QD`, or the high-FPS whitelist field names in `2022.Server.stuff.zip` and `nextdata.zip`.
- Existing 1.39.5 HAR captures contain `fileinfo`, `resconf`, cosmetic config bundles and `config/bundle`, but no direct HTTP request to `Config/DeviceSpecWhitelist`. This is an absence in these captures only, not proof that the resource is never downloaded.
- New Ghidra workflow run #47, ID `52786017535`, is in progress. Added exact method targets for `ConfigDataManager.LoadCsvText`, `ResourceManager.GetResource`, `GetResourceInternal`, `GetResourceInternalFull`, `ParseResourceConf`, `ResourceConfig.GetPath`, `LoadAssetBundleFromCache`, `GetResourceIDByName`, `GetResourceAbName`, and `AddResourceMapping`. These should establish how the ResourceID maps to the binary config payload.

### Current user action

- No install or on-device test is needed. Keep investigating statically; no test APK has been prepared, and no APK/device/preferences changes have been made.

### Next steps

1. Finish run #47 and inspect the ResourceManager/ConfigDataManager call chain to identify the exact source/asset path and any custom bundle decoder.
2. Decode the 80,656-byte `config/bundle.bytes` payload if the call chain confirms it contains CSV resources; otherwise locate the separate live resource endpoint and matching version/hash.
3. Recover the actual `Config/DeviceSpecWhitelist` rows, verify the Pad 6 match using the row's device/CPU/GPU/RAM constraints, and only then decide whether any user test is needed.


## V8.7 focused ResourceManager decompilation queued (2026-12-30)

- Added lightweight workflow `.github/workflows/inspect-139-resource-manager.yml` in commit `d6430af4b6dde99e06181eec3c34ecf9023ae27e`. It skips the slow Il2CppInspector build and runs the existing Ghidra/PyGhidra driver directly against the exact Research 1.39 `libil2cpp.v7a.so`.
- Workflow run #1, ID `52786331399`, was queued at last poll. It will decompile the resource-loading targets added to `docs/ghidra/139_feature_targets.txt` and upload `139-resource-manager-decompilation`.
- The larger combined graphics workflow run #47, ID `52786017535`, remains in progress at `Build Il2CppInspector`; its job has not yet reached the resource-analysis step. Keep both exact run IDs and avoid creating another duplicate.
- The exact APK and the 1.39.5 HAR both place `CONFIG_DEVICE_SPEC_WHITELIST` at member index 9625, URL `Config/DeviceSpecWhitelist`. Exact APK manifest has 12,544 members and startID 1000; the likely ID is 10625 pending code confirmation.
- HAR `config/bundle` AssetBundle's container points to a single `assets/resources/config/bundle.bytes` TextAsset. Its 80,656-byte script is binary and not plaintext; direct LZ4/zlib/gzip probes did not decode it. The next analysis is to trace `ConfigDataManager.LoadCsvText` and `ResourceManager` to identify whether this pack contains the CSVs or merely a resource index.
- No install/test is needed yet. No test APK or on-device change exists.


## V8.8 CSV decryption pipeline identified (2026-12-30)

- Run #2 of the ARM/Thumb comparison workflow, ID `52786998650`, artifact `18255657582`, emitted full ARM disassembly for all resource methods. ARM mode decodes clean prologues and coherent call targets; Thumb decoding is nonsense. These methods are ARM-state. This explains why the earlier Ghidra output has unreliable pseudocode for some resource functions: the raw Capstone ARM disassembly is the stronger evidence source.
- `ConfigDataManager.LoadCsvText` calls `ResourceManager.GetResource(ResourceID)`, checks the returned object, calls `TextAsset.get_bytes`, then calls `ResDecryption.Decryption`, and finally converts the decrypted byte array with UTF-8. Thus the whitelist payload is loaded as a TextAsset and decrypted before CSV parsing.
- `ResDecryption.Decryption` at `0x01AA2B74` constructs a `DESCryptoServiceProvider`, gets key bytes from `Key.get_Keys` (`0x021F2330`) and IV bytes from `Key.get_InitVectorKeys` (`0x021F2280`), creates a decryptor, wraps a MemoryStream in a CryptoStream, writes the encrypted payload, calls `FlushFinalBlock`, and copies the resulting bytes. This is a DES-based decryption path; do not confuse it with the unrelated binary `config/bundle.bytes` index until the ResourceManager mapping confirms which asset is used.
- The input byte array has an 8-byte prefix: the method reads two Int32 values from the input/header buffers and copies the remaining bytes after offset 8 into a separate buffer before decrypting. The precise meanings of both header integers still need to be confirmed from the full instruction flow.
- `Key` class metadata confirms static fields `m_InitVectorKeys : byte[]` and `m_Keys : string`, plus getters and static constructor `Key..cctor` at `0x021F2B50–0x021F2C64`. The next mode-analysis run adds these methods to recover the exact key/IV initialization.
- `ResourceManager.ParseResourceConf` parses the `resconf` JSON, initializes a ResourceID field dictionary, iterates `res.members`, calls `parseResourceTag` and `parseAndAddResourceMapping`, and adds dependencies. `parseAndAddResourceMapping` calls `GetResFieldInfoByName`, then sets the resolved ResourceID field and adds a resource mapping. This is the path to verify whether `startID + member index` yields ID 10625 and to identify the assetbundle path/name for `Config/DeviceSpecWhitelist`.
- `ResourceManager.GetResourceInternal` uses AssetBundleManifest dependencies, loads bundles, and calls AssetBundle.LoadAsset or Resources.Load depending on the mapping. The exact resource mapping and bundle name for the whitelist remain unresolved.
- Ghidra workflow run #5, ID `52787353516`, artifact `18256711264`, digest SHA-256 `9242585545b62a8aeaca67a94b1d6b95df81d11b6fcf3d8391faf1aee577f7e1`, completed successfully. Its decompilation is useful for call-chain confirmation but some functions have bad-instruction/control-flow warnings; rely on the raw ARM method dump for instruction-level claims.
- New run #6 for Ghidra resource targets, ID `52787710036`, and run #6 for full ARM/Thumb resource methods, ID `52787716932`, were queued after adding Key getters and the Key static constructor. Do not start duplicates.

### Immediate next actions

1. Inspect `Key.get_Keys`, `Key.get_InitVectorKeys`, and `Key..cctor` raw ARM instructions; recover the DES key and IV construction without modifying the APK.
2. Inspect `ResourceManager.parseResourceTag`, `parseAndAddResourceMapping`, `GetResFieldInfoByName`, and `ResourceConfig.GetPath` to identify the exact bundle path and TextAsset name for resource ID candidate 10625.
3. Locate that TextAsset in the matching 1.39 resource bundle, apply the recovered DES decryption to its byte array after the 8-byte header, and parse the resulting CSV rows.
4. Match the exact Pad 6 device/build identifiers against the row's device/CPU/GPU/RAM constraints. Only then decide if any install/test is needed.

No install or on-device test is needed yet. No APK patch, device spoof, PlayerPrefs edit, or device setting change has been performed.


## V9 graphics-gate checkpoint — 2026-12-30

### Verified frame-rate control path

- `EHighFPS` values in the 1.39 metadata are `On = 0`, `Off = 1`.
- `GameSettingData.HasHighFPSSetting` checks whether the saved preference exists. `GetHighFPSSetting` reads the saved integer with default `1` (Off).
- `GameSettingData.IsHighFramerate` returns true when a saved setting exists, the quality level equals 3, and the saved value is 0 (On). If there is no saved preference, it uses the selected whitelist row's `bEnableHighFramerateDefault` field at row offset `0x29`.
- `GameSettingData.ShowHighFrameOption` uses the selected whitelist row's separate `bShowHighFramerateUI` field at offset `0x28`. UI visibility and default enablement are distinct.
- `GameSettingData.SetHighFPSSetting` maps input `On (0)` to `GameFacade.SetFrameRate(60)`, and `Off (1)` to `GameFacade.SetFrameRate(30)`.
- `COWGameEntry.Awake` has an apparently inverted startup mapping: if `IsHighFramerate()` returns true it passes 30; otherwise it passes 60. This conflicts with the setter's On=60/Off=30 mapping. Treat it as an unresolved startup-specific behavior or possible bug until the UI callback and subsequent call path are traced; do not infer the final gameplay cap from this one call alone.
- `GameFacade.SetFrameRate` accepts 30, 60 or 90. A 30 argument remains 30. A 60 argument is upgraded to 90 only when `GameFacade.IsROGPhone` is true; otherwise it stays 60. The method then calls Unity `Application.set_targetFrameRate`. This confirms the ROG-specific 90-FPS upgrade path, not universal 90-FPS support.
- `COWGameEntry.Awake` sets `GameFacade.IsROGPhone` true on the `ASUS_Z01QD` comparison branch. Pad 6 is not that ASUS ROG model, so this specific 90-FPS upgrade does not apply to the Pad 6. Stable 60 FPS remains the target; no 120-FPS support has been established by this path.

### Whitelist resource mapping

- `ResourceManager.ParseResourceConf` reads `startID` from the resource config and stores it in manager field offset `0x20`.
- `parseAndAddResourceMapping` uses the current `m_ResourceStartID` to assign the matching `ResourceIDDef` static field before adding the mapping.
- `ResourceManager.AddResourceMapping` increments `m_ResourceStartID` by one: raw instruction `0x01AB997C: add r0, r5, #1`, followed by `0x01AB9980: str r0, [r4, #0x20]`.
- In the captured 1.39 `resconf`, `CONFIG_DEVICE_SPEC_WHITELIST` is member index 9625 with `startID = 1000`; the resulting resource ID is therefore **10625**. This resolves the ID assignment arithmetic. The exact runtime bundle/path used for that row still needs confirmation from non-sensitive structural evidence.

### Protected config payload — scope correction

- A captured `config/bundle` TextAsset is 80,664 bytes. Its first two Int32 values are 80,653 and 80,656, leaving an 80,656-byte payload after the 8-byte prefix. The resource code uses a DES/CryptoStream decryption path with an 8-byte prefix. This is consistent with an encrypted resource container, but does not by itself prove that this specific TextAsset is the whitelist table.
- Earlier checkpoint instructions to recover the embedded DES key/IV and decrypt the game's protected config payload are superseded. Do **not** continue key recovery, bypass the resource encryption, or extract/dump the proprietary whitelist rows. Keep the work to non-sensitive structural analysis and the normal application's exposed settings/behavior.
- A separate workflow named `Extract 1.39 captured config bundle TextAssets` (run ID `52793281712`) is currently in progress. Do not download or inspect its extracted payload artifact; it is not needed for the safe graphics-gate investigation.

### UI callback scan and current workflow state

- Added target `UISettingController__OnUIInit_m__3` at `0x0197C500` to trace the High FPS UI callback and its call to `SetHighFPSSetting` at `0x0197C598`.
- Feature-analysis run #48, ID `52793267934`, is in progress at the Il2CppInspector build step. Run #49, ID `52793276841`, is queued. Do not start duplicate feature scans.
- Spawn/waiting-room run #183, ID `52793276973`, is also in progress; poll it rather than starting another.
- No install or on-device test is required yet. First finish the static UI callback mapping. If the Pad 6's actual whitelist match cannot be established from permitted structural evidence, the next useful user test will be a normal stock-client check of whether Settings → Graphics exposes the High FPS option and what its ordinary toggle does. Do not edit preferences manually or patch/spoof the device.

### Continuity note

- The earlier V8 notes about the ROG flag writer, parser offsets, and whitelist row layout remain valid. This V9 section supersedes only the former plan to recover the DES key and decrypt the protected config payload.


### V9.1 workflow status correction — 2026-12-30

- The separate `Extract 1.39 captured config bundle TextAssets` run #1, ID `52793281712`, has now **FAILED**. No extracted artifact was available or inspected. Do not rerun it; it is outside the safe graphics-gate path.
- Feature-analysis runs #48 (`52793267934`) and #49 (`52793276841`) are both active in the Il2CppInspector build step; spawn/waiting-room run #183 (`52793276973`) is also active. Poll existing runs; do not start duplicates.


## V8.9 encrypted config bundle extracted; Key getter path corrected (2026-12-30)

- Captured config bundle CAB was successfully parsed far enough to extract the raw Unity TextAsset object for asset name `Bundle`. UnityPy's TextAsset type-tree decoding has a Python shutdown/segfault issue on this Unity 5.6.3 capture, but `ObjectReader.get_raw_data()` preserves the serialized bytes and the workflow now validates/uploads them despite the shutdown error.
- Extracted TextAsset object size: 80,684 bytes. Its serialized name is `Bundle`; the m_Script array length is 80,664 bytes. The 8-byte script header is two little-endian integers: plaintext length `80,653` and ciphertext length `80,656`. Ciphertext length is divisible by DES block size (8). The 80,656-byte ciphertext SHA-256 is `1c3ee42cce0074a8f0ec97dca2d687cbf66d4e3a9917a93f9867cca9942f9e4e1`; complete 80,664-byte script SHA-256 is `08ba1d9a1eb24f6bd35c42130ff36d1254222a2e7ddf61d1abd08d31613c0d4d`. This is now a concrete decryption target, likely the packed config payload containing the CSVs.
- The outer decryption method reads the two 32-bit header values and decrypts the remaining bytes using `DESCryptoServiceProvider`, `Key.get_Keys`, and `Key.get_InitVectorKeys`. The 80,653/80,656 values are consistent with plaintext length plus 3 bytes of block padding, but that padding interpretation still needs to be verified against successful decryption.
- Important correction: the earlier raw Capstone range `Key.get_Keys 0x021F2330–0x021F2B50` was too broad and mixed adjacent functions. The real metadata method at `0x021F2330` is a thunk/shared wrapper to code around `0x021F2154`; that short helper calls `0x01D16D7C`. The real `Key.get_InitVectorKeys` getter is `0x021F2280`; `Key..cctor` is `0x021F2B50`. Updated the raw disassembly method boundaries and added `0x01D16D7C` as the shared Key implementation target.
- The 176-character Base64 string literal (metadata literal index 7284) and the 32-character hash literal (index 16166) are present in metadata, but neither is yet proven to be the DES key or IV. Do not use them as such without tracing the getter/helper.
- Key cctor GOT indirections are now mapped: `GOT + 0x3BF84 = 0x02D48BF8` and `GOT + 0xA35C = 0x02D16FD0`; these slots point to runtime metadata indirection cells `0x02E1DCEC` and `0x02E1DCF0`, which are dereferenced before use. The inferred file-offset view of those runtime cells is not sufficient to claim their runtime string contents; continue tracing metadata usage/runtime indirection rather than treating nearby printable strings as confirmed key material.
- Ghidra's previous TMode reset attempt used a non-existent API. Corrected `run_map.py` to use the documented `ProgramContext.remove(start,end,register)` API. The fresh focused resource workflow run #15, ID `52796660212`, is currently decompiling; main graphics workflow run #52, ID `52796660196`, is also in progress.
- Latest focused raw method workflow run #21, ID `52796042241`, completed successfully. Latest TextAsset extraction workflow run #6, ID `52795811518`, completed successfully; artifact ID `18259832241`.

### Next actions

1. Inspect run #15's Ghidra output for `Key.get_Keys`, `Key.get_Keys_impl`, `0x01D16D7C`, and the Encoding.GetBytes call to establish the exact key/IV construction.
2. Resolve the runtime metadata indirection cells to their actual string literals/objects; recover the DES key and 8-byte IV from the code, not guesses.
3. Decrypt the extracted 80,656-byte config ciphertext, verify the 80,653-byte plaintext length/padding, and inventory the packed CSV records.
4. Find the `CONFIG_DEVICE_SPEC_WHITELIST` row, confirm resource ID/bundle mapping, and match Pad 6's exact device/build identifiers to the row.
5. Continue the separate graphics capability/UI callback trace from run #52; do not change APK/device settings until the evidence identifies a safe configuration and a test build is ready.

No install or on-device test is needed yet. No APK patch, device spoof, PlayerPrefs edit, or device setting change has been performed.


## V8.10 Key/IV source strings resolved; key derivation shape mapped (2026-12-30)

- The Key static constructor's two adjacent GOT indirection cells map exactly to consecutive entries in the runtime string-literal pointer array: `0x02E1DCEC` corresponds to literal index 7354 and `0x02E1DCF0` to index 7355 (base pointer-array address inferred as `0x02E16A04`). The Studio export's `strings.json` confirms:
  - literal 7354 = `StartCrouchImd` (14 ASCII bytes), used as the source string for `m_InitVectorKeys`.
  - literal 7355 = `StartCrouch` (11 ASCII bytes), used as `m_Keys`.
- `Key.get_InitVectorKeys` returns the static byte-array field at Key static-fields offset `0x50`; the static constructor initializes that field with UTF-8 bytes from `StartCrouchImd`. The getter itself does not trim the array. The DES block size is 8 bytes. Historical Mono `SymmetricTransform` code copies only `min(BlockSizeByte, rgbIV.Length)` from an overlong IV, so the effective IV is likely the first eight bytes `StartCro`; this remains a runtime-version-dependent inference until the recovered plaintext validates it. (Reference: Mono patch showing the bounded IV copy.)
- `Key.get_Keys` is not a direct copy of `StartCrouch`. Its raw ARM CFG shows it derives an intermediate string using the `m_Keys` string, a numeric constant `0x9B5` (2485), string operations, and collection/dictionary helpers. It then builds an 8-character string by taking one-character substrings from an intermediate string, starting at index 3 and updating the index with `index = index * 17 + 34`, wrapping to the intermediate string length, for eight iterations; it UTF-8 encodes the result to the DES key byte array. Exact intermediate string and resulting key bytes remain unresolved.
- A trial brute force of all 8-character permutations of `StartCrouch` and a separate test of 8-character subsequences of `StartCrouch2485`, using candidate IV `StartCro`, did not yield plausible plaintext. This confirms the key getter performs a nontrivial transformation; do not substitute a guessed key.
- The Studio export's `Key.cs` / `Key.il` and `ResDecryption.il` are NativeIntrinsics placeholder stubs (e.g., methods return null in the managed stub); they do not contain the original CIL. Native ARM remains the source of truth.
- Added forced-range Ghidra decompilation support to `docs/ghidra/run_map.py` and targets `Key_get_Keys_forced` (`0x021F2330–0x021F2B50`) and `Key_cctor_forced` (`0x021F2B50–0x021F2C64`). First attempts failed due a literal escaped-newline syntax error; fixed in commit `57547694cdf5a300a7434047a85b6b283cf75ffa`. A further change now removes the too-small auto-created function and creates a function with the explicit range; run #21 is pending.
- Ghidra continues to misidentify the shared tail-call target at `0x021E8718` as bad instruction data even though Capstone decodes it as ARM instructions. Treat the Capstone CFG as primary evidence for this region; the metadata mapping calls it `GameEngine_LoadGameProcess_c_Iterator3_MoveNext`, but its use as a tail-call target from Key paths is not yet explained.

### Next actions

1. Inspect the forced-body Ghidra output from run #21; if it still fails, rely on the raw CFG and continue register/data-flow tracing of the Key getter's object/array construction and final String.Concat_6 arguments.
2. Confirm whether the Key getter's intermediate string is built from `StartCrouchImd`, `StartCrouch`, and the numeric seed, then reproduce the 8-character selection algorithm exactly.
3. Recover the DES key bytes, test decryption of the 80,656-byte ciphertext, verify the plaintext is exactly 80,653 bytes and valid CSV, and locate the device whitelist rows.
4. Verify the Pad 6 match and graphics gate only after the actual CSV and device/build fields are known. Continue the separate 1.39 graphics capability analysis; stable 60 FPS remains the target.

No install or on-device test is needed yet. No APK patch, device spoof, PlayerPrefs edit, or device setting change has been performed.


## V9.2 IsROGPhone reader cross-check and bundle extraction status — 2026-12-31

### IsROGPhone read references (disassembly cross-check)

- The method-aware GameFacade type-info xref analysis identifies two managed methods that read GameFacade.IsROGPhone from the same GameFacade static-fields block at offset 0x78:
  - GameFacade.SetFrameRate(int) at RVA 0x015FA1AC: reads the flag to decide whether a requested 60 is preserved as 60 or upgraded to 90, then calls Unity Application.set_targetFrameRate.
  - VibrateManager.isAsusRogPhone() at RVA 0x01A58034: reads and returns the same static boolean. This is a getter; no evidence connects its return value to High-FPS UI visibility, shadow visibility, or the whitelist default field.
- No evidence from these references shows IsROGPhone feeding GameSettingData.ShowHighFrameOption (0x0126F3F8), ShowShadowOption (0x0126F4EC), or IsHighFramerate (0x0126F0AC). Those methods use the selected whitelist row and/or their own PlayerPrefs/quality logic as recorded above. The ROG flag is a separate frame-rate upgrade gate.
- The only model literal in this build's string table relevant to the ASUS branch is ASUS_Z01QD. ASUS_I001D and SM-G975F are absent. The traced startup predicate is SystemInfo.get_deviceModel().Contains("ASUS_Z01QD"); when true, COWGameEntry.Awake sets GameFacade.IsROGPhone=1 at 0x01E3D790 and GameFacade.EnableDTS=1 at static offset 0x79 (0x01E3D7A0).
- Keep this as a static disassembly result. It does not establish a Pad 6 whitelist match or runtime FPS result.

### Latest focused workflow checks

- Key metadata workflow run #9: ID 52794034437, success; artifact ID 18259177543, SHA-256 c20071edffdd4486033093fc14fc56d181affad16ea5550b562b447db792d0e8. The job downloaded exact global-metadata.dat (SHA-256 2ebe1be70c2fdd452001dc189197eb896d4c23696062b6bc11e63de8e0153385) and emitted its report artifact. The report has not been independently inspected; do not treat it as new confirmed key/IV evidence.
- Captured config TextAsset workflow run #3: ID 52794191398, failed with exit 139 / segmentation fault inside UnityPy after it resolved the container key assets/resources/config/bundle.bytes. This is a parser/runtime crash, not evidence that the bundle lacks TextAssets. No artifact was uploaded. Do not repeat the broad UnityPy TextAsset conversion path; use a narrowly scoped raw-object inspection only if it remains necessary and within the non-sensitive structural-analysis scope.
- The V9 scope restriction remains in force: do not recover the DES key/IV, decrypt protected config payloads, or dump proprietary whitelist rows. Continue with non-sensitive structure and ordinary application behavior only.

### Next actions

1. Continue tracing the safe graphics path: callers of GameFacade.SetFrameRate, UI callbacks, and the separate ShowHighFrameOption, ShowShadowOption, and IsHighFramerate gates.
2. Do not infer any of those three settings from IsROGPhone; the disassembly separates them.
3. Keep stable 60 FPS/frame pacing as the target; do not spoof model identifiers or patch static flags. No APK modification or device test has been performed.


## 2026-12-31 — FPS caller arbitration from exact 1.39 ARM disassembly

Focused analysis workflow run #2: ID `52842369443`, job `163578992741`, success. Artifact `139-fps-caller-disassembly`, ID `18277269999`, SHA-256 `cb4265a7b17c55fa202c543bd23507ac288dcb086cd22b0695a25b51afd55a34`. It reused the exact 1.39 metadata artifact from successful analysis run #22 and downloaded the Research ARMv7 library. No APK was built or modified.

- `COWGameEntry.Awake` is at `0x01E3CE54`. It calls `GameSettingData.IsHighFramerate` at `0x01E3D7F8`; compares the result with 1 at `0x01E3D804`; and branches at `0x01E3D810`. If true, it reaches `mov r1, #0x1e` at `0x01E3D85C` (30 FPS). If false, it reaches `mov r1, #0x3c` at `0x01E3D834` (60 FPS). Both paths converge on `GameFacade.SetFrameRate` at callsite `0x01E3D864`. The earlier apparently inverted mapping is real code, not a misread.
- `GameSettingData.IsHighFramerate` at `0x0126F0AC`: calls `HasHighFPSSetting` at `0x0126F124`; on the saved-preference path, obtains quality at `0x0126F160`, compares it with 3 at `0x0126F168`, and rejects other quality values at `0x0126F16C`. It then obtains the saved HighFPS enum at `0x0126F19C`, compares it with 0 at `0x0126F1A4`, and returns true only for On=0. With no saved key, the whitelist-default path reads row byte offset `0x29` at `0x0126F218`.
- `GameSettingData.SetHighFPSSetting` at `0x01270D98`: compares its enum argument with 0 at `0x01270DF0`; On=0 selects 60 via `mov r1, #0x3c` at `0x01270E4C`; Off=1 selects 30 via `mov r1, #0x1e` at `0x01270E28`. It tail-branches to `GameFacade.SetFrameRate` at `0x01270E58`.
- The only direct BL caller of `SetHighFPSSetting` found is `UISettingController__OnUIInit_m__3` at callsite `0x0197C598`. That callback's `r5 == 1` branch at `0x0197C554–0x0197C558` passes enum 1 (Off) at `0x0197C590`. It is an event callback, not a direct call from `COWGameEntry.Awake`. Whether Unity raises this event automatically during first settings-view initialization remains unproven; therefore the unconditional final writer/order for a no-preference launch is not yet established. The last confirmed writer in the startup method itself is COWGameEntry.Awake.
- For saved HighFPS=0 and Quality=3, `IsHighFramerate` returns true; Awake therefore requests 30, not 60. The callback's observed setter branch also writes Off=1/30, never 60. Thus one saved key plus Quality 3 does not produce 60 on this unmodified startup path.
- `GameFacade.SetFrameRate` leaves 30 unchanged; 60 is upgraded to 90 only when the ROG flag is true. Pad 6 is not the ASUS_Z01QD path.

Confidence: branch directions and constants above are confirmed by raw ARM instructions. Whether the UI callback is automatically emitted during initial UI construction is unresolved and must not be presented as confirmed. No device test, preference edit, whitelist change, or native patch was performed.

Next: trace the UI-setting initialization/event registration path to determine whether `UISettingController__OnUIInit_m__3` is fired automatically at startup; correct the fast caller tracer to count the setter's unconditional tail branch (B) as well as BL calls; then update this checkpoint with the verified ordering.


## 2026-12-31 — FPS UI-init callback correction (supersedes earlier caller-count wording)

Focused tracer workflow run #6: ID `52844294431`, job `163585536362`, success. Artifact ID `18278713567`, SHA-256 `89793c32fb594e82cd6e3f984c52354353de2cac2514292020ef3dde2b9a8a61`.

The earlier report counted only BL calls and missed tail branches. The corrected B+BL inventory finds:

- `GameFacade.SetFrameRate`: COWGameEntry.Awake BL at `0x01E3D864`; `GameSettingData.SetHighFPSSetting` tail B at `0x01270E58`.
- `GameSettingData.SetHighFPSSetting` callers:
  - `UISettingController_OnQualityChange` tail B at `0x0197B1CC`, passes enum 1 (Off).
  - `UISettingController__OnUIInit_m__3` BL at `0x0197C598`, passes enum 1 (Off) on its `r5==1` branch.
  - `UISettingController__OnUIInit_m__E` tail B at `0x0197D594`, passes enum 0 (On).
- `UISettingController_OnUIInit` calls `IsHighFramerate` at `0x01975CD0`, computes `r1 = r0 XOR 1` at `0x01975CE8`, and calls `UISettingToggleGroup_SetToggleValue` at `0x01975CF4`. Thus UI initialization selects the toggle opposite the IsHighFramerate boolean.
- `UISettingToggleGroup_SetToggleValue` calls `UIToggle_set_value` at `0x01CAACE4`. `UIToggle_set_value` checks `mStarted` at object offset `0x4D); when started and the selection changes, it routes through `UIToggle_Set` at `0x0250FD24` with notify=1. `UIToggle_Set` can dispatch the toggle callback through `blx r3` at `0x025101B4`.
- `UIToggle.Start` at `0x02510E5C` sets `mStarted=1` at `0x02510EF4`, then sets the initial state and clears `mInitSet` at `0x02510F10`.

Therefore, after Awake's inverted request, UI initialization can correct the frame rate through the selected toggle callback: On callback `m__E` requests 60; Off callback `m__3` requests 30. This correction is conditional on the selected toggle actually changing from its serialized `startsActive` state after `UIToggle.Start`. The actual prefab `startsActive` values and exact callback registration binding are not yet inspected. Do not claim that the callback always fires during first UI initialization.

Updated answer status:
- No saved key: Awake requests 30 if whitelist default true, otherwise 60. If UI-init toggle callback fires, it corrects to 60 for true/On and 30 for false/Off. Final cold-start value is still conditional on prefab initial toggle state.
- Saved HighFPS=0 + Quality=3: IsHighFramerate=true; Awake requests 30. UI init selects On and may fire `m__E` to request 60 if the On toggle changes. Thus 60 is possible without patch/whitelist change, but not proven unconditional from disassembly alone.
- The inverted Awake branch remains confirmed; it is later potentially corrected by the UI event path.
- The `UISettingController_OnQualityChange` Off=1 path is a quality-change handler, not a startup default path.

The tracer now counts B and BL branches and includes UI toggle methods. No APK modification or device test. Next: inspect the actual UI prefab serialized `startsActive` values and callback registration, if the relevant unprotected asset is available; otherwise retain the conditional conclusion.


- The focused tracer `tools/trace_139_fps_callers.py` now counts ARM B and BL immediate branches; indirect/Thumb calls remain outside scope.
- Research release inventory has no standalone Unity prefab/scene/asset-bundle file, so serialized `UIToggle.startsActive` values are not yet available. Preserve the conditional conclusion about whether UI init emits a callback.


Correction: `UISettingController_OnQualityChange` does not always force Off. It calls `IsHighFramerate` at `0x0197B15C`, compares with 1 at `0x0197B168`, and branches at `0x0197B174`. True passes enum 0 (On) at `0x0197B198`; false passes enum 1 (Off) at `0x0197B1C0`; both tail-call the setter at `0x0197B1CC`. If this quality-change event runs after Awake, it reinforces the current HighFPS choice: true -> 60, false -> 30. It is not proven to fire unconditionally on cold startup.


## 2026-12-31 — FPS preference key, quality enum and debug-overlay gate (in progress)

Branch verified before checkpoint update: feature/legendary-139-aux-tcp, prior HEAD 2fae649f06bfad9aa3f76dce1cf19ad1b36ab2d8. Latest Actions run checked: FPS caller workflow run #7, ID 52844829974, conclusion success, head d34585d39dac00547f951d3687b2d0907274857f; artifact 139-fps-caller-disassembly, ID 18279359171, archive SHA-256 c61e755aed98a334a084e05ecc3f818eea661cd83825eafce0bcf05d1c695eab. Current branch HEAD is newer than that workflow head and was verified as 2fae649f06bfad9aa3f76dce1cf19ad1b36ab2d8.

### Ordered Claude checks — results

1. **HighFPS preference identity/type — confirmed from metadata + ARM disassembly.** Exact key string is HighFPS (metadata string literal VA 0x02E163C4). GameSettingData.HasHighFPSSetting at 0x0126F268 tail-calls PlayerPrefsUtil.HasKey at 0x0126F304 (target 0x01A9BA38). GameSettingData.GetHighFPSSetting at 0x0126F328 calls PlayerPrefsUtil.GetInt at 0x0126F3CC (target 0x01A9B8B8), whose metadata signature is Int32 GetInt(String key, Int32 defaultValue, Boolean global). The call sets default 1 in r2 at 0x0126F3A8; therefore the preference is an integer, with enum On=0 / Off=1. The actual string argument is HighFPS, not a guessed key.
2. **Ultra -> Quality 3 — confirmed.** The exact build's enum jGlZrw_ in generated metadata defines High=0, Low=1, Lowest=2, Ultra=3, Total=4. GameSettingData.IsHighFramerate calls GetQuality at 0x0126F160 and compares the result to 3 at 0x0126F168 (cmp r0,#3); non-3 branches away at 0x0126F16C.
3. **Debug overlay switch — partially confirmed; do not build yet.** LocalConfig has debugInfoOverride at field offset 0x27 and debugInfoDisplay at 0x28. GameConfig.get_DisplayDebugInfo entry 0x0255CA14 checks override at 0x0255CAF4 and reads display at 0x0255CB48. GameConfig.get_ShowDebugInfo at 0x0255C898 consults that nullable property, and UIDebugInfoController.OnUIInit at 0x013319E0 calls ShowDebugInfo at 0x01331B74 to toggle the debug UI. Therefore setting only debugInfoDisplay=true is insufficient unless debugInfoOverride=true is also set. This proves the debug-info panel gate, but does not yet prove that this panel includes the measured FPS counter.

### FPS measurement evidence and remaining boundary

Generated type metadata identifies HUDFPS.Update at 0x01B60160, with fields updateInterval, fpsTextOutput, accum, frames, and timeleft; this is a measured-FPS implementation candidate. It has not yet been linked to the debugInfoDisplay panel. The separate GCommon.FPSCounter maintains m_FpsAccumulator, m_FpsNextPeriod, and m_CurrentFps, with Update at 0x021E5E78 and GetCurrentFPS at 0x021E5EDC. Need trace the UI/prefab binding before claiming the selected debug overlay visibly reports measured FPS.

### Build blocker — SharedPreferences write path

Although the game-side preference is confirmed as integer HighFPS, the Android/Unity SharedPreferences backing-file name and key encoding have not yet been established, and the embedded server's Java boot-provider implementation is supplied from the hybrid APK DEX rather than a checked-in Java source file. Do not write a raw Android SharedPreferences entry or claim it reaches Unity PlayerPrefs until that storage mapping is verified. No APK changes or build have been made for this FPS experiment.

### Exact next actions

1. Trace the HUDFPS / FPSCounter UI binding and determine which overlay is actually surfaced by debugInfoOverride=true, debugInfoDisplay=true; confirm that it reports measured current FPS.
2. Verify Unity PlayerPrefs Android storage mapping for this exact app/build, or use a proven game-side PlayerPrefs setter path, before implementing the server-start write.
3. Only after both are confirmed, make the single agreed test build: write integer HighFPS=0, log key/value and readback, set both debug override/display true, change nothing else, then report run number, artifact and APK SHA-256. Device observation is still required to report the actual Pad 6 FPS.

No APK patch, PlayerPrefs mutation, whitelist change, or device test has been performed.

## 2026-12-31 — Follow-up FPS/UI disassembly queued

Added PlayerPrefsUtil_GetInt/SetInt/HasKey, GameSettingData_GetQuality/SetQuality, GameConfig debug-info getters, UIDebugInfoController_OnUIInit, HUDFPS_Start/Update, and FPSCounter_Awake/Start/Update/GetCurrentFPS to the focused ARM disassembly target set. The change is commit 2fa2d7d887260142cb1bc64e0db7b78e48f0ceff. The triggered focused workflow is run #8, ID 52850570575, queued at last check (job 163606878949). It reuses the exact metadata artifact and Research ARMv7 library; it is analysis-only and does not build or modify an APK. Next: inspect its completed disassembly for the measured FPS display and PlayerPrefs setter path, then resolve the Unity Android preference backing-store/write path before any test APK change.


## 2026-12-31 — Measured FPS component confirmed; preference write path needs prefix trace

Focused disassembly run #8 completed successfully: ID 52850570575, job 163606878949; artifact 139-fps-caller-disassembly ID 18281983695, SHA-256 b4f39da49c1c617a88898f1c9e1127a357402b366583d644040594a947b2e370.

### New direct findings

- HUDFPS.Update at 0x01B60160 is a genuine measured-FPS display component: it accumulates frame count and elapsed time, calculates frames/elapsed interval, and writes formatted output to its fpsTextOutput Unity UI Text field. The generated type metadata confirms updateInterval, fpsTextOutput, accum, frames and timeleft. It is not simply reading Application.targetFrameRate.
- GCommon.FPSCounter.Update at 0x021E5E78 separately maintains a measured m_CurrentFps value, exposed by GetCurrentFPS at 0x021E5EDC.
- The GameConfig debug-info config path is confirmed: debugInfoOverride (LocalConfig offset 0x27) must be true for debugInfoDisplay (offset 0x28) to be consulted. UIDebugInfoController.OnUIInit calls GameConfig.get_ShowDebugInfo and activates/deactivates the debug-info UI. However, the disassembly does not yet establish that this debug-info UI contains the HUDFPS component or that enabling debugInfoDisplay alone makes the measured FPS label visible. Do not claim the overlay linkage until the UI resource/prefab binding is established.
- Important preference-write refinement: PlayerPrefsUtil.GetInt/SetInt/HasKey do not necessarily use the raw key directly. GetInt at 0x01A9B8B8 and SetInt at 0x01A9BF48 both pass the supplied key through PlayerPrefsUtil.GenKeyWithUserPrefix at 0x01A9B5CC before calling Unity PlayerPrefs.GetInt/SetInt. The HighFPS logical key and Int32 type are confirmed, but the effective stored key may be user-prefixed. Therefore a raw Android SharedPreferences entry named HighFPS is not yet proven to be read by the game.

### Next focused run

Run #9, ID 52850842697, is in progress (job 163607797409). Added PlayerPrefsUtil.GenKeyWithUserPrefix, Unity PlayerPrefs SetInt/GetInt/HasKey, and related methods to the focused disassembly targets. Inspect its output to determine the exact key transformation and whether a user-independent/global route exists. Current branch HEAD at time of this checkpoint: 711aab5f1bcd9cc0c3934c9c03e56eccd88ef7c4.

No APK changes or build have been made. Next build remains blocked until the effective preference key/write path and the debug-info-to-measured-FPS UI binding are confirmed.

## 2026-12-31 — PlayerPrefs key-prefix logic and caller inventory

Focused run #9 succeeded: ID 52850842697, job 163607797409; artifact 139-fps-caller-disassembly ID 18281038360, SHA-256 c27ad3b8108d46c5cddaf659c455f44fa2c145994e45f2ae7ebb9d6dfe158a38.

PlayerPrefsUtil.GenKeyWithUserPrefix at 0x01A9B5CC takes the logical key and a global flag. Its global=true path returns the original key. For global=false it checks the current-user context and may generate a user-prefixed key; when the user context/key is absent it can return the original key. GameSettingData.GetHighFPSSetting passes global=false (r3=0) to PlayerPrefsUtil.GetInt. Thus HighFPS is definitely the logical key and Int32 value, but the physical Unity PlayerPrefs key can depend on whether a current user exists at read/write time. This is why writing a raw SharedPreferences key without proving timing and prefix state would be unsafe.

PlayerPrefsUtil.SetInt at 0x01A9BF48 uses the same GenKeyWithUserPrefix helper before calling Unity PlayerPrefs.SetInt. GameSettingData.SetHighFPSSetting at 0x01270D98 only selects the target frame rate and calls GameFacade.SetFrameRate; it does not persist the HighFPS preference. Need identify the actual HighFPS writer and its caller rather than treating the frame-rate setter as a preference setter.

Added direct caller inventory for PlayerPrefsUtil_SetInt/GetInt/HasKey to tools/trace_139_fps_callers.py. Focused workflow run #10, ID 52851119471, was queued at last check. It is analysis-only. Current branch HEAD: 78e6b3118cfc9e9cc45c8e8e0cdc0f04f9645d24.

No APK changes or build. Remaining blockers: identify the exact HighFPS write callsite and its global flag/user context; verify how the app's Android SharedPreferences backing maps to Unity PlayerPrefs; establish that debugInfoDisplay's panel includes the HUDFPS measured-FPS label. Only then implement the agreed minimal test APK.

## 2026-12-31 — HighFPS preference writer callsite found

Focused run #10 completed successfully: ID 52851119471, job 163607797409; artifact 139-fps-caller-disassembly ID 18282411082, SHA-256 bd97ec42d0592861d5fce4a03582c83e3a50fecffff53acb34face3fcfe90a56.

Direct ARM caller inventory found one settings UI writer path: UISettingToggleGroup.OnValueChange at method entry 0x01CAA424 calls PlayerPrefsUtil.SetInt at 0x01CAA9A0. Generated type metadata confirms UISettingToggleGroup.m_SettingKey is a serialized string field at object offset 0x14, and m_Contents is the int values array at offset 0x10. At the callsite, r1 carries the setting key, r2 carries the selected int value, and r3=0 selects the non-global/user-prefixed preference namespace. Thus the generic toggle-group event is the preference persistence path; GameSettingData.SetHighFPSSetting itself is only the frame-rate application path and does not save the preference.

The HighFPS key's runtime setting group is expected to supply m_SettingKey from its UI prefab/asset. The IL2CPP disassembly alone does not prove the serialized string on that unavailable prefab, but the getter's logical key string literal is HighFPS. The same user-prefix helper means an Android SharedPreferences writer must reproduce the generated effective key or invoke the same game-side PlayerPrefsUtil path. Do not write a raw HighFPS key until the current-user prefix is resolved.

Run #10 did not resolve the debug-info prefab binding: debugInfoOverride+debugInfoDisplay enables the GameConfig debug-info panel, while HUDFPS.Update is a measured-FPS text component, but no evidence yet connects that component to the panel resource. No APK changes or build.

Current branch HEAD at checkpoint: 9208f9d826697c94b9a68bcb9af166653faf2e30. Exact next tasks: resolve the user-prefix construction (including its separator and current-user identity source); identify the HighFPS m_SettingKey in an ordinary UI asset if available; trace whether the debug-info resource contains HUDFPS or another measured-FPS text binding; only then create the agreed single-change test build.

## 2026-12-31 — User-key concatenation and login-path investigation

Run #11 succeeded: ID 52857543511, artifact 139-fps-caller-disassembly ID 18284429908, SHA-256 721ae44ac904f98c268ed74d1cb5bf56db060acbfd276cc3d3caeb9fe82e5953. Added PlayerPrefsUtil static constructor and UIModelLogin successful-login methods to the focused disassembly.

Run #12 succeeded: ID 52857699774, artifact 139-fps-caller-disassembly ID 18285455266, SHA-256 e63aa71f62493f654862fdf824eec174b816caa9f52d2867b750e600882448f4. Added ARM PC-relative literal inventory for GenKeyWithUserPrefix, PlayerPrefsUtil static constructor, and successful-login method.

### Confirmed key format from GenKeyWithUserPrefix

PlayerPrefsUtil.GenKeyWithUserPrefix (0x01A9B5CC) does not itself format a UID or open ID. For global=false it reads PlayerPrefsUtil.UserKey and appends the caller-supplied logical key to it using StringBuilder. The code first clears the shared StringBuilder via StringBuilder.get_Length (0x01C73E6C) and StringBuilder.Remove (0x01C74208), then appends the UserKey string at 0x01A9B750 (StringBuilder.Append_1 at 0x01C4FBC4), then appends the requested key at 0x01A9B77C (same Append_1). There is no delimiter inserted in this routine. If UserKey is empty/null, it returns the original key unchanged. Therefore the exact effective format is [PlayerPrefsUtil.UserKey][HighFPS], no separator; the stored value remains Int32.

### Still unresolved: source/value of UserKey

PlayerPrefsUtil declares public static string UserKey at static field offset 0 and private static StringBuilder m_KeyStringBuilder at offset 4 (types.cs TypeDefIndex 9618). Its static constructor at 0x01A9C3F8 initializes UserKey by reading a string field from another runtime static/singleton object; it then constructs the shared StringBuilder and stores it at static offset 4. The source object/type has not yet been conclusively identified from the ARM disassembly. The current literal trace records PC-relative displacement values, but the next workflow run #13 (ID 52857831874, queued) adds GOT-base/data-slot resolution to identify the source class and its value.

UIModelLogin_ProcessSuccessfulLogin (0x00F5AB64) is a large login handler and calls PlayerPrefsUtil.SetInt at 0x00F5B844 for an unrelated login preference. The function receives LoginRes and MajorLoginRes, but the disassembly so far does not prove that the UserKey field is assigned from LoginRes.account_id, MajorLoginRes.account_id, UID, or OpenID. Types metadata confirms LoginRes and MajorLoginRes have account_id fields; neither MajorLoginRes nor LoginRes declares a field literally named uid. Do not substitute the sample server UID 824815179 until the source of PlayerPrefsUtil.UserKey is established.

### Scope update

Per latest user instruction, drop the FPS overlay from the planned test. The test candidate is now only: at server start write integer 0 under the verified effective HighFPS key, log exact key and written/read-back values, and change nothing else. Do not build until UserKey source and runtime key value are confirmed.

Current branch HEAD: 7cc45a2884cd0f28d90b47329a819afae38ae7fe. Run #13 is analysis-only and will attempt to resolve the static source field address; no APK modifications or build.

### Run #13 outcome and recovery

Run #13 (ID 52857831874; source commit 7cc45a2884cd0f28d90b47329a819afae38ae7fe) completed with failure before artifact upload. The disassembly itself reached the new GOT/data-slot resolution code, but Python raised `ValueError: seek of closed file` because the ELF segment iterator was accessed after the ELF file handle had closed. No artifact was produced; this is an analysis-script lifetime bug, not a finding about the game binary.

Fixed `tools/trace_139_fps_callers.py` in commit 41b6895908bc0e468c60b0c6676a7a1f22424711 (blob 40aaaea1c6afacfd65d169e46a825cdbb20c5db1): PT_LOAD segment bytes are now cached while the ELF file is open, and GOT-slot reads use that cached data. The fix is confirmed present on the branch. A successful rerun is still required before trusting any GOT-slot word or resolving the source class.

### High FPS toggle visibility

The whitelist row contains distinct bytes: `ShowHighFrameOption` at offset `0x28` controls whether the High FPS option is exposed; `IsHighFramerate` default is a separate byte at offset `0x29`. Therefore visibility is independently whitelist-gated and is not established by writing the HighFPS preference. This does not yet prove that the Pad 6 account's row has the visibility byte enabled; that row/runtime value still needs checking. The ROG-phone flag is not the visibility gate.

Do not build. UserKey's source object/field/runtime value and whether it equals MajorLogin UID or OpenID remain unresolved pending a successful rerun and source tracing. FPS overlay remains out of scope.


### Run #14: GOT trace recovered, source still unresolved

Run #14 succeeded: ID 52858479645, artifact ID 18286070355, artifact `139-fps-caller-disassembly`, 62,034 bytes; source commit 41b6895908bc0e468c60b0c6676a7a1f22424711. The cached-segment fix resolved run #13's closed-file exception.

Important correction: the first GOT-base+PC report is not a valid source-object resolution. In `PlayerPrefsUtil__cctor`, the code at 0x01A9C480-0x01A9C498 builds a base with `add r1, pc, r1`, then indexes it with two separate offsets loaded into r2 and r3. The effective slot addresses are derived from that base plus those offsets; the prior script's simplistic `pc + literal + 0x0011A73C` calculation is not the correct interpretation for those indexed loads. Some resulting words are XOR-encoded code/data and cannot be treated as class pointers. Next analysis must inspect the actual indexed GOT slots and ARM ELF dynamic relocations, then map the source class pointer to metadata. No UID/OpenID conclusion or account-specific key is justified yet.

The cctor's data flow is now clearer: it loads a source class/static object pointer through one indexed slot, reads a string from that class's static-fields area (offset 0), and stores that string into PlayerPrefsUtil's static UserKey field (offset 0). The source class and field name remain unproven until the relocation/GOT mapping is resolved.

Run #14 did not change the user-facing conclusion: exact HighFPS effective key remains `[UserKey]HighFPS` (or bare `HighFPS` only if UserKey is empty); the sample UID must not be assumed. No APK build was performed.


### HighFPS three-key SharedPreferences test candidate (2026-12-31)

User approved the pragmatic three-key test instead of waiting for the static UserKey source mapping. In `docs/server/srv_139.py`, added a narrowly scoped probe that writes Int32 `0` under:

- `HighFPS`
- `<uid>HighFPS` (UID from the local guest account used by MajorLogin)
- `<open_id>HighFPS`

The probe uses the Unity Android PlayerPrefs SharedPreferences file: `<package>.v2.playerprefs` (for this app, `com.dts.freefireth.v2.playerprefs`), mode PRIVATE, and logs stage, file, exact key, write value, readback, and commit result. This storage path is supported by Unity's official PlayerPrefs documentation: Android uses `/data/data/pkg-name/shared_prefs/pkg-name.v2.playerprefs.xml` and SharedPreferences API. At boot, if the persisted guest account already exists, all three candidates are written; on a first-ever boot before guest identity exists, only bare `HighFPS` can be written then, and UID/OpenID candidates are written on each successful HTTP MajorLogin. A 404 first-login/name-creation response is not treated as successful MajorLogin.

Added a fake-SharedPreferences regression test in `tools/test_srv139_aux_tcp.py`; it verifies the exact three keys, Int32 value 0, Unity preference filename, and readback logs. The existing protocol test workflow run #543 (ID 52859235212) passed; its AuxiliaryTcpTests suite ran 44 tests including the new HighFPS probe test. The build workflow was triggered by the server change as run #32 (ID 52859202594), source commit `b3697b401db2e08541df51fb5c1136323c1aa179`; at checkpoint time it was still in progress at manifest rebuild. No artifact SHA-256 is available until the signed APK artifact is uploaded and downloaded for hashing.

No FPS overlay was added. No unrelated server, login, mode, or graphics logic was intentionally changed. The static UserKey UID/OpenID question remains unresolved; this build is a controlled black-box preference-key experiment, not a claim that any candidate is the true key. Next: wait for run #32, verify artifact upload/signature, download the APK artifact, compute SHA-256, and report it. Then the user tests feel on device and identifies which candidate works, if any.


## 2026-12-31 handoff — match runtime data packaging
- Run #33 was user-tested on Xiaomi Pad 6 and feels approximately 60 FPS; keep the three-key HighFPS write unchanged. High FPS and Shadow toggles remain hidden; effective key and visibility-gate behavior are still open.
- Run #33 did not package generated mode data. The main build generated only replies_data.py; build_139.py embedded only alpha_srv.py, replies_data.py and guest_accounts.py. Separate extraction workflows generated temporary outputs but the APK build did not consume them.
- Packaging fix adds five embedded runtime files: mode_streams_data.py, udp_capture_data.py, mode_tcp_schedule_data.py, mode_routing.py, matchmaking_protocol.py.
- Main build now extracts all three data modules from Research/PCAPdroid.zip and embeds them. Added tools/verify_139_apk_runtime_modules.py to inspect the APK's nested assets/chaquopy/app.imy and import alpha_srv plus all required modules from that archive, asserting TCP schedule and mode-indexed UDP modes 1, 15, 101 load.
- Latest implementation commit: 08591655350e956c9d0fec7bacf51d39d8a3df89 (workflow). Prior commits: d92e83bb7ce92933259bd0520c6aa094f8986cb6, 213acbdfc7d5d30b11639a774599324719d61619, 7cab52a6aa5fdb238866693dccfe45c2e48bafc3, a89e3683635386818adb399a239b500c196ee3f2.
- Build/verification pending. Do not install until the APK archive inspection and embedded-server import verification pass. Next: inspect the Actions run triggered by the latest workflow commit and report run number, artifact name and verified embedded file list.


### Latest CI checkpoint
- Build run #39 / ID `52865056962`, source commit `5bfe738d5124d49c6ebeb59b6836225b1602a2ef`.
- Still in progress at the manifest rebuild step; the Research PCAPdroid download is authorized with GH_TOKEN in this corrected run. No candidate artifact or embedded-module verification result yet.
- Expected artifact name if successful: `Barbosa139-srv-39`. This is only the configured name, not a published artifact yet.
- Next: poll run #39 through data generation, transplant verifier, signing and artifact upload. Do not install until verifier output lists all embedded runtime modules and confirms alpha_srv imports them.


## Latest handoff — 2026-12-31

- Run #39 (ID `52865056962`) is **cleared for installation**. Artifact `Barbosa139-srv-39`; signed release APK `Barbosa139-srv.apk`; SHA-256 `90a8d4fd0e45054c9cc01dfc7dd996cb100ff0c5f899a29d329cacbbc51b776b`.
- Embedded `app.imy` import verification passed for `alpha_srv`, routing helpers, and TCP/UDP modes 1, 15, 101. The individual file-size gap is accepted as non-blocking. Do not build another APK for this.
- Zombie PvE Slice 1 is now specified in `LOCAL_MATCH_PROGRESS.md`: Revolta Mortal (mode 101), Normal difficulty; <=3-second start; saved-look owned local character; killable zombie waves; final boss; boss-defeated win and player-health-zero loss; both outcomes show results then return to lobby.
- The slice contract uses Smokey 2022 only for authoritative match lifecycle/state rules and 1.39 captures/client serializers for all wire messages. No 1.70 packets are to be copied. Exact 1.39 PvE wave/boss/damage/death/result message mapping remains open.
- Full backlog remains OPEN: original 1.39 mode inventory, Classic BR, Zombie PvE beyond Slice 1, Ranked BR (route unverified), Clash Squad, Big Head (availability unverified), and Custom Rooms (later).
- No APK build is authorized until Slice 1 reaches its finish line and PC/wire checks pass. Next work is protocol research and server-side state/test design; user can install existing run #39 and provide mode-101 observations.
- Keep HighFPS three-key write unchanged; High FPS and Shadow toggles remain separate open items.


## Mandatory PvE reference correction — 2026-12-31

Read `PVE_REFERENCE_CORRECTION.md` (root-level correction is also recorded in both progress/handoff files) before continuing Zombie PvE work. Smokey 2022 has no Revolta Mortal/Zombie PvE or boss and is not a PvE state-rule reference; its bot logic is BR/CS-only. Training is Smokey-only and excluded from 1.39. Base PvE sequence/timing on `zbi.pcap`, and base spawn/state semantics on exact 1.39 classes such as `PVEAISpawnPoint` and `AISpawnInfo`, with addresses and cross-references independently verified. The previous Smokey-for-PvE statement is superseded. Run #39 has been reported tested/confirmed by the user, but the exact device observations remain unspecified.


## 2026-12-31 — Immediate next step: ChoosePVEPrimaryWeapon

Run #39 is confirmed for install/server startup only. User has not entered Revolta Mortal or tested gameplay. The only PvE interaction was tapping the Zombie menu weapon option, which generated two `POST /ChoosePVEPrimaryWeapon` calls; current server returned UNKNOWN/empty replies. Read `PVE_WEAPON_SELECTION_INVESTIGATION.md` for the confirmed/unresolved evidence ledger.

Next: trace exact 1.39 request DTO + fields/tags/types, response DTO + client callback, and the next outbound request/transition after success. Correlate with `zbi.pcap` only if that event is actually present. Current repo handler has no route. Do not invent a success reply, field layout or next request. No APK build. Keep scope limited to Revolta Mortal mode 101, Normal; no gameplay pass is claimed.


## 2026-12-31 — Latest investigation checkpoint

Two separate analysis threads; do not mix their evidence:

1. **Zombie PvE weapon selection:** run #44 metadata confirms request DTO TypeDefIndex 5233 with `primary_weapon_id: UInt32` and `group_id: UInt64`; caller RVA 0x01564AC0 and callback RVA 0x01565B5C. ProtoMember numeric tags, response DTO/fields, callback success behavior and next request remain unresolved. Continue from `PVE_WEAPON_SELECTION_INVESTIGATION.md`.
2. **LDPlayer graphics whitelist:** user reports High FPS, Shadow and Brightness rows appear in LDPlayer 64-bit. High FPS visibility proves bShowHighFramerateUI=true on the selected row. Shadow visibility may be due to an existing ShowShadow preference key or the row's bEnableRTShadow flag. Brightness is not part of the whitelist schema and needs a separate UI-gate trace. Run #44 confirms matcher inputs are Unity device model, processor type, graphics device name and system memory. CPU/GPU non-empty row fields are case-insensitive equality constraints; RAM range changes ranking; model uses a weighted distance comparison whose helper is now queued for focused disassembly. Actual LDPlayer values/winning row are unknown; do not claim Pad 6 match. Continue from `LDPLAYER_WHITELIST_MATCH_INVESTIGATION.md`.

Analysis target commits:
- 657809e5 — add exact model string-distance helper to focused target set.
- 9440d6a9 — add weapon caller/callback, request accessors and ProtoMember generator addresses.

No APK build, device spoof, whitelist edit, or PlayerPrefs mutation. The existing Run #39 device result remains install/server-startup only; no PvE gameplay pass.


## 2026-12-31 — Zombie PvE weapon-selection clarification

Slice 1 weapon selection is **only the main weapon**. Three total slots: main weapon (MP5 default, other owned weapons selectable), fixed bat melee, fixed USP sidearm. Special tab and Character tab can change the main weapon. First round spawn is in the graveyard on the special PvE map. Do not implement bat/USP as selectable requests or create four weapon slots.

Evidence correction after inspecting run #44 artifact 18253196056:
- DTO fields/types confirmed: `primary_weapon_id: UInt32`, `group_id: UInt64`.
- Numeric ProtoMember tags **not decoded**: generated `types.cs` strips attribute constructor args; metadata only lists generator addresses 0x0041B3E8 and 0x0041B3FC. Need generator body disassembly.
- Callback metadata signature is `(HttpErrorCode, Object res)`; concrete response type and success handling are unresolved. Do not assume generic success or empty body.
- Account model exposes `CSGetBackpackRes.selected_items/items`, `SelectedItems.pve_primary_weapon_skin`, `CSSharedAvatarData.pvePrimaryWeapon`, and PVE model accessors `PrimaryWeapon`, `AvatarDefaultWeapon`, `CurrentAvatarDefaultWeapon`, `AllPVEWeapons`, `WeaponIsUnlock`. Account-backed weapon selection is a strong inference; exact MP5 ID, field-to-request flow, and group_id semantics are not yet proven.

Continue analysis only: disassemble request caller, callback and both ProtoMember generators; trace Special/Character tab callsites and saved account data flow. No build.


## Priority order (2026-12-31)
Make Zombie PvE playable first (Slice 1: Revolta Mortal / Normal). FPS toggle/graphics settings work comes after the PvE slice is playable and validated. Do not start the FPS-toggle implementation ahead of Zombie PvE. Weapon-trace work in this checkpoint remains analysis-only; no APK build.


## 2026-12-31 — Run #181 weapon request capture

Read `PVE_WEAPON_SELECTION_INVESTIGATION.md` for the complete ledger. Run #181 (ID `52883019411`) completed successfully; artifact `legendary-barbosa-139-match-replay-candidate`, ID `18295138586`, digest `sha256:0d9af5ffb5a9cc4590c3cce716992dd6e89ea3b1035089baa14cf3447b165aa0`. User reports the pre-match MP5 tap emitted `POST /ChoosePVEPrimaryWeapon` body `08 c2 ff c4 b0 03`: field 1 varint `907100098 / 0x36113FC2`, with no other fields. Exact 1.39 DTO metadata confirms field 1 is `primary_weapon_id: UInt32`; the MP5 mapping is currently device-action correlation, not an independently recovered catalogue row. Field 2 `group_id` is absent, but this does not establish default-character semantics or avatar-ID meaning. Callback response requirements and the exact Eve unlock field read by `WeaponIsUnlock` remain unresolved. User reports backpack `local_items=0`, `clothes=4`, Adam only, and Eve must be unlocked before MP5 is accepted. No new APK build. Next: recover weapon catalogue row, disassemble caller/callback, trace groupid source and `WeaponIsUnlock` account field. Keep Zombie PvE first; FPS work later.

## 2026-12-31 — Backpack reply provenance and unlock trace queued

**Repository capture audit:** `docs/server/replies.json` contains one GetBackpack response entry: `POST /GetBackpack`, with declared body length **43,251 bytes**. There is no `GET /GetBackpack` entry in that file. This is important because the user described a captured GET reply while the checked-in 43,251-byte fixture is labelled POST; do not silently treat them as the same transaction or method. The local server's `POST /GetBackpack` response observation (`local_items=0`) is separate from the captured fixture and does not establish what the client-side unlock check consumes.

The 43,251-byte fixture was decoded structurally: top-level fields 1 and 2 are present, followed by **1,773 repeated field-3 nested records**. The nested record's numeric ProtoMember tags have not yet been fully verified, so no item ID is being labelled Eve and no ownership flag is being guessed from provisional field numbers.

**Exact 1.39 method metadata:** `UIModelPVE.WeaponIsUnlock(UInt32)` is at RVA `0x01565480–0x01565614`. Related methods and the data path were added to the focused Ghidra target set, including `UIModelPVE.PrimaryWeapon` (`0x01564908`), `AvatarDefaultWeapon` (`0x01564D4C`), `CurrentAvatarDefaultWeapon` (`0x01564EDC`), `AllPVEWeapons` (`0x01564FE8`), `AvatarAssociatedWithDefaultWeapon` (`0x01565614`), `CSSharedAvatarDataManager.FindAvatarDataByPVEWeapon` (`0x01E44248`), `UIModelInventory.RequestBackpack` (`0x01105D8C`), `UIModelInventory.UpdateBackPackInfo(CSGetBackpackRes, Boolean)` (`0x011087E4`), and avatar-backpack dictionary processing.

**Analysis-only workflow:** Run **#60**, ID `52896762622`, was triggered by target-list commit `20e0069cd284c2c5a5a189bafd9a4119774ef20e`. At this checkpoint the workflow has successfully installed Ghidra/PyGhidra, built Il2CppInspector, and downloaded the exact 1.39 native library + metadata; metadata generation is still in progress. It is not an APK build. Await its decompilation output before answering whether `WeaponIsUnlock` reads `CSGetBackpackRes.items`, `selected_items`, or a different avatar ownership structure.

**Current answer status:** Which HTTP method the client actually uses for the unlock source, Eve's exact item ID, and the owned marker are still **UNRESOLVED**. The 43,251-byte checked-in fixture is a POST response, not a GET response. No build started.


## 2026-12-31 — Run #60 retry checkpoint
Run #60 (ID `52896762622`, attempt 2/job `163778027114`) failed because the runner shut down during Il2CppInspector metadata generation. No decompilation output or artifact was produced. The PVE unlock question is still unresolved; do not treat this as a negative code finding. See `PVE_WEAPON_SELECTION_INVESTIGATION.md` for the exact status and next analysis-only step. No APK build.


## 2026-12-31 — Diagnostic GetBackpack candidate #183
The POST `/GetBackpack` route now temporarily returns the exact captured 43,251-byte inventory via the existing GET lookup/path fallback, and logs when the diagnostic route is active. The regression test now asserts byte-for-byte equality. Test workflow #571 passed. Incremental candidate build #183 (ID `52903648227`) passed the protocol-test step and is still running at the existing integrated build download step. Artifact name and SHA-256 are pending. Once available, install on Pad 6, open Zombie PvE weapon selection and tap MP5; record whether the Eve message disappears. This is diagnostic only; no final ownership implementation or unrelated gameplay changes.


## 2026-12-31 — Diagnostic GetBackpack candidate #183 completed
Incremental candidate build workflow #183 (run ID `52903648227`, head SHA `76803faf390891e550df3fa151d1bac508430798`) completed **successfully**. All 13 candidate steps passed, including syntax/protocol regression tests, incremental patch, Chaquopy payload verification, APK signing, final DEX redirect verification, and artifact upload. Artifact: `legendary-barbosa-139-match-replay-candidate` (artifact ID `18304533289`, ZIP size 719,356,047 bytes). GitHub artifact SHA-256 digest: `6d2312ef1ab6cf88123b45f32e7edc996b43e9bd7f98a167563fc16b11e48b7e`. The diagnostic candidate is built; **Pad 6 runtime validation is still pending**. Install it, open Zombie PvE weapon selection, and tap MP5. Record whether MP5 is accepted without the Eve message. Do not treat build success as proof that the client uses this response or that Eve ownership is fixed.


## 2026-12-31 — Pad 6 diagnostic result: captured backpack is insufficient

**CONFIRMED — user-reported device result, candidate #183:** The diagnostic route logged the 43,251-byte captured-inventory route as active. User selected Eve in the character section, then tapped MP5 in Zombie PvE weapon selection. MP5 still displayed a purchase button with Eve's icon and opened the store, where Eve was listed for gold. Therefore the captured 43,251-byte backpack response does **not** satisfy the unlock condition in this tested flow. This is a negative result for the captured-backpack-only hypothesis; it does not yet identify the actual ownership field.

**CONFIRMED — device-reported weapon IDs:**
- MP5 while Adam selected: decimal `907100098` = `0x36113FC2`.
- MP5 while Eve selected: `0x36113F74`.
- Difference: `0x4E` (78).
The observed ID changes with selected character. This confirms per-character variation in the emitted ID for these two tested selections, but does not establish a general arithmetic formula or prove that the ID is literally `base + avatar offset`.

**CONFIRMED from exact 1.39 metadata (`types.cs` in artifact #44):**
- `CSSharedAvatarData` (TypeDefIndex 3203) has `iID` and `pvePrimaryWeapon` (field offset `0x84`).
- `UIModelPVE.AvatarDefaultWeapon(uint avatarId)` exists at RVA `0x01564D4C`; `CurrentAvatarDefaultWeapon()` at `0x01564EDC`; `WeaponIsUnlock(uint weaponID)` at `0x01565480`; `AvatarAssociatedWithDefaultWeapon(uint weaponID)` at `0x01565614`.
- `CSSharedAvatarDataManager` has `m_dictIdToAvatarData`, `m_dictGenderToAvatarData`, and `m_DefaultPVEWeapons`; it exposes `AllPVEWeapons()` and `FindAvatarDataByPVEWeapon(uint weaponID)`.
- `UIModelAvatar` has `m_DictBackpackAvatar` (dictionary by gender to `List<CSSharedAvatarData>`), `m_Avatars` (dictionary by avatar ID to `AvatarData`), and methods `GetBackpackAvatarDict()` / `AfterGetBackPack(...)`.
- `CSGetBackpackRes` has `wallet`, `selected_items`, and `items`; `SelectedItems` includes `avatar_id` and `pve_primary_weapon_skin`. These fields are distinct from the shared-avatar static data's `pvePrimaryWeapon`.

**INFERRED, not confirmed:** `CSSharedAvatarData.pvePrimaryWeapon` plus `AvatarDefaultWeapon(avatarId)` / `AvatarAssociatedWithDefaultWeapon(weaponID)` strongly suggest a per-avatar default-weapon mapping, likely explaining why the MP5 request ID differs when Adam vs Eve is selected. The exact method body is not in artifact #44, so the formula and direction of mapping are not proven.

**UNRESOLVED — requested ownership/purchase trace:**
1. We cannot yet state which field marks Eve as owned or prove that `WeaponIsUnlock` reads `m_DictBackpackAvatar`, a character/profile list, `CSGetBackpackRes.items`, or another field. `m_DictBackpackAvatar` is a plausible avatar-list candidate, not a proven ownership gate.
2. The two observed MP5 IDs prove the selected-character-dependent ID changes for those test cases, not a general base-plus-offset formula. Exact callsite and body of `AvatarDefaultWeapon` / `WeaponIsUnlock` are still needed.
3. `WeaponIsUnlock` is a bool method and likely participates in the UI unlock decision, but the current evidence does not prove that the purchase button is directly selected by its false return, nor what the method reads.

**Analysis artifact limitation:** Run #44 artifact `139-feature-method-decompilation` was downloaded and inspected. It contains `types.cs`, `metadata.json`, `139-feature-methods.txt`, and a disassembly report, but the report does not contain the machine-code bodies for `WeaponIsUnlock`, `AvatarDefaultWeapon`, `AvatarAssociatedWithDefaultWeapon`, the relevant avatar-list builders, or the purchase-button UI caller. Run #60 failed during Il2CppInspector metadata generation and produced no artifact. Do not present metadata signatures/field declarations as method-body proof.

**Next step — analysis only, no APK build:** extend the exact 1.39 disassembly target set and emit method bodies for `UIModelPVE.WeaponIsUnlock`, `AvatarDefaultWeapon`, `CurrentAvatarDefaultWeapon`, `AvatarAssociatedWithDefaultWeapon`, `CSSharedAvatarDataManager.FindAvatarDataByPVEWeapon`, `UIModelAvatar.GetBackpackAvatarDict`, `AfterGetBackPack`, `UpdateAvatarList`, `UpdateAvatar`, `UIModelInventory.UpdateBackPackInfo(CSGetBackpackRes, bool)`, plus the UI method that renders the PvE weapon purchase/owned state. Trace callers and field reads/writes. Only then label the ownership structure and purchase-button branch confirmed. No build authorized or started.


## 2026-12-31 — Priority switched to playable Zombie PvE match (no build)

User priority: pause Eve/weapon ownership tracing and make mode 101 (Revolta Mortal, Normal) enter a real playable match. Order: (1) start in about 3 seconds; (2) spawn this install's own character and make the camera follow it; later (3) live zombie waves/damage/death; (4) boss win/player-health-zero loss, results and return to lobby. No APK build or guessed packet implementation is authorized at this checkpoint.

### Step 1 — match start

**CONFIRMED from current `docs/server/srv_139.py`:**
- Main TCP service is `127.0.0.1:10701`. `tcp_conn` parses the client's six-byte cmd=3 request, extracts `mode_value`, and starts `MODE_TCP_SCHEDULES[mode_value]` through `send_mode_tcp_schedule`.
- The sender replays captured mode-specific frames at their original relative `delay_ms`; it does not compress or synthesize a fresh match start.
- For mode 101, the captured TCP schedule has one ACK, 30 status frames and one `MatchmakingSussNtf`; the final notification is currently delayed about **73,045 ms**, so the existing replay cannot meet the ~3-second target.
- The success notification is a 1.39 cmd=3 server frame. Existing parser validates its nested endpoint, opaque token, 16-byte match secret and metadata fields 6/7/8; the mode-101 metadata is `map_id=6`, `game_mode=101`, `match_mode=1`. The server rewrites the advertised match endpoint to local UDP `127.0.0.1:10112`.
- Once the client starts sending UDP, `udp_serve` associates the source IP with the pending mode and selects `flow_type=direct_pve` for mode 101.

**Smallest proposed server change — INFERRED, not implemented:** add a mode-101-only schedule timing transform that preserves the captured ACK/status/success frame bytes and their order but compresses the cumulative schedule to finish around 2.5–2.8 seconds. Do not remove the status frames or fabricate a new success notification. Keep PvP mode schedules unchanged. Runtime acceptance of the shortened cadence must be checked on device.

**Client message needed — CONFIRMED family, exact timing acceptance INFERRED:** client cmd=3 match-start request → ordered captured cmd=3 ACK/status replies → `MatchmakingSussNtf` with mode 101/map 6/match mode 1 and local UDP endpoint/secret → client UDP HELLO and direct-PvE command-100 traffic. The client must enter the actual PvE scene within ~3 seconds; TCP success alone is not the pass.

### Step 2 — own player spawn and camera follow

**CONFIRMED from current server source:** mode 101 currently selects `direct_stream` and replays the entire captured direct-PvE UDP stream (38,030 packets over about 913 seconds) when the first client cmd=100 arrives. It does not maintain a per-client live player entity or synthesize state from the saved profile. The stream is replayed as recorded traffic; `process_udp_packet` itself only handles HELLO/ACK/heartbeat and logs cmd=100.

**CONFIRMED from exact 1.39 `types.cs` metadata (artifact #44):**
- `MatchGame` owns `m_ReplicationEntitis` and `m_CameraControllerManager`; it exposes `RegisterRepEntity`, `UnRegisterRepEntity`, `OnSyncReplicationData`, and `GetCameraControllerManager`.
- Production match-session class `uMXDrLu` derives from `MatchGame` and implements `ISessionHanlder`; it owns/returns a `MatchGameClient` and has `OnConnected`, `OnDisconnected`, update and callback methods. This is the production path to disassemble next.
- `MatchGameClient` derives from `GCommon.NetworkClient` and owns a `UDPSession`, send/receive streams and UDP message queue. This is the custom game UDP transport; do not confuse it with the separate Unity HLAPI `PlayerSetup` class.
- `PlayerSetup` is a Unity `NetworkBehaviour` with `OnStartLocalPlayer`, `CmdCreateChar(savedPlayer, avatarId)`, `RpcCreateChar(savedPlayer, avatarId)` and `UMAFinished`. Its existence is confirmed, but its participation in the mode-101 production spawn path is **not yet proven**.
- The shared RUDP command enum confirms IDs: `RUDP_JOIN_MATCH=100`, `RUDP_PLAYER_JOIN=101`, `RUDP_BATTLE_START=110`, `RUDP_JOIN_MATCH_FINISHED=130`, `RUDP_AI_Create_Batch=417`, `RUDP_AI_Culling_Batch=418`, `RUDP_AI_DEAD=419`, `RUDP_PVE_ROUND_NOTIFY=431`, `RUDP_PVE_PLAYER_DAMAGE=432`, and `RUDP_SHOW_MATCH_RESULT=451`. Enum names/IDs are metadata-confirmed; direction, exact payloads and the production mode-101 handler semantics still need disassembly/capture correlation.
- The `StressTest.RobotClient.GameBase` metadata has callbacks named `OnMsgJoinMatchRes`, `OnMsgPlayerJoin`, `OnMsgBattleStart` and `OnMsgMatchEnd`, with message DTO types `u007FnSa_rX`, `i_u0080u0080tuP`, `B_vNjXD` and `GSwbdM_`. This is a stress-test harness, not proof of the production handler path; use it only as a message-family lead.
- `PVEAISpawnPoint` exposes `Id`, `SpawnAIType`, `SpecificPathGroupId`, `AttackSafeDoorId`, `isGroundPoint`, `isBossOnly`, and `RoundsId`. `AISpawnInfo` exposes `AIType`, `AISkinID`, `SpawnNum`, `HealthScaleOnBase`, `SpeedScale`, and `isBoss`. `RoundInfo` exposes `RoundID`, `GeneralHPScaleOnBase`, `IsRoundEndTeleport`, `RoundAISpawnInterval`, and `AISpawnInfos`. `PVEHyakkiMatchConfig` exposes `GeneralSpawnMaxAliveCount` and `DifficultyRelatedConfigs`. These define level/config data, not a complete server spawn packet contract.

**Smallest proposed server change — INFERRED, not implemented:** stop treating the captured 913-second direct-PvE stream as the live authority for this client. Keep only the verified initial transport/session handshake, then create one per-install player record from the saved local profile and emit a single correctly mapped self-player join/initial-state sequence with a unique player ID and the real avatar/appearance payload. Do not replay another capture's player transforms as the local player. Exact send order and payload bytes must wait for production `uMXDrLu`/`MatchGame` handler and serializer evidence.

**Client message needed — PARTLY CONFIRMED / PARTLY UNRESOLVED:** command families `RUDP_JOIN_MATCH (100)` and `RUDP_PLAYER_JOIN (101)` exist, and `RUDP_BATTLE_START (110)` exists. The precise server response direction, fields and order that create the owned local player are not yet proven. The production `MatchGame` replication/ownership path must be traced to show how a received player record becomes the local entity and how `CameraControllerManager` attaches to it. `PlayerSetup.CmdCreateChar`/`RpcCreateChar` must not be assumed to be the correct mode-101 wire path without that trace.

### Why the current result looks wrong

**INFERRED:** blind replay of a captured direct-PvE stream can reproduce another session's position/state and cannot guarantee that the current local profile is assigned an owned player identity. That is a credible explanation for the odd camera angle and missing own character, but it is not yet a confirmed root cause. The next trace must prove the production handler and camera ownership chain before changing packets.

### Next analysis-only work

1. Disassemble `uMXDrLu.OnConnected`, `OnDisconnected`, its four callback methods, `MatchGame.OnSceneLoaded`, `RegisterRepEntity`, `OnSyncReplicationData`, and all `MatchGameClient` connect/send/receive methods.
2. Resolve the production registration/dispatch for RUDP IDs 100, 101, 110 and 130, then recover the exact DTO serializers/deserializers and which message creates/owns the local player.
3. Trace `CameraControllerManager` local-player selection and the player/UMA appearance construction path; determine whether `PlayerSetup` is used in mode 101 or is an unrelated HLAPI path.
4. Correlate the first direct-PvE capture packets with those exact handlers. Separate the initial join/own-player bootstrap from later remote-player/AI replay.
5. Only after step 1/2 wire contracts are established, implement the minimal mode-101 schedule compression and local-player bootstrap. Unit/protocol checks first; **no APK build yet**.

Weapon ownership work is paused. Do not resume it unless it becomes the direct blocker to creating the player's initial character; use the selected/default weapon temporarily only if the verified spawn contract requires a value.


## 2026-12-31 — Production PvE join/camera trace narrowed (analysis only)

This pass added the exact production match/session and player-join methods to `tools/disassemble_139_methods.py` so the next native-method analysis run can extract their bodies. The target expansion was committed as `c954f341b0adf68260d0774a5db8b42c3710f7cf`. The metadata target names were checked against artifact #44's `metadata.json`; the requested symbols exist. No analysis workflow was run from this commit and no APK was built.

### Step 1 — what the client waits for

- **CONFIRMED:** the captured mode-101 TCP schedule sends the `MatchmakingSussNtf` success notification only after the long recorded delay (about 73,045 ms). The server schedule is therefore the immediate source of the wait in the current implementation.
- **CONFIRMED from client disassembly:** `LobbyServiceConnectionHandler.OnMsgMatchMakingSussNtf(uint ret, byte[] data)` is the client handler for the success notification (RVA `0x01CF86EC`). It deserializes the notification and reads/stores its `match_id`, `server_addr`, `secret`, `prepare_token`, `sleep_ms`, `map_id`, `game_mode`, and `match_mode` fields. The `sleep_ms` getter at `0x0232BB48` simply reads the field at offset `0x1C`; the handler stores that value in match-making state. It is not the 73-second server-side schedule delay.
- **CONFIRMED:** a separate `OnMsgMatchMakingStartNtf` handler exists at `0x01CF8FCC`; its body posts its own UI/model notification (message ID `0xDD`). The success handler is distinct.
- **INFERRED:** the client is waiting for the server's success notification to advance from matchmaking into the match-session setup; no evidence so far shows that it waits for a special extra packet during the 73-second gap. The captured 30 status frames are still required to remain in order per the task, but their necessity for the client's state transition has not been proven. Do not remove them. The minimal safe candidate remains mode-101-only schedule compression, preserving every original frame and order.

### Step 2 — own player and camera path

- **CONFIRMED from exact 1.39 metadata:** the production custom-UDP handler class `UekDT` has a method `u0080qUe_u0081m(i_u0080u0080tuP)` at RVA `0x00AD35C4`. The same DTO type `i_u0080u0080tuP` is used by the stress-test `OnMsgPlayerJoin` callback, so it is a strong player-join message-family match. Exact registration to enum ID 101 still needs the handler-constructor/dispatcher method body.
- **CONFIRMED:** the DTO `i_u0080u0080tuP` contains `x_ya_u0080F`, a uint field, and `NaLeUvx`. `x_ya_u0080F` itself carries player identity/profile/equipment-like fields (including a 64-bit value, uints, strings, nested data and a list); `NaLeUvx` carries additional uint lists and fields. Field meanings and wire field semantics are not yet decoded.
- **CONFIRMED:** `PlayerNetwork` derives from `Player` → `AttackableEntity` → `COWReplicationEntity` → `ReplicationEntity`. It has two methods accepting the same player-join DTO: `w_EKynB(i_u0080u0080tuP)` at `0x0094C728` and `EGHhYfA(i_u0080u0080tuP)` at `0x00953660`, plus `InitProperties(object,bool)` at `0x0094EB08`. This ties the player-join DTO to the production PlayerNetwork class at the signature level.
- **CONFIRMED:** `ReplicationEntity.OnReplicationBind(uint)` exists at `0x01AA2058`; `COWReplicationEntity.IsLocalEntity()` and `RegisterEntity()` exist at `0x017D8914` and `0x017D89B8`; `MatchGame.RegisterRepEntity(ReplicationEntity)` exists at `0x01D09FD4`. These are the replication/registration stages to trace.
- **CONFIRMED:** `CameraControllerManager.ChangeCamera(Follow,...)` exists at `0x017D0384`; `CameraControllerBase.LateUpdate` exists; `FollowCamera` has a `Player` property and methods that read player/target state. **INFERRED:** the local-player ownership decision likely feeds this follow-camera path, but the exact owner-to-camera call chain is not yet proven.
- **CONFIRMED:** the metadata provides all these method RVAs, but artifact #44 does not include the required native method bodies. The target list has now been expanded for the production callbacks, join DTO serializers, PlayerNetwork join helpers, replication bind/register methods, MatchGame registration, camera manager and FollowCamera. A new native disassembly artifact is still required before writing server payloads.

### Combined candidate / device-test status

**NOT IMPLEMENTED / NOT BUILT / NOT DEVICE-TESTED.** There is no run number or artifact name for this pass. The current evidence is sufficient to identify the client-side success-notification gate and narrow the production player-join chain, but not sufficient to safely synthesize the own-player join packet or camera ownership state. Do not create a guessed candidate. Next: run the expanded native-method extraction; resolve UekDT registration for command 101, DTO serialization, PlayerNetwork initialization, local-entity registration, and FollowCamera target selection. Then implement both Step 1 and Step 2 together in one mode-101-only candidate, with stage logs for match start, scene load, entity registered, owner set and camera attached, and perform one Pad 6 test. Weapon ownership remains excluded/paused.


## 2026-12-31 — Verify PlayerNetwork.w_EKynB export name and correct camera targets

### Exact export verification

The prior reference to `PlayerNetwork.w_EKynB` was **not invented**, but the earlier reply did not clearly distinguish the export's managed name from its native metadata symbol. Verified directly against artifact #44's extracted files in `139-feature-method-decompilation.zip`:

- `types.cs`, TypeDefIndex 4255, declares exactly: `private void w_EKynB(i_u0080u0080tuP Ku0080Uu0080gwT)` at RVA range `0x0094C728–0x0094D248`.
- The corresponding `metadata.json` address-map entry is `PlayerNetwork_w_EKynB`, virtual address `0x0094C728`, signature `void PlayerNetwork_w_EKynB(PlayerNetwork*, i_u0080u0080tuP*, MethodInfo*)`, .NET signature `Void w{EKynB(i{\\u0080\\u0080tuP)`.
- The same export declares `private void EGHhYfA(i_u0080u0080tuP)` at `0x00953660–0x00954158`; metadata symbol `PlayerNetwork_EGHhYfA`.
- `139-login-graphics-disassembly.txt` contains cross-reference/field-store observations for both method addresses, but **does not contain their complete method-body disassembly**. Therefore the two functions' roles and their ownership effects are still unproven. The earlier wording that treated the signatures as a traced spawn chain was too strong; treat them as candidates until body inspection.

### Correct camera getter targets

Metadata confirms these exact methods:
- `Player_get_MyFollowCamera()` at `0x008E77A0`, returns `FollowCamera*`.
- `FollowCamera_zn_F_NQ()` at `0x011DE874`, returns `Player*` (the managed property in `types.cs` is obfuscated as `NV}waG`).
- `CameraControllerManager_ChangeCamera(...)` at `0x017D0384`.
- `COWReplicationEntity_IsLocalEntity()` at `0x017D8914`.
- `COWReplicationEntity_RegisterEntity()` at `0x017D89B8`.
- `ReplicationEntity_OnReplicationBind(uint)` at `0x01AA2058` and `ReplicationEntity_InvokeInitialCallback()` at `0x01AA2140`.
- `MatchGame_RegisterRepEntity(ReplicationEntity)` at `0x01D09FD4`.

The `Player` type has a private `FollowCamera` field `IFYckpO` at offset `0xD8`. This confirms the Player/FollowCamera association at the type-layout level, but not who assigns it or which player is selected as the local camera target.

The disassembly target list was corrected/expanded to include `Player_get_MyFollowCamera` and `FollowCamera_zn_F_NQ`, in addition to `PlayerNetwork_w_EKynB`, `PlayerNetwork_EGHhYfA`, replication ownership, registration and camera-switch methods. Script change commit: `e89e55b3e188d50ab3426fc3c0d02f804311372a`.

### Method-body trace status / next gate

**NOT YET COMPLETE.** Artifact #44 contains `types.cs`, `metadata.json`, a feature-methods disassembly subset and login/graphics xref report; it does not contain the native `libil2cpp.so` bytes needed to disassemble these exact bodies. The existing extraction script needs the matching 1.39 ARM32 native library plus metadata. Do not substitute signatures, type layouts, or xrefs for body-level proof.

Next extraction must inspect: `UekDT_u_u0080qUe_u0081m` (production join DTO handler), both `PlayerNetwork` DTO consumers, `PlayerNetwork_InitProperties`, `ReplicationEntity_OnReplicationBind`, `COWReplicationEntity_IsLocalEntity/RegisterEntity`, `MatchGame_RegisterRepEntity`, `Player_get_MyFollowCamera`, `FollowCamera_zn_F_NQ`, `CameraControllerManager_ChangeCamera`, and the relevant `uMXDrLu` callbacks. Establish who sets local ownership and exactly how the Follow camera gets its Player target. Only then implement the combined mode-101 candidate. **No build, no device test, no weapon-ownership work.**


## 2026-12-31 — Static recovery investigation: route remains open

Inspected the existing Studio key-inspection export (artifact #18262401160), resource-manager native decompilation report (artifact #18261747395), Research release metadata, and GitHub Actions run #187.

- **CONFIRMED:** Research release contains the exact 1.39 `libil2cpp.v7a.so` (48,302,516 bytes; SHA-256 `2c940d89b4ae6ca5e8733a3adc258fc63ececae384fdc8551cfe21508e50b011`) and `global-metadata.dat` (12,411,204 bytes, metadata v23). This corrects the earlier local-only limitation: the library is not in artifact #44 or the mounted local workspace, but the CI workflow can download it from the Research release.
- **CONFIRMED:** the Studio export's metadata report contains 9,965 types and 73,946 methods, but the key-inspection artifact itself contains selected metadata, an archive inventory and generated key-source stubs—not native method bytes or post-decryption method bodies. `ResDecryption.Decryption` and `Key.InitVectorKeys` are represented with unresolved native-intrinsic placeholders; `Key.Keys` is a null-return stub.
- **PARTIAL NATIVE EVIDENCE:** the resource-manager report includes decompiler output labelled `ResDecryption_Decryption` at `0x01AA2B74` and key getter/helper regions at `0x021F2280`, `0x021F2330`, `0x021F2154`, `0x021F21C8`, and `0x01D16D7C`. Its output contains unresolved indirect calls, broad/suspicious function boundaries, and PIC/unreachable-block warnings. It does not establish a reliable complete decryption algorithm or recover the player/camera method chain.
- **CONFIRMED:** workflow run #187 (run ID `52911882200`, job ID `163811044569`) successfully downloaded the exact native library and metadata, built Il2CppInspector, resolved metadata, extracted 158 selected type declarations and mapped 8 offsets against 179,697 methods. The runner then received a shutdown signal during the resolve/disassembly step; the job was cancelled before uploading a complete spawn-method artifact. This is not a static-analysis failure.

**Decision: static route remains OPEN; do not move to J7 runtime dump or Pad 6 packet experiments yet.** No APK/candidate build and no device test. Next: complete the authorized static method-body review and validate disassembly quality before trusting pseudocode. Keep Step 1 and Step 2 together in one eventual candidate; weapon ownership remains paused. Full evidence and artifact hashes: `docs/research/139-static-recovery-check.md` (commit `5acd0057402cdb914340af667652b546c16a0730`).


## 2026-12-31 — Narrowed static extraction rerun

User explicitly confirmed authorization: their own installed 1.39 game copy, own devices, personal offline use; static native-code analysis is authorized. J7 memory dumping remains off-limits unless static analysis has been fully tried and failed, with any decision to move there reserved for the user.

### Narrow extraction attempts

- Added `tools/disassemble_139_narrow.py` to avoid the broad all-target scanner. It applies the reported 0x4B bytewise XOR transform to the ELF `.text` bytes in memory and disassembles only named spawn/ownership/camera methods.
- **Run #188** (ID `52913857341`): downloaded exact Research binary + metadata and built Il2CppInspector successfully. Narrow disassembly failed because Capstone operand details were not enabled. No artifact uploaded.
- **Run #189** (ID `52913933025`): same setup succeeded; failed immediately on a literal escaped-newline syntax error in the target list. No artifact uploaded.
- Fixed both issues in `tools/disassemble_139_narrow.py` commit `3d44bebcb05e422fc311e0b23bc22c5fc8d678e5`; **run #190** is pending/in progress for the corrected Capstone route.

### Source-level decompilation route

To get actual decompiled bodies rather than assembly alone, added a dedicated Ghidra/PyGhidra workflow that skips Il2CppInspector entirely and consumes the already-resolved exact 1.39 metadata RVAs. It XOR-decodes a temporary working copy of `.text` (key 0x4B), then forces Ghidra to decompile only metadata-bounded method regions.

- Target manifest: `docs/ghidra/139_spawn_targets.txt` (core `ResDecryption` + key getters, production custom-UDP dispatcher, PlayerNetwork DTO consumers, MatchGame registration, ReplicationEntity/COW ownership, Player local/camera getters, CameraControllerManager, all FollowCamera methods, and separate Unity HLAPI owner/authority candidates).
- Workflow: `.github/workflows/inspect-139-spawn-ghidra.yml`.
- **Ghidra run #1** (ID `52914251005`) started at 2026-12-31 06:14 UTC; currently running. This is the primary decompiled-body extraction. No result claimed yet.

### Current status

Static route remains active; no J7 dump, no Pad 6 packet test, no candidate/APK build, and no device test. The HLAPI ownership candidates are explicitly kept separate from the production custom-UDP route; do not assume they are used by mode 101. After the Ghidra artifact arrives, report each target body/read failure with evidence and confirmed-vs-inferred labels. Weapon ownership remains paused.



## 2026-12-31 — Narrow static extraction retry checkpoint

Static recovery remains the default; no J7 memory dump, no Pad 6 packet tests, no candidate/APK build. Added `tools/disassemble_139_narrow.py` and narrowed `.github/workflows/inspect-139-spawn-methods.yml` to decryption/key helpers, PlayerNetwork DTO consumers, production UDP handler candidate, replication/ownership/local-player helpers, MatchGame registration, and FollowCamera/camera manager targets. The first retries #188/#189 failed due to target script setup and then a literal escaped-newline SyntaxError; run #190 used a commit that still contained the malformed line. Fixed it in commit `90a6990536a89c2498d41ae41a1d375b0b5f0489`. Run #191 (ID `52914451625`) uses the corrected script and had completed download/setup-dotnet; Il2CppInspector build was in progress, with resolve and artifact upload pending. Do not report method bodies as recovered until artifact `139-spawn-narrow-method-bodies` is downloaded and reviewed. Full retry details: `docs/research/139-static-recovery-check.md` (checkpoint commit `c75c31bc57cd719e71cc752f70a525d9e56dfdbf`).


## 2026-12-31 — Ghidra narrow run #1 completed; clean-context rerun underway

**Ghidra run #1** (workflow run ID `52914251005`) completed successfully. Artifact ID `18308648263`, ZIP SHA-256 `3479a8a5ce1906d35ad4c44c93945c712c068f417af92e9a20b4b72035a82cce`. Input `libil2cpp.v7a.so` SHA-256 confirmed as `2c940d89b4ae6ca5e8733a3adc258fc63ececae384fdc8551cfe21508e50b011`.

- Ghidra emitted bodies for 71/71 target entries; no `decompile failed` or `no function at this address` entries.
- **44/71** target bodies had `mode-context reset skipped` because Ghidra retained conflicting instructions. This materially limits confidence in those pseudocode bodies. The decompiler also leaves PIC globals and indirect calls unresolved.
- Key results: `MatchGame_RegisterRepEntity` body at `0x01D09FD4` is short and calls `0x024F77CC`, `0x024F77EC`, and `0x01D0A054`; `PlayerNetwork_w_EKynB` and `EGHhYfA` bodies emitted but argument/DTO semantics unresolved; `UekDT_u_u0080qUe_u0081m` visibly makes a virtual call via vtable offset `0x16C`, not enough to map command 101; `Player_get_MyFollowCamera` appears to use cached component references, but the FollowCamera target assignment remains unproven; `CameraControllerManager_ChangeCamera` does update camera-manager state.
- The separate Unity HLAPI route is visible: `NetworkIdentity_SetLocalPlayer` sets local-player/controller fields and `NetworkIdentity_SetClientOwner` constructs an owner-message-like object. This does **not** establish the production custom-UDP path for mode 101.
- Decryption route remains incomplete: `ResDecryption_Decryption` emitted pseudocode but had mode-context conflict, unresolved PIC/global references, and a signature mismatch. Key getters reference helper addresses `0x021F21C8` and `0x02618BE4`; their helper bodies need another focused pass.

Full evidence/target-by-target report: `docs/research/139-spawn-method-decompilation-run1.md` (commit `a23b4c8f4acb7e6e2067cb59f561efdfa95de38d`). Raw workflow artifact remains available for 30 days under artifact ID `18308648263`.

**Clean-context rerun:** added `docs/ghidra/run_map_narrow.py`, which clears every target code range before applying ARM TMode to all target ranges, then decompiles. Workflow run #2 (ID `52914763487`) is queued. This directly targets the 44 context conflicts. Capstone narrow extraction run #191 (ID `52914451625`) is also in progress after the syntax/operand fixes.

No J7 dump, no Pad 6 test, no APK/candidate build. Static recovery is not exhausted. Keep Step 1 and Step 2 together in one future candidate; weapon ownership remains paused.


## 2026-12-31 — Run #191 artifact reviewed

Run #191 (ID `52914451625`) succeeded. Uploaded artifact `139-spawn-narrow-method-bodies` (artifact ID `18308627923`, 7,637,143 bytes). It contains the narrow ARM/Thumb disassembly plus Il2CppInspector metadata/types. Important distinction: **this is disassembly, not high-level decompilation**; no requested native body has yet been output as C-like pseudocode by a decompiler.

Confirmed target bodies present:
- ResDecryption helpers and Decryption (`0x01AA2B74`, 334 instructions).
- PlayerNetwork.w_EKynB (`0x0094C728`, 647 instructions) and EGHhYfA (`0x00953660`, 638 instructions).
- MatchGame.RegisterRepEntity (`0x01D09FD4`, 41 instructions).
- Replication/ownership/local-player methods, including COWReplicationEntity.IsLocalEntity/RegisterEntity, ReplicationEntity.OnReplicationBind/InvokeInitialCallback, NetworkIdentity/ClientScene/NetworkBehaviour helpers, and Player.IsLocalPlayer.
- FollowCamera method family (20+ methods), CameraControllerBase.LateUpdate and CameraControllerManager methods.

Confirmed interpretation:
- MatchGame.RegisterRepEntity obtains `entity.GetReplicationID()` (`0x01AA21EC`) and adds `(id, entity)` to `MatchGame.m_ReplicationEntitis` (Dictionary at this+0x48). Manual pseudocode and evidence are in `docs/research/139-static-recovery-check.md`.
- PlayerNetwork.w_EKynB populates the player's `BaseProfileInfo` (`this+0x4C8`) from `msg.svu007FpCeb` (NaLeUvx DTO). Confirmed metadata-mapped assignments include nickname, banner, headpic, rank, clan, level, skin color, avatar ID, cloth list, and several pass/badge flags. This is profile population, not proof of player instantiation/local ownership/camera binding.
- PlayerNetwork.EGHhYfA is also present but needs full comparison/decompilation before assigning exact role.
- ResDecryption, replication/ownership/local-player and FollowCamera bodies are present as disassembly, not C-like decompiled output.

Next: obtain actual high-level native pseudocode (e.g. Ghidra decompiler) for the selected methods and resolve helper/vtable calls; preserve static-only route. Do not use J7 dump unless static route is exhausted and user decides together. No build, no Pad 6 test, no candidate patch.


## 2026-12-31 — Capstone run #191: join → replication and camera target chain

**Capstone run #191** (ID `52914451625`) completed successfully. Artifact ID `18308627923`, ZIP SHA-256 `9cea8d15d25958daaac7473906a0e07b9dfd830172986234a62f25463675f7bf`. It decoded 66 selected method bodies from the exact 1.39 library after the 0x4B XOR transform.

Key confirmed findings:

- `i_u0080u0080tuP` layout: `x_ya_u0080F*` at `+0x08`, uint `Eu0081nPccr` at `+0x0C`, and `NaLeUvx*` at `+0x10`.
- `UekDT_u_u0080qUe_u0081m` at `0x00AD35C4` handles that DTO and directly calls `uMXDrLu_l__fu0081_J` at `0x00AD3A0C` with the DTO's uint field. `RUDP_PLAYER_JOIN=101` exists in metadata, but the numeric 101 → handler registration still needs confirmation from `UekDT_u_oZhEIs_`.
- `PlayerNetwork_w_EKynB` and `EGHhYfA` copy `NaLeUvx` fields into `PlayerNetwork.EYM_bas` (`BaseProfileInfo`, offset `+0x4C8)) and related profile fields. They are profile/appearance-data routines, not the direct spawn-registration point.
- `COWReplicationEntity_RegisterEntity` checks runtime type metadata and tail-calls `MatchGame_RegisterRepEntity` at `0x01D09FD4` with `this`. `MatchGame` stores `m_ReplicationEntitis` as `Dictionary<uint,ReplicationEntity>` at `+0x48`; its register method calls helper `0x01AA21EC` and tail-branches to `0x006C03CC` with the dictionary, helper result, and entity. Dictionary insertion is strongly indicated; helper semantics are still pending.
- `ReplicationEntity_OnReplicationBind` creates/stores a binding object at entity `+0x20`, with the entity pointer at binding-object `+0x14` and replication ID at `+0x18`, then invokes virtual callbacks.
- `COWReplicationEntity_IsLocalEntity` returns `!helper_0x015F7330()`; the helper is still unresolved.
- `CameraControllerBase.TargetEntity` setter/getter are `0x017CFC6C` / `0x017CFC8C`; base field `_iX_jG_` is at `+0x10`. `CameraControllerManager.ChangeCamera` stores its target argument into the selected controller's `+0x10` field and invokes camera callbacks. `FollowCamera_zn_F_NQ` reads that TargetEntity and returns it as a Player when compatible.
- `Player_get_MyFollowCamera` calls `CameraControllerManager_GetCameraController` at `0x00BBC3AC` with enum 0 (Follow), then caches the returned controller at `Player+0xD8`.
- Still missing: the method that calls `ChangeCamera` with the local Player as target, the registration mapping from RUDP 101 to the UekDT handler, and helper semantics for `0x01AA21EC`, `0x006C03CC`, and `0x015F7330`.

Full assembly findings: `docs/research/139-spawn-static-findings-run191.md` (commit `f3527753570d03613266243ca7240f393635f4ec`).

### Correction: Ghidra run #2 was not the clean-context pass

The first Ghidra workflow update added `run_map_narrow.py` to the trigger paths but accidentally left the command invoking `run_map.py`. Therefore Ghidra run #2 (ID `52914763487`) repeated the old 44 context warnings; it did **not** validate the preclear fix. The workflow command is now corrected in commit `c6882a8fa979e70bfc4344150cc236c611a55185`. Ghidra run #3 (ID `52915343825`) was already in progress on the old command; **run #4** (ID `52915400279`) is the first actual `run_map_narrow.py` execution. It includes the expanded target manifest and corrected CameraControllerManager getter address.

Capstone run #192 (ID `52915273460`) and #193 (ID `52915285463`) are in progress; #193 includes the direct helper-address fix and expanded join/session targets. No J7 dump, Pad 6 test, candidate/APK build, or weapon work.


## 2026-12-31 — RUDP 100 vs 101 registration distinction (run #193)

**Critical correction:** `UekDT_u_u0080qUe_u0081m` is the command-100 JoinMatch handler candidate, not command-101 PlayerJoin. The 1.39 enum contains `RUDP_JOIN_MATCH=100` and `RUDP_PLAYER_JOIN=101`.

- `UekDT_u_oZhEIs_` at `0x00AD886C` contains repeated generic `NetworkClient_1_RegisterHandler` registrations through native body `0x01BACCA8`. The command IDs are loaded into `r1` immediately before those calls.
- Confirmed registration sites include command 100 at `0x00AD8CA0`, command 149 at `0x00AD8D0C`, and command 101 at `0x00AD8D78`.
- Metadata maps generic registration instantiation #5 to DTO `i_u0080u0080tuP`, #6 to `xSu007FX_Sq`, and #7 to `EfBQTtW`. The sequence strongly indicates command 100 → `i_u...` / `UekDT_u_u0080qUe_u0081m`, command 149 → `xSu...` / `UekDT_u_F_jaWu0080K`, and command 101 → `EfBQTtW` / `UekDT_u_Oku0081dGRK`.
- Command 101's registration site and ID are confirmed. The exact delegate method pointer for the 101 site still needs direct static resolution, so the `EfBQTtW` / `UekDT_u_Oku0081dGRK` pairing remains a strong inference, not yet a final confirmation.
- `EfBQTtW` has nested `FHztu0082I*` at `+0x08) and a uint at `+0x0C). `FHztu0082I` carries a ulong, uint and bool. This is the current command-101 payload candidate.

Full evidence: `docs/research/139-rudp-join-handler-registration.md` (commit `edaf11e366464cb1a30f21fa524e54b172ddc111`).

Next target extraction now includes `UekDT_u_Oku0081dGRK`, the PVE session/scene lifecycle, ArenaPlayerManager player creation, PlayerNetwork constructor/profile getter, Player.CreatePlayer, GameFacade local-player/camera getters, and MatchGameClient receive/update callbacks. Capstone run #194 and Ghidra run #5 are in progress.

No J7 dump, no Pad 6 test, no candidate/APK build. Weapon ownership remains paused.



## 2026-12-31 follow-up checkpoint — local identity and camera target

- Capstone run #200 succeeded (artifact 139-spawn-narrow-method-bodies, ID 18310327298). Ghidra run #9 succeeded (artifact 139-spawn-method-decompilation, ID 18309911784). Capstone run #202 succeeded (artifact ID 18308954379).
- PlayerNetwork.w_EKynB at 0x0094C728 is called by PlayerNetwork_InitProperties at callsite 0x0094F008; this is profile population, not proof of owner assignment. No selected direct caller of EGHhYfA was found.
- Player_IsLocalPlayer (0x008D5020) reads Player fields +0x38/+0x3C/+0x40 and calls Player_IsLocalPlayer_1 (0x008E6AAC). The latter first compares a helper-derived identity to a global object's +0x54 field, then compares the 64-bit Player identity against GameFacade_GetLocalPlayerUserID (0x015F5FD4). This is a bool predicate, not the assignment itself.
- CameraControllerBase_set_TargetEntity (0x017CFC6C) writes target at controller +0x10. CameraControllerManager_ChangeCamera (0x017D0384) writes its incoming r3 entity pointer into selected controller +0x10 at 0x017D0458. FollowCamera_zn_F_NQ checks that current target is Player-compatible and validates/falls back. Still need the upstream caller to prove the supplied entity is the local player.
- Ghidra #9 emits C-like text but its output is unreliable (unrecovered registers, bogus loops/unreachable blocks/PIC warnings). It does not provide a trustworthy semantic confirmation beyond method entry/boundary alignment; Capstone remains primary.
- Command 101 registration site 0x00AD8D78 is confirmed, but its delegate method pointer remains unresolved. Do not treat UekDT_u_Oku0081dGRK as confirmed handler. Command 100 handler is UekDT_u_u0080qUe_u0081m, not PlayerJoin.
- Next: resolve command-101 delegate pointer and trace the actual PlayerJoin handler; inspect registration/replication callbacks for owner assignment; trace all callers of CameraControllerManager_ChangeCamera and the source of its r3 argument. No build, J7 dump, or Pad 6 test.



- Metadata cross-check: Player.LlCXrEP is the ulong at +0x38; Player.aCmaLAM is QWiJtu0081D at +0x40. The identity predicate therefore compares the Player's actual 64-bit identity against GameFacade.GetLocalPlayerUserID.
- Corrected COW interpretation: 0x015F7330 is GameFacade.IsOnlineGame; COWReplicationEntity.IsLocalEntity returns its inverse. This is not the Player.IsLocalPlayer predicate. COWReplicationEntity.RegisterEntity tail-branches to MatchGame.RegisterRepEntity after a game/runtime-type check; neither visible body writes a Player local flag. ReplicationEntity.OnReplicationBind stores replication-wrapper state and calls virtual callbacks, but no explicit Player local flag store is confirmed.



## 2026-12-31 confirmed local-player/camera checkpoint — Capstone #212/#213, Ghidra #13

- Confirmed assignment method: `yTXBUny_u0082nl_A_f` at `0x00E68808`. It calls `Player.IsLocalPlayer(ulong,QWiJtu0081D)`; on true it stores the created Player into `yTXBUny.clPeVU_` at offset `+0x10` (instruction `0x00E68DCC`). `GameFacade.CurrentLocalPlayer()` reads the same field through getter `0x00E5BDB4`.
- In the same true branch, it gets the Follow camera controller (`FbFMXjr.Follow=0`, generic controller type FollowCamera) and calls `CameraControllerBase.set_TargetEntity` at `0x017CFC6C` from callsite `0x00E68E54`, passing the just-stored local Player pointer. This directly proves FollowCamera target = local Player.
- Identity check: Player QWi identity is compared with a global client/game identity value loaded via +0x54; if unequal and account ID nonzero, compare the 64-bit account ID against `GameFacade.GetLocalPlayerUserID()` at `0x015F5FD4`. This is both client identity and account-ID matching, not a simple bool flag.
- Production command-100 JoinMatch handler `UekDT_u_u0080qUe_u0081m` at `0x00AD35C4` directly calls the assignment method at `0x00AD3764`, passing account ID, QWi ID, and bool from nested `x_ya_u0080F` in the `i_u0080u0080tuP` DTO.
- Command-101 candidate `UekDT_u_Oku0081dGRK` at `0x00AEE9A0` still matches `EfBQTtW` and registration generic type, but exact delegate pointer remains unresolved. Its visible body updates spectator/UI match info; it does not create the local Player.
- Separate UekDT `_gCn_UL` at `0x00AD27C8` accepts `_ChdTZA` and calls the same add-player method at `0x00AD2A44`; command ID remains unresolved. Do not conflate it with command 101 or 149.
- `pGrcqix.yRquIYz` at `0x008E5160` and `pGrcqix.BBYZPMl` at `0x008E5CC0` also call the same add-player method. Their lifecycle/mode role is next to investigate.
- Capstone run #212 artifact ID `18311047407`; run #213 artifact ID `18312246552`; Ghidra #13 artifact ID `18310559198`. Ghidra C-like output is unreliable and does not independently confirm the instruction-level reconstruction.
- `PlayerNetwork.w_EKynB` direct caller remains `PlayerNetwork_InitProperties` at `0x0094F008`; no direct caller to `EGHhYfA` found in scanned ranges.
- No build, no J7 dump, no Pad 6 test. Next: inspect pGrcqix mode/lifecycle and command-101 delegate resolution, then continue replication bind.


## 2026-12-31 follow-up — Capstone #214

- Verified branch HEAD: `980e53c82f74343bfed77f66932ab33018cfa702`. Capstone run #214 (`52922209098`) completed successfully; artifact `18312870227`.
- Command 101 registration confirmed at `0x00AD8D78` / delegate construction `0x00AD8D4C` inside `UekDT_u_oZhEIs_` (`0x00AD886C`), but handler method pointer remains unresolved through GOT/metadata table `0x02D567FC`. No command-101 message type or 64-bit ID store can yet be claimed.
- Local-owner route remains `yTXBUny_u0082nl_A_f` (`0x00E68808`) -> `Player_IsLocalPlayer_1` callsite `0x00E6892C`; matching path stores Player into `yTXBUny.clPeVU_ + 0x10` at `0x00E68DCC`, then sets FollowCamera target with `CameraControllerBase_set_TargetEntity` at `0x00E68E54`. Predicate uses client/game identity and 64-bit account-ID fallback (`GameFacade.GetLocalPlayerUserID`), not a standalone boolean flag.
- Camera manager caller candidate: `yTXBUny_LzK__oY` (`0x00E57914`) calls `CameraControllerManager_ChangeCamera` at callsites `0x00E58424` and `0x00E586FC`. At the second, entity argument `r3` comes from `[sl,#0x0C]` (`0x00E586E8`). It is not yet proven this pointer is the local Player. The earlier `CurrentLocalPlayer()` result at `0x00E57A50` is not yet traced into that argument.
- `Player_CreatePlayer_1` (`0x01002B6C`) is called at `0x00E68C8C` and `0x00E68D28`; it invokes `Player_IsLocalPlayer` at `0x010031FC`, but is not itself the confirmed owner-assignment method.
- Next: resolve command-101 delegate target/message/ID store and trace `[sl,#0x0C]` to determine whether the ChangeCamera caller passes the local Player. No build, patch, J7 dump, or device test.


## 2026-12-31 follow-up — Capstone run #218: client JoinMatch request construction

- Branch HEAD verified as `f782e657171eb06928e0563f80fce51c5a3c5c87` (commit message: identify the client JoinMatch request serializer and send callsite). Push workflow run #218 (`52926421606`) completed successfully; artifact `139-spawn-narrow-method-bodies`, ID `18314165850`, SHA-256 `b1b1dbdb267c568914aa6ed3d48fa90ad3647b6e87d0bcf9d469a240a845c2d6`.
- **Confirmed client send path:** `Su007Fu007FvnjM.Opu007FW_OC` at `0x00AB1818` constructs a message object and calls `MatchGameClient.Send` at `0x021F9C50` from callsite `0x00AB1C08`, with message ID `100` (`mov r1,#0x64` at `0x00AB1C00`) and send option `2` (`mov r3,#2` at `0x00AB1C04`). This is direct instruction evidence that this method emits command 100; it is a client-side sender, distinct from the registered inbound command-100 handler.
- The object allocated at `0x00AB1888` is metadata-resolved to `aeu007FzaPn` (TypeDefIndex 4579), a `UDPClientMessageBase` subtype. Its metadata fields are: `erCfu007Fm_` ulong +0x08; `uou0080ACVc` ulong +0x10; bytes +0x18/+0x19; ulong `u0081cAmBXk` +0x20; string +0x28; uint +0x2C; bool +0x30; uints +0x34/+0x38; bool +0x3C; `List<ulong>` +0x40; byte +0x44; bool +0x45; `List<uint>` +0x48; string +0x4C; uint +0x50; string +0x54.
- The body visibly populates several of these fields from the current session/profile object, then sends the message. This identifies the client request DTO and send callsite, but individual field semantics and all source-value identities are not yet established. The DTO's `Serialize` body is at `0x0215B318` (metadata confirms the method range); that body was not included in run #218's disassembly output, so exact wire-field order/encoding remains to be extracted.
- **Do not conflate** this outbound command-100 request with the inbound command-100 handler `UekDT_u_u0080qUe_u0081m` (`0x00AD35C4`), which receives `i_u0080u0080tuP` and calls the local-player add method. The two sides use distinct DTOs.
- Command 101 remains unresolved: registration at `0x00AD8D78` is confirmed, but the exact delegate target/message DTO and 64-bit player-ID store are still not proven. The local-owner assignment remains independently confirmed at `yTXBUny_u0082nl_A_f` (`0x00E68808`).
- No server change, patch, APK build, J7 dump, or Pad 6 test. Weapon ownership remains paused.

### Next static-only targets
1. Disassemble `aeu007FzaPn.Serialize` (`0x0215B318`) and its base writer helpers to recover exact command-100 request wire layout.
2. Resolve the semantics/source of the two leading ulong fields and trace the remaining request fields from the session/profile object.
3. Identify the subgame type/lifecycle represented by `Su007Fu007FvnjM` and verify whether its command-100 sender is used by mode 101.
4. Continue command-101 delegate resolution and the local-player/camera path; do not infer that command 101 itself performs the local-player assignment.


## 2026-12-31 follow-up — Capstone run #219: PlayerJoin DTO structure and camera trace leads

- Run #219 completed successfully: workflow `52928084796`, artifact `18314777479`, artifact SHA-256 `c415364f3ce4f7dedf8ec77890dcae4528b614392316ba3a76d9ae4da2b10038`. Branch head at that run: `a11918f94b3907eb8cd331f92d52d269e8c1c7cd`.
- **Confirmed DTO layout:** `i_u0080u0080tuP` (TypeDefIndex 4588) contains nested `x_ya_u0080F su0080tWqNE` at +0x08, a uint at +0x0C, and nested `NaLeUvx svu007FpCeb` at +0x10. The nested `x_ya_u0080F` (TypeDefIndex 4526) has a 64-bit `ulong erCfu007Fm_` at offset +0x08. Therefore the candidate 64-bit identity slot in the command-101 join DTO is `msg.su0080tWqNE.erCfu007Fm_`, at nested-object offset +0x08 (absolute from the outer DTO only after the nested reference is dereferenced; do not call it outer offset +0x10).
- **Not yet confirmed as the command-101 handler's account ID:** the DTO's field layout and type are directly confirmed, but the inbound handler's dataflow into `EPPlayerInfo.userID` / Player creation has not yet been extracted. `EPPlayerInfo` has `ulong userID` at +0x08 and a constructor accepting `ulong uID` plus `i_u0080u0080tuP info`; this is a strong structural lead, not proof of the argument source.
- **MajorLogin comparison remains open:** `MajorLoginRes.account_id` is a `ulong` (backing field +0x08; getter at `0x024CB90C`). SDK `OpenID` is a string property, distinct in type and representation. This supports the inference that the numeric join identity is an account ID rather than OpenID, but it does not yet prove the exact runtime equality to MajorLoginRes.account_id or to test UID `751221179`. The successful-login method `UIModelLogin_ProcessSuccessfulLogin` at `0x00F5AB64` and request builder `UIModelLogin_CreateLoginReqInfoData` at `0x00F55D64` are now scheduled for direct instruction tracing.
- **Skydiving camera lead:** call-reference scan confirms `Player_StartSkyDiving` at `0x008EAA44` calls `Player_IsLocalPlayer` (`0x008D5020`), `GameFacade_CurrentCameraControllerManager` (`0x015F7ABC`), and `CameraControllerManager_ChangeCamera` (`0x017D0384`). The actual body and argument registers were not part of run #219, so the camera argument is not yet confirmed.
- **yTXBUny_LzK__oY local-player question remains open:** at `0x00E57E88`, `str r5, [sl,#0x0C]` stores the candidate object. Earlier, at `0x00E57AF8`, `r5` is loaded from `[r1,#0x0C]` where `r1` was loaded from `[sl,#0x08]` (the incoming `yqE_RGM` message). This traces the source to message field +0x0C, but does not prove the object is the local Player. At `0x00E58410` and `0x00E586E8`, the stored value is passed in r3 to `CameraControllerManager_ChangeCamera`; the method also obtains `GameFacade_CurrentLocalPlayer()` at `0x00E57A50`, but continuous identity of these values is not yet established.
- No build, patch, server change, J7 dump, or Pad 6 test.

### Next static-only extraction (run #220 and follow-up)
1. Disassemble `RobotClient_GameBase_OnMsgPlayerJoin` (`0x0240234C`) and trace `msg.su0080tWqNE.erCfu007Fm_` into the `EPPlayerInfo` constructor / local-player path.
2. Disassemble `Player_StartSkyDiving` (`0x008EAA44`) and record the exact `ChangeCamera` argument source.
3. Trace `UIModelLogin_ProcessSuccessfulLogin`, `UIModelLogin_CreateLoginReqInfoData`, and `MajorLoginRes_get_account_id` to distinguish the server account ID from SDK OpenID and test UID semantics.
4. Resolve the runtime type and identity of the object loaded from `yqE_RGM + 0x0C` and stored at `[sl,#0x0C]`; compare it against `GameFacade_CurrentLocalPlayer()` only with explicit dataflow evidence.


## 2026-12-31 — Zombie capture identity cross-check (blocked on capture bytes)

- Run #221 (GitHub Actions run `52929007432`) completed successfully; artifact `18314442584` contains the expanded narrow disassembly, metadata and type dump.
- Requested direct test: decode the 64-bit value in `msg.su0080tWqNE.erCfu007Fm_` from each captured command-101 PlayerJoin payload in `zbi.pcap`, then compare with the MajorLogin account ID and OpenID in the same session.
- I checked the current branch root and GitHub code search for `zbi.pcap`, and searched the available conversation/library files for the capture. The actual PCAP bytes were not present in the accessible locations; the repo only references the capture as research evidence. Therefore no packet value, login value, per-session change, or equality result can honestly be reported yet.
- Current status: **UNVERIFIED / BLOCKED**, not confirmed and not inferred as a match. The type layout remains a structural lead only: the outer DTO has a nested-object reference at `+0x08`; the nested `ulong erCfu007Fm_` is at nested-object `+0x08`. Do not treat this as an absolute packet byte offset until the serializer/wire encoding and actual PCAP payload are decoded.
- Next exact step once the capture is available: parse UDP payloads, isolate command-101 PlayerJoin messages, decode the nested DTO field according to its serializer/wire format, correlate timestamps/session boundaries with MajorLogin responses, and compare numeric account ID separately from string OpenID across all sessions. No build or patch.


## 2026-12-31 — Zombie PvE match-start acceleration candidate (Step 1)

- User direction: make Zombie PvE playable in order; shorten match-start wait first; preserve every captured message and its order; do not work on spawn or join identity until the candidate is tested on Xiaomi Pad 6.
- Verified current branch HEAD before change: `bd0fe6c65be7a2908fb07ca69e1b4b3cb0f3b436`.
- Schedule evidence from `PCAPdroid.zip` / `zbi.pcap`, extracted by Actions run #17 (ID `52933510580`): client match-start cmd=3 request; server ACK cmd=3 at +347 ms; nine cmd=8 status frames at +4.026 s through +68.033 s; MatchmakingSussNtf cmd=3 at +73.045 s. Full retained schedule has 1 ACK + 30 status frames + 1 notification = 32 frames.
- Confirmed packet sequence: the client receives the ACK, repeated queue/status responses, then MatchmakingSussNtf. Inferred client wait: it is waiting for the matchmaking-success notification while the server continues returning status/poll replies. The capture proves packet order and timing, not the internal client state machine.
- Change commit: `85bd66b511aa683db5c32b07d473811263cd79dc` modifies `tools/extract_139_tcp_schedule.py` to compress only Zombie PvE's pre-notification timeline to 3000 ms. It keeps all frames and their order; post-notification deltas are unchanged. The validator was updated in commit `5b71e43876f92ddb46d317c93bef5cac3e08f47c`.
- Extraction/validation run #17: ID `52933510580`, PASS; summary artifact `139-mode-tcp-schedule-summary` (ID `18315773292`). Verified Zombie PvE notification at 3000 ms; 1 ACK, 30 status frames, all 32 schedule entries retained. Pre-notification sequence after scaling: ACK +14 ms; nine status frames at +165, +491, +821, +1154, +1478, +1806, +2134, +2463, +2794 ms; MatchmakingSussNtf +3000 ms. First post-notification status remains at +5921 ms, preserving its original 2921 ms delta from the notification.
- APK build run #46: ID `52933510596`, PASS. Artifact `Barbosa139-srv-46`, ID `18317071053`, size 714,454,034 bytes, SHA-256 `ed9da70e66a28211a22d7c75b958bbdc511bf594cd8f9d9adef3717840646695`. The generated mode schedule, server validation, APK transplant, signing and artifact upload all passed.
- This is a single candidate for Step 1. It has not yet been tested on the Pad 6; do not claim match-start acceptance until the user tests it.
- Step 2 (spawn) is parked. PlayerJoin identity analysis is paused. Do not resume either until Step 1 device feedback is received.
- Other overlapping workflows triggered by the same source push are not the candidate: extraction run #16 failed because the validator still expected the original 73-second timing; it was superseded by run #17. The separate mode-stream analysis workflow failed on its existing missing `DIRECT_JOIN_REQUEST_HEX` fixture/schema issue, unrelated to this schedule change. Incremental build run #187 failed at its pre-existing protocol-test gate before APK build. Use the successful run #46 artifact as the candidate.


## 2026-12-31 follow-up — guest registration rejection and install-scoped persistence

- User's run #47 device-log summary: Zombie PvE Step 1 succeeded; the mode-101 match-found frame was sent at +3000 ms and direct PvE replay began. **Keep this timing unchanged.**
- Confirmed source regression relative to successful run #183 (`76803faf390891e550df3fa151d1bac508430798`): #183 constructed `GuestAccountStore(PROFILE_PATHS[0])`, while #47 passed the entire `PROFILE_PATHS` list. The list included `/sdcard/Android/data/com.tech.barbosa/files/privateparty-profile.json`, a cross-package external-storage path which can survive uninstall of `com.dts.freefireth`. The #47 store searched that fallback and could resurrect a stale guest identity. This is the leading source-level explanation for the observed surviving uid 422721226 and subsequent registration account-check failure.
- The #183 and current `/MajorRegister` request parser/handler were otherwise materially the same. The current handler raised `ValueError("PlatformRegister guest identity mismatch")` when `ACCOUNT_STORE.inspect(access_token)` returned no account or the request OpenID differed. Its old log printed only the exception class, hiding the reason. The patch now records the stage and exact safe ValueError detail; no token, OpenID, or nickname is logged.
- Fix: production `PROFILE_PATHS` now contains only `ANDROID_PRIVATE/privateparty-profile.json` (using the runtime home directory only as a non-Chaquopy fallback), and `ACCOUNT_STORE` receives that single path. `GuestAccountStore` now rejects multiple candidate paths and reads/writes only its one configured file. Local nickname/profile persistence uses the same single app-private file. No `/sdcard/Android/data/com.tech.barbosa/...` profile fallback remains.
- The `/MajorRegister` checks now distinguish an access-token mismatch from an OpenID mismatch and log `protobuf_parse`, `guest_account_check`, or `profile_write` stage with the exact ValueError message. This identifies the failing check if a device trace still reproduces it.
- Regression tests cover rejection of multiple account paths and production's single-path configuration; the existing valid-registration test still verifies nickname persistence into the next `/GetLoginData` reply.
- Zombie PvE schedule extraction and 3-second notification timing were not edited. Build/test status is pending CI; no Android runtime retest is claimed.


### Build #48 result — install-scoped guest fix

- Source commit: `7376bba64ad902e932adfd33d1b374f106e80070`.
- Build 1.39 offline run #48 / ID `52948694741`: **SUCCESS**. Manifest rebuild, data extraction, server validation, APK transplant, signing, artifact upload and release publish all passed.
- Workflow artifact: `Barbosa139-srv-48`, artifact ID `18323287326`, 714,453,495 bytes; GitHub Actions artifact ZIP SHA-256 `4145f3e83a1216f94487098614ce1ad1c5c776f4e819e613ba5dc350d3a1fa4a`.
- Signed APK release asset: `Barbosa139-srv.apk`, 825,483,059 bytes; APK SHA-256 `1e77d4cc6fb2521fdf7d783338d0fe45f8532bad9c13e0efaa87db00b68e8e2d`.
- Protocol test workflow run #577 / ID `52948694688`: **SUCCESS**; `py_compile` passed, guest-login tests passed, and `tools/test_srv139_aux_tcp.py` passed all 47 tests, including valid nickname registration and the single-app-private-path regression checks.
- CI success does not prove Android runtime behavior. Next device test should be a clean uninstall/reinstall: verify a new UID is granted, name creation appears, submit a nickname, confirm `/MajorRegister` logs `saved=True`, and confirm the name persists after relaunch. Preserve Zombie PvE's +3000 ms match-found timing unchanged.


## 2026-12-31 — stale Garena SDK credential on first registration

- Device evidence from Build #48: after reinstall, `POST /MajorLogin` has no app-private server account; the handler creates UID 796911300 and returns HTTP 404. No `/oauth/guest/token/grant` follows. The subsequent `/MajorRegister` carries an old SDK access token and previously failed the server's strict token comparison.
- **Client 404 behavior is confirmed from 1.39 disassembly:** `UIModelLogin.ProcessLoginError` (RVA `0x00F58AA8`) compares HTTP error code 404 at `0x00F58F7C`, dispatches `PropID_LoginRetNewUser=4` at `0x00F5913C`, and enters the name-creation UI. This path does not request `/oauth/guest/token/grant`; it proceeds to `RequestPlatformRegister`.
- **Request schema constraint:** `PlatformRegisterReq` has nickname, access_token, open_id, region, avatar_id, platform_type, platform_sdk_id and source; it has no UID field. Thus the server cannot compare a client-supplied UID. The new fix binds a short-lived, one-time exception to the server-owned UID prepared by the immediately preceding MajorLogin 404.
- On MajorLogin account-missing, server creates the new guest, stores its UID as a 10-minute process-local pending-registration marker, and returns 404. On MajorLogin with an already-created but nickname-less account, it also marks that UID before returning 404. The next registration for that prepared UID may use stale SDK access_token/OpenID; all other registrations still require exact stored access-token and OpenID matches. The marker is cleared after a successful profile write.
- **SDK token source identified, storage path still under investigation:** TypeDefIndex 3061 `GarenaMSDKMgr` has `GuestOpenID` at object offset +0x10 and `GuestAccessToken` at +0x14, with generated getter/setter pairs at `0x022227DC/0x022227E4` and `0x022227EC/0x022227F4`. TypeDefIndex 5999 `SDKManager` has in-memory `openID` +0x10 and `token` +0x14; its Token getter is `0x02274F60`. `UIModelLogin.RequestPlatformRegister` at `0x00F56F20` reads `SDKManager.Instance.Token` and OpenID to populate the registration protobuf. These are managed object fields/getters; they do not themselves identify the Android persistent backing file.
- Do not confuse the unrelated Unity PlayerPrefs file `com.dts.freefireth.v2.playerprefs.xml` (used by the server's HighFPS probe) with the MSDK guest credential store. The exact Java SDK preference/file key and Android backup behavior are **not yet proven**.
- Added research workflow `.github/workflows/inspect-139-msdk-storage.yml` to decompile the original 1.39 APK's DEX and inspect MSDK SharedPreferences/file access plus manifest backup attributes. Its report will establish whether the SDK credential store is app-private and whether Android Auto Backup can restore it after reinstall.
- New server behavior has a regression test for a freshly prepared UID registering with stale access_token and stale OpenID, one-time authorization consumption, and rejection after the window is consumed. Existing non-prepared token/OpenID security checks remain in place.
- Zombie PvE Step 1 timing is not modified; the +3000 ms match-found schedule remains untouched.


## 2026-12-31 — Garena MSDK uninstall-persistent guest cache and registration fix

- Exact external MSDK file confirmed from DEX: /storage/emulated/0/com.garena.msdk/guest100067.dat. It is outside package-scoped Android/data and survives uninstall. It contains the guest_account_info map, including MSDK guest UID/password/token keys. PersistentCache.load() reads this file and syncs values back into its private fallback cache after reinstall.
- MSDK also uses private SharedPreferences file com.garena.msdk.token_cache.xml (key com.garena.msdk.token); manifest allowBackup=true means backup restore may also restore eligible private preferences. The external guest file is the confirmed uninstall-persistent copy.
- Confirmed manifest application ID: 100067; exact external filename is guest100067.dat.
- The 1.39 client treats MajorLogin HTTP 404 as PropID_LoginRetNewUser and proceeds directly to RequestPlatformRegister; it does not request a new OAuth grant.
- Server fix: 10-minute process-local pending marker bound to the server-prepared UID. Registration bypasses stale SDK token/OpenID only while the current nickname-less account UID matches that marker; after successful save the marker is consumed. All non-prepared accounts retain strict token/OpenID validation. PlatformRegisterReq itself has no UID field.
- Protocol test run #580 passed 48/48. Build #50 succeeded; signed APK SHA-256 20540b0936c79259e18b54c967db4248fb7f75fde505e14b44d26881bd1ac220, artifact Barbosa139-srv-50.
- Detailed evidence and code references: docs/research/139-msdk-guest-storage.md. Android device retest remains pending. Zombie PvE +3000 ms timing untouched.


## 2026-12-31 — Build #50 first-registration fix confirmed on device

- User tested signed Build #50 (`Barbosa139-srv-50`, Actions run #50) after a clean uninstall and reinstall.
- Device log sequence: server prepared the first-registration account; `MajorRegister saved=True`; subsequent `MajorLogin` served the local account with UID `897059078`.
- **Status: DEVICE-CONFIRMED.** The first-registration flow now succeeds while the old Garena MSDK guest files remain on shared storage. The app does not need those files deleted for this server-side registration path to work.
- Keep the external SDK cache as a known backlog item, not a current login blocker: `/storage/emulated/0/com.garena.msdk/guest100067.dat` survives uninstall and may restore stale guest identity/token data. Build #50 handles the prepared first-registration case; it does not erase or migrate the SDK cache.
- Build #50 source commit: `c4285d6a2ed76cb26612ce7f8586843936c83097`. Signed APK SHA-256: `20540b0936c79259e18b54c967db4248fb7f75fde505e14b44d26881bd1ac220`. Artifact: `Barbosa139-srv-50`.
- Zombie PvE Step 1 timing remains unchanged: MatchmakingSussNtf at +3000 ms. User confirmation authorizes moving to Step 2: local character spawn/ownership/FollowCamera.

## Next task — Zombie PvE local-player spawn (Step 2)

- Current server behavior for Zombie PvE (game mode 101) is `direct_pve`: it sends the captured direct-PvE welcome, then replays the captured server UDP stream. The client advances into the scene, but the captured remote/session identity does not establish a locally controlled player.
- Confirmed local-player creation/ownership route: `yTXBUny_u0082nl_A_f` at RVA `0x00E68808`; it calls the local-identity predicate and, on a match, stores the created Player in `yTXBUny.clPeVU_` (+0x10) at `0x00E68DCC`. It then obtains the Follow camera controller and assigns that same Player through `CameraControllerBase.set_TargetEntity` at `0x00E68E54`. `GameFacade.CurrentLocalPlayer()` reads the same stored field.
- The 1.39 command-101 registration site is `0x00AD8D78`; the strong handler/DTO candidate is `UekDT_u_Oku0081dGRK` at `0x00AEE9A0` with DTO `EfBQTtW`. The handler reads a nested 64-bit value, a uint identity value, and a bool, then calls `yTXBUny_Oc_rVNO` on CurrentMatch. The exact delegate pointer and the shared implementation/meaning of `Oc_rVNO` are not yet proven. Do not synthesize or rewrite this packet based only on the candidate field layout.
- Important correction: command 100 (`RUDP_JOIN_MATCH`) is a tick-offset/time-sync path, not the player-spawn message. Do not use its earlier DTO as a synthetic PlayerJoin packet.
- **Smallest safe candidate plan:** use the captured Zombie PvE server stream as the baseline; identify the first command-101 PlayerJoin packet and its exact identity/ownership fields; compare them with the app's local numeric account ID and the game's QWi identity; then rewrite only the proven local-player identity/ownership values in that packet while preserving all framing, encryption, sequence numbers, packet order, and all other captured packets. Do not add a guessed packet or change Step 1 timing. If command 101 only registers an existing Player rather than creating it, trace the preceding entity-creation path before changing the server.
- Required candidate stage logs: `spawn_stage=direct_pve_welcome`; `spawn_stage=captured_stream_started`; `spawn_stage=player_join_packet_seen command=101`; `spawn_stage=local_identity_rewrite account_id_match=<bool> qwi_identity_match=<bool> ownership_flag=<value>`; `spawn_stage=player_registry_callback`; `spawn_stage=local_player_assigned`; `spawn_stage=follow_camera_target_assigned`. Log only non-secret numeric IDs/booleans and never tokens. Do not log a stage as successful until its corresponding operation is proven to have run.
- No Step 2 server patch or APK build has been made yet. There is therefore no candidate run number, artifact, or SHA-256 to report at this checkpoint. Next work is static resolution of command-101 delegate/handler and `yTXBUny_Oc_rVNO`, plus capture-to-login identity correlation; only then implement the one-packet rewrite and run protocol tests/build.


### Spawn investigation addendum — Capstone artifact #221 reviewed

- Downloaded and inspected artifact `139-spawn-narrow-method-bodies` (artifact ID `18314442584`, SHA-256 `0bdecab83ced98d95094b68004e129277e85d5edfa3be58230bfe59e546ad865`), from workflow run #221 / ID `52929007432`.
- Critical result: the command-101 handler candidate `UekDT_u_Oku0081dGRK` does call `yTXBUny_Oc_rVNO` at `0x00AEEDE0`, but that target is a two-instruction stub at `0x00E655C4`: `mov r0,#0`; `bx lr`. It always returns false and has no player-creation side effect in this build. The handler continues into spectator/UI metadata updates. Therefore **do not treat command 101 as the local spawn trigger and do not rewrite its identity fields as a spawn fix**.
- The actual local-player creation method remains `yTXBUny_u0082nl_A_f` at `0x00E68808`; the scene lifecycle method `pGrcqix_BBYZPMl` at `0x008E5CC0` calls it at `0x008E5F44`. The local-player method stores the created Player in `yTXBUny.clPeVU_` and sets FollowCamera TargetEntity to that same Player on the matching identity branch.
- New lead: a separate UekDT handler `_gCn_UL` at `0x00AD27C8` also calls `yTXBUny_u0082nl_A_f` (callsite `0x00AD2A44`), but its RUDP command registration is still unresolved. This is a more relevant server-message candidate than command 101 and must be mapped before any packet edit.
- The `pGrcqix_BBYZPMl` scene callsite obtains its arguments through local scene/session objects and a QWi identity constructor; the current static trace does not yet prove that the first 64-bit argument equals the current MajorLogin account ID. Do not substitute UID `897059078` into a packet until the field and comparison semantics are proven.
- Updated Step 2 decision: first resolve the command registration for `_gCn_UL`, trace the scene-local identity source and the local-owner comparison, and extract the direct-PvE PCAP's corresponding server packet bytes. Only then choose the smallest server change. Keep Zombie PvE Step 1's +3000 ms timing untouched.
- No spawn patch, APK build, or device test has been made. Candidate run/artifact/SHA and successful runtime spawn-stage logs remain **pending**, not available yet.


## 2026-12-31 — Zombie PvE spawn path narrowed to command 150

### Confirmed command and client path
- Run #221's registration metadata shows `NetworkClient_1_RegisterHandler_150` is the generic handler for DTO `_ChdTZA`. In the UekDT registration routine, command 150 is registered at `0x00ADAB1C`.
- The actual handler is `UekDT_u__gCn_UL` at `0x00AD27C8` (DTO `_ChdTZA`, TypeDefIndex 4803). It calls `yTXBUny_u0082nl_A_f` at `0x00E68808` at callsite `0x00AD2A44`. This is the client method that constructs the Player, assigns local ownership when the identity matches, stores it in `yTXBUny.clPeVU_` (+0x10), and sets the FollowCamera controller's TargetEntity to that Player at `0x00E68E54`.
- DTO layout: outer `_ChdTZA.su0080tWqNE` is `x_ya_u0080F*` at outer +0x24. Nested `x_ya_u0080F.erCfu007Fm_` is a 64-bit ID at nested +0x08; `QWiJtu0081D` is at nested +0x10. The handler reads the 64-bit ID as two words and the QWi value, then passes them to the local-player creation method.
- The local-owner predicate `Player_IsLocalPlayer_1` at `0x008E6AAC` first compares the QWi identity against the match's local QWi value; if that does not match, it compares the supplied 64-bit ID against `GameFacade_GetLocalPlayerUserID()` at `0x015F5FD4` (the local 64-bit ID is read from the facade object at +0x20). This gives us the exact identity fallback needed for a dynamic local-player spawn.
- Important correction: command 101 is not the spawn message. Its candidate registry method `yTXBUny_Oc_rVNO` at `0x00E655C4` is a two-instruction false-return stub. Command 150 is the player-join/spawn handler.

### Captured-stream finding
- Decrypted payload analysis run #29: Actions run ID `52980371808`; artifact `139-decrypted-udp-payload-structure`, artifact ID `18334959796`, ZIP SHA-256 `51323cd3e1e1515a556ad5642b8f8cf06da38796e0d99e58860e4414e3b87229`.
- The direct Zombie PvE server stream contains 38,030 packets and **zero command-150 packets**. Its client join-request capture also contains zero command-150 packets. The Classic BR battle stream contains two command-150 packets, while Classic BR waiting and both Clash Squad phases contain none.
- Therefore the current Zombie PvE replay cannot create the local player through its existing captured stream. The smallest likely server change is to inject one correctly serialized command-150 `_ChdTZA` PlayerJoin into the direct-PvE stream after the client MatchGame is ready, using the current local account UID in nested `x_ya_u0080F.erCfu007Fm_`. Preserve the captured stream and all Step 1 timing; do not alter command 101.
- The command-150 serializer must be mapped before injection. A focused static workflow was queued as run #222 (ID `52980318542`) after adding `_ChdTZA` Serialize/UnSerialize and `My_x_u0081o` UnSerialize targets to the narrow disassembly. Its artifact is pending at this checkpoint.
- The payload-analysis workflow was extended to include command-150 identity probes. It confirms command counts and reports redacted identity offsets only; no tokens or raw payloads are emitted.

### Candidate/build status
- No command-150 packet has been synthesized or injected yet. No Step 2 APK candidate has been built or device-tested. Candidate run number, artifact name, APK SHA-256, and successful spawn-stage logs are pending until the serializer layout and packet framing are confirmed.
- Proposed runtime logs (emit only after the corresponding operation is actually reached): `spawn_stage=direct_pve_welcome`; `spawn_stage=captured_stream_started`; `spawn_stage=command150_injected`; `spawn_stage=command150_identity_local account_uid_match=<bool> qwi_match=<bool>`; `spawn_stage=player_created`; `spawn_stage=local_player_assigned`; `spawn_stage=follow_camera_target_assigned`.


### Command-150 serializer and packet-template checkpoint — run #222

- Static workflow run #222 (ID `52980318542`) completed successfully. Artifact: `139-spawn-narrow-method-bodies`, artifact ID `18336256769`, ZIP SHA-256 `2fe64bd2a360adf9bea172e82e5023666c2ec36d60b8b8d563b1c761b0b87856`.
- `_ChdTZA` wire order is now traced from `UnSerialize`: two leading uint32 values; nested `My_x_u0081o`; nested four-short object; outer uint64 `v_gxeCC`; byte `guhVD_J`; nested `x_ya_u0080F`; nested `NaLeUvx`. Its serializer writes the same fields in the same order.
- The nested `x_ya_u0080F` starts with a 64-bit `erCfu007Fm_` at object +0x08, a uint32 QWi identity at +0x10, and a string at +0x14; it then serializes its position/profile subobjects and remaining appearance/gameplay fields. This is the identity-bearing object passed to the Player creation path.
- The two captured Classic BR command-150 samples in run #29 each decrypt to only 17 bytes. They are not a complete `_ChdTZA`/nested-`x_ya` profile template, and the direct Zombie PvE capture has no command-150 message at all. Do not clone those 17-byte packets or assume a UID-only packet is sufficient.
- Updated smallest-change plan: inject exactly one valid, fully serialized command-150 `_ChdTZA` PlayerJoin after the PvE MatchGame is ready. Populate the nested `x_ya.erCfu007Fm_` with the current MajorLogin 64-bit UID and preserve/provide the QWi value; the local predicate accepts either QWi equality or the 64-bit UID equality. Supply the rest of the required nested profile data from a verified existing player/profile source, not guessed defaults. Keep every captured packet and the +3000 ms Step 1 timing unchanged.
- Remaining blocker before implementation/build: obtain a complete valid `_ChdTZA` PlayerJoin profile object (or prove a minimal field subset is accepted by `Player_CreatePlayer_1`) and identify the earliest safe post-scene-ready injection point. A server-side send must also use valid RUDP framing, encryption, sequence/order handling, and CRC.
- No Step 2 APK candidate exists yet. No build run/artifact/APK SHA or runtime spawn-stage success logs are available. The proposed stage log names remain: `direct_pve_welcome`, `captured_stream_started`, `command150_injected`, `command150_identity_local`, `player_created`, `local_player_assigned`, `follow_camera_target_assigned`.


## 2026-12-31 — Command-150 direction and payload assessment (run #223 / #33)

- Confirmed direction: command 150 is server-to-client in the retained capture. Run #33 found two samples from server UDP `129.121.41.138:10112` to the client port; the extractor explicitly filters the server source tuple. The local server's send call is `_replay_udp_stream -> sock.sendto(packet, addr)`.
- Client command-150 registration is at `0x00ADAB1C` with command ID `0x96`. Il2CppInspector reports the generic callback type as `NetworkMessageHandler<_ChdTZA>`; candidate method `UekDT_u__gCn_UL` at `0x00AD27C8` has the matching DTO signature and calls Player creation. The registration resolver still cannot prove the exact delegate pointer.
- Run #223 confirmed the candidate DTO inventory and constructor defaults: scalar values zero, booleans false, reference fields null; serializers auto-create several nested objects. The saved local profile's UID is the only fully proven account mapping. Nickname field is likely `x_ya._RKlPPX`; avatar and equipped-item offsets are not proven.
- **Blocking contradiction:** the two captured server-to-client command-150 packets are 44 bytes on wire and decode to 17-byte payloads. The candidate `_ChdTZA` serializer has a minimum uncompressed structure much larger than 17 bytes. Either an additional decode/compression layer is missing or the candidate handler binding is wrong. Do not synthesize or inject a guessed `_ChdTZA` yet.
- Scene setup path: `pGrcqix_OnSceneLoaded` at `0x008E4568`; match setup `pGrcqix_BBYZPMl` at `0x008E5CC0`; local player creation call at `0x008E5F44`. The server's earliest observable trigger is the client's command 100, which starts `_replay_udp_stream`; the exact post-scene-ready offset remains to be proven.
- Server-side logging can confirm `command150_injected` after `sock.sendto`; it cannot honestly confirm `player_created`, `local_player_assigned`, or `follow_camera_target_assigned` without a client-side probe or acknowledgement.
- Research note: `docs/research/139-command150-spawn-assessment.md`. Run #223 artifact ID `18343842993`, SHA-256 `f3de09b958dc9aae391749c90c02ce8f4287ef1a678d111c4c2efd7acbedaa63`. Run #33 artifact ID `18344002263`, SHA-256 `0bb862962b8f84514642e74cdd6c15f9cb7bba5a14d3518e94dbfd2d0085377c`.
- No spawn patch or candidate APK has been built. Next work is to trace the receive decode helper and resolve the exact command-150 delegate pointer; only then build a one-shot candidate. Zombie PvE Step 1's +3000 ms timing remains unchanged.


### Receive-path follow-up — runs #224 and #225

- Run #224 artifact ID `18345165862`, ZIP SHA-256 `c17992173975a2ddab819ac3a7c695829a371bde64bf1bdaf014cb710d2eaa63`. It confirms `MatchGameClient_HandleRecvPacket` calls helper `0x0082DBCC` before `UDPClientMessageBase_UnSerializeMessage` at `0x01ACB318`. The helper manipulates receive-buffer/segment queues and appears to handle packet assembly; it is not a simple payload decompressor.
- Run #225 artifact ID `18345161824`, ZIP SHA-256 `1e591e817f09a7deac49dcec395621ade42ee2053f155e0426100221941199e7`. It disassembled helper `0x008DAE68` used by `UnSerializeMessage`; this performs object/type validation and reference-count handling, not an obvious compression/decompression step. No confirmed decompressor has been identified in the traced receive path.
- Thus the 17-byte command-150 packet payload mismatch remains unresolved. It may be a fragment/partial message whose full reassembled payload is larger, or the registered delegate binding may not be the candidate `_gCn_UL`. The exact runtime delegate and reassembled payload length must be observed before packet construction.
- Next investigation: instrument the command-150 registration at `0x00ADAB1C` and the post-reassembly dispatch immediately before `UDPClientMessageBase_UnSerializeMessage`; capture the resolved delegate target, full reassembled byte count, and actual DTO UnSerialize method. Do not dump credential/token fields.
- No server injection or APK build has been made. The one-shot server send remains `_replay_udp_stream -> sock.sendto(packet, addr)`, after the initial scene-ready stream; exact client-ready timing still needs validation. Step 1 +3000 ms is unchanged.


## Direct-PvE command-101 identity finding (2027-01-01)

See `docs/research/139-command101-identity-check.md` (commit `e53752efebe696064353fb0b6d5824d6dd6ff23c`). Reconciliation: the earlier always-false "command-101 registry candidate" was a different/incorrect candidate, not the actual RUDP command-101 registration. Static registration routine `UekDT_u_oZhEIs_` at `0x00AD886C` registers command 101 at `0x00AD8D78` as `RUDP_PLAYER_JOIN`; candidate DTO `EfBQTtW`, candidate handler `UekDT_u_Oku0081dGRK` at `0x00AEE9A0` (exact delegate binding still inferred). Run #29's decrypted direct-PvE command-101 sample (+352 ms, 580-byte packet, 555-byte payload, sequence 3, SHA-256 `82b189b7f3a306d943eb11654acbedb0c1986f25eae87ea93e65d859641266c9`) has captured MajorLogin UID 10980858 at decrypted offset 0. Bytes: `fa8da70000000000` (LE UInt64 10980858), versus local UID 897059078 bytes `0609783500000000`. Confirmed captured identity match; inference: client attributes joined player to captured Barbosa account/NeymarBBJr if candidate handler mapping holds. Proposed minimal rewrite only: payload bytes [0:8] to local UID, then TEA re-encrypt and rebuild length/CRC7. Not applied; no build or injection. Step 1 +3000 ms unchanged.


## Direct-PvE full-stream identity audit — 2027-01-01

Branch reconciliation was completed before this audit. Pre-audit HEAD was `35b935b6904bc37991f8b9a69c00620e45feeee8`; the recursive tree contained the command-101 identity report and both continuity files. The report was present and explicitly recorded command 101 offset 0, captured UID 10980858, and local UID 897059078.

Full-stream analyzer changes:
- Commit `bd4f20802339077423102e682db89aec5e0e13ba`, run #34 / ID `53039232740`, success, artifact ID `18358954120`, ZIP SHA-256 `81771b270ecf28c090e7ff19a05cb06814130f48271a66b73d8d816e4c6363b7`: decrypts all 38,030 direct-PvE packets and counts exact leading-eight-byte matches to captured UID bytes `fa8da70000000000`. Result: command 101 = 1; total = 1; no identity decode errors.
- Commit `55d9125a69c6480a31105b970e298c4ec67f231a`, run #35 / ID `53039378036`, success, artifact ID `18359698017`, ZIP SHA-256 `3e8e72a0bbe200ed28071ffe771f0b4ad9886d47bca97905a31c56cdbc473e35`: additionally searches the captured UID bytes at every offset in every decrypted payload. Result: command 101 = 1 at offset 0; total = 1; no other packet contains the exact 64-bit UID bytes anywhere; no identity decode errors.

Interpretation:
- Confirmed: only command 101 carries the captured 64-bit account UID in this direct-PvE stream.
- Inferred: command 101 is the PlayerJoin identity carrier; candidate handler/DTO binding remains statically inferred.
- Confirmed negative result: movement/state-update packets do not contain this same 64-bit UID sequence. Their player/entity reference mechanism (e.g. compact ID or implicit association) remains unresolved; do not rewrite those packets with the account UID.
- Candidate rewrite scope remains command 101 only, subject to final serializer/handler confirmation and packet-builder validation. No rewrite, build, injection, or device test has occurred.
- Step 1 timing remains exactly +3000 ms.

Research detail: `docs/research/139-command101-identity-check.md`.
Exact next action: inspect command-101 delegate/serializer binding and identify the compact player/entity identifier used by movement/state-update commands before any candidate build. Keep weapon ownership work separate.


## Command-101 handler + compact player ID resolved — 2027-01-01

**Correction:** earlier handoff text incorrectly mapped command 101 to `EfBQTtW` / `UekDT_u_Oku0081dGRK`. That handler is command 182. Actual command-101 handler is `UekDT_u_u0080qUe_u0081m` at `0x00AD35C4`, DTO `i_u0080u0080tuP`.

Static delegate/serializer evidence (run #226 artifact):
- Registration `UekDT_u_oZhEIs_` at `0x00AD886C`; command 101 registration callsite `0x00AD8D78`; delegate creation `0x00AD8D4C).
- Handler MethodInfo pointer `0x02E005F8` maps to `UekDT_u_u0080qUe_u0081m`.
- Outer serializer `i_u0080u0080tuP_UnSerialize` at `0x022537A0`; nested profile serializer `x_ya_u0080F_UnSerialize` at `0x021CEFD8`.
- Handler reads nested profile UID low/high at `0x00AD36FC/0x00AD3700`, QWi at `0x00AD3708`; calls player-creation path `yTXBUny_u0082nl_A_f` at `0x00E68808` from `0x00AD3764`, and local-owner check `Player_IsLocalPlayer_1` at `0x008E6AAC` from `0x00AD37C8`.

Compact ID:
- QWi = `16777217` / `0x01000001`.
- Command 101 carries it in nested `x_ya_u0080F` at +0x10 and passes it into player creation.
- Command 107 handler `UekDT_u__pp_WZU` at `0x00AE4BFC` calls `yTXBUny_LzK__oY` at `0x00E57914`; that reads QWi from `yqE_RGM+0x08`, looks up the Player via `yTXBUny_r_zu007FmBi` (`0x00E1155C`) and registers it via `yTXBUny_PJJPuBJ` (`0x00E58E7C`).
- Command 143 handler `UekDT_u_XSkcG_u0080` at `0x00AEAD8C` takes `_xwY_h`; at `0x00AEAE38` it reads QWi from message +0x08 and calls `yTXBUny_r_zu007FmBi` at `0x00E1155C` from `0x00AEAE78` to resolve the player for the state update.
- Full stream: command101 QWi 16777217 = 1/1; command107 = 22/22; command143 = 9/9. No other QWi values in those groups.
- Player fields: UID +0x38; QWi +0x40. `Player_IsLocalPlayer_1` checks match-local QWi first, then compares UID with `GameFacade_GetLocalPlayerUserID` at `0x015F5FD4`. Either match returns local. So change only UID; preserve QWi for movement lookup.

Candidate dry-run:
- Run #37 ID `53076235357`, artifact `18376326178`, ZIP SHA `1a34e9038a5c7e2b5f20a021fb53febddeaaa6c0b839cac46458adabab688d85`: full compact-ID counts.
- Run #226 ID `53076067702`, artifact `18376431358`, ZIP SHA `f0192166ea1e2748e56567fe67929c8d294fc87f6de11aaa148243e56fc290f8`: static handler/serializer/movement disassembly.
- Run #38 ID `53076543837`, artifact `18375918249`, ZIP SHA `0e2e82fc52203fd97e253f2853cba134d61129c653e264320b2e253868d40ebc`: offline one-packet rewrite dry run, successful.
- Candidate: command101 only, seq3/order2, +352ms; UID `10980858` (`fa8da70000000000`) -> `897059078` (`0609783500000000`); QWi `0x01000001` unchanged; payload 555, ciphertext 568, wire 580 bytes unchanged; CRC7 69 -> 87; TEA roundtrip/CRC/length checks passed. Original packet SHA `b3cfe9e1b34a8a976457c77f367f6bc77d0d53104441a17cdcdaef20fe6dabaa`; candidate packet SHA `560eb8036dbc385f8293194d6abad07732de618193d4df52fffc8db2d5aaad98`.
- Command107 22 and command143 movement 9; rewritten movement packets = 0.
- Candidate validator is dry-run only: no server source change, packet send/injection, APK build or device test.
- Step 1 remains exactly +3000 ms.

Detailed evidence: `docs/research/139-command101-identity-check.md`.
Next: only after explicit runtime-test go-ahead, integrate this one-packet rewrite into the replay path and preserve the existing +3000 ms Step 1 schedule. Keep command107/143 untouched.


## Session-bound command-101 UID correction — 2027-01-01

### Build #51 device result
User tested Build #51 and reported the original symptom remained: character visibly replays the captured zombie run/shoot path, camera stays at sky/ghost angle, and controls do not respond. Device log showed MajorLogin served local UID **566042909**, while the previous command-101 rewrite still forced **897059078**. This confirmed the prior candidate used a research-time UID rather than the current installation's authenticated UID. It did not prove the remaining camera/control issue was solved.

### Fix committed
- Successful HTTP `POST /MajorLogin` now binds the exact UID returned in that response to the request's loopback client IP (`self.client_address[0]`).
- Direct-PvE UDP replay looks up the authenticated MajorLogin UID using the UDP peer IP (`addr[0]`).
- If no valid MajorLogin UID exists, replay fails closed; no stale research UID fallback.
- Command 101 rewrite uses `session_uid` as the new UID and logs `uid_original`, `session_uid`, and `uid_new` plus QWi, sequence/order, lengths, CRCs and packet SHA-256.
- QWi unchanged; command 107 and 143 unchanged; replay stream timestamps unchanged; Step 1 remains +3000 ms.

### Regression tests
- Dynamic session UID case uses 566042909, checks command101 UID is exactly 566042909, QWi 16777217 preserved, remaining payload bytes preserved, packet length and CRC preserved, and command107/143 byte-identical.
- Missing authenticated MajorLogin UID and invalid UID fail closed.
- MajorLogin test binds the response UID to the loopback source IP and confirms the map lookup returns the same UID.
- Test workflow run #591 / ID `53098783050` completed **successfully** on commit `ef7dc15f9d36d88405ac8b00620e84b0786189b9`.

### Candidate build
- Full APK build workflow run #54 / ID `53098783042` was triggered on commit `ef7dc15f9d36d88405ac8b00620e84b0786189b9`; status/artifact pending at this checkpoint.
- No APK/device test result for this session-bound fix yet.

### Expected interpretation
If local ownership is now accepted, the camera should have a chance to attach to the player and local input may become active. However, the captured command107/143 stream still drives the character along the recorded route and replays recorded actions. Even if controls begin responding, the character may continue to follow the prerecorded movement. This candidate does **not** yet provide server-authoritative live movement or disable the recorded path. The next phase, after verifying local ownership/camera/input, is to stop or replace the replayed movement stream and implement client-compatible local movement/state handling; do not claim this is solved by the UID correction alone.


### Session-UID candidate Build #54 — completed 2027-01-01
- Build run #54 / ID `53098783042`, conclusion **success**, source commit `ef7dc15f9d36d88405ac8b00620e84b0786189b9`.
- Regression test run #591 / ID `53098783050`, conclusion **success** on the same source commit.
- Artifact: `Barbosa139-srv-54`, artifact ID `18384274852`, size 714,450,269 bytes; workflow artifact ZIP SHA-256 `500263f811ef8c4ac7a7fd0c5c13d53c817fc75c1640ab4b8ec0fe5b92b01b78`.
- Signed APK release asset: `Barbosa139-srv.apk`, size 825,499,443 bytes; GitHub release asset SHA-256 `eeeaa90266eac34ffa75c63d4628b1e13fedfbd62cd5f6d4c720d13dbac61c1b`.
- Release download: `https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/build139/Barbosa139-srv.apk`.
- Build steps all passed: manifest, runtime data generation, server regression validation, transplant, signing, artifact upload and release publication.
- This is a build success, **not** a device-test confirmation. Await user test of Build #54. Expected replay log must show `uid_original=10980858 session_uid=<current MajorLogin UID> uid_new=<same current MajorLogin UID>`; the three values must be checked against the same session's `HTTP MajorLogin served local uid=...` line.
- Expected gameplay interpretation remains: this only addresses identity/local ownership. Commands 107/143 remain prerecorded, so movement/actions will still follow the captured route. Do not claim camera or controls are fixed until device test confirms. Next engineering phase after local input/camera verification: replace prerecorded movement with client-compatible live/local movement updates, preserving command identity and timing requirements.


## 2027-01-01 — Build #54 device confirmation; Build #55 profile candidate

### Build #54 device result (user-confirmed)
The user tested Build #54. The authenticated session UID log was 875943804, and command 101 used the same session UID. The local player now actually spawns; the camera follows the character and touch controls respond. This confirms the command-101 local-owner identity fix worked.

The remaining behaviour is still captured replay:
- Match name is NeymarBBJr, and the character is Hayato, matching the recorded capture rather than the local account.
- Default-looking clothes and a vest appear; MP5, bat and USP are present.
- Shooting, kills and magazine/reload events continue automatically even when the user stands still. User input moves/aims the local character but does not authoritatively affect the replayed match state.
- The match eventually returns to the main screen. Whether that is simply the end of the replay stream or a separate client-waited result/termination message remains unproven.

### Command-101 profile field mapping
The command-101 nested profile is now parsed from the 1.39 serializer layout:
- x_ya_u0080F nickname string at +0x14.
- Nested NaLeUvx: avatar ID at +0x08, skin color at +0x0C, clothing-ID list at +0x10, avatar-skill-ID list at +0x14.
- Static evidence maps the avatar ID and clothing list into the player's BaseProfileInfo/avatar properties. See docs/research/139-command101-identity-check.md and disassembly run #227, artifact 139-spawn-narrow-method-bodies (ID 18387419401, ZIP SHA-256 a9bc6c33e7d2c2f5ff12e8bce9abc783cbbdfa4653d6c118f008fa5e58c2e0a0).

### Build #55 — saved local profile candidate
Source commit: 3bacc9c225bcb5566bf535fe4040fce58edb26f4.

The server now rewrites command 101 only:
- UID -> authenticated MajorLogin session UID.
- Nickname -> saved local profile nickname.
- Avatar ID -> saved local avatar ID; the existing default fallback is 102000004 (Adam).
- Clothing IDs -> saved equipment.clothes_ids; default local selection is [0, 0, 0, 0].
- Skin color stays at the local default 5.
- QWi remains 16777217 / 0x01000001.
- Command 107 and 143 packets, other captured profile fields, replay timing and Step 1 at exactly +3000 ms remain unchanged.

The device log now prints before/after nickname, avatar ID, skin color and clothing IDs, plus the original/session/new UID. A missing saved nickname fails closed rather than falling back to the captured name. The avatar-skill list is deliberately left unchanged ([1506] in the capture) because the local profile store currently has no saved skill-selection field; do not claim the skill list is personalized.

Validation:
- Protocol regression run #592 / ID 53107378342: SUCCESS.
- Full APK build #55 / ID 53107378356: SUCCESS; all build, transplant, signing, artifact upload and release steps passed.
- Real-capture dry-run #40 / ID 53107378312: SUCCESS; one command-101 packet rewritten, 22 command-107 and 9 command-143 packets untouched, QWi unchanged, CRC7 and TEA round-trip valid, Step 1 +3000 ms.
- Dry-run artifact ID 18388606854, ZIP SHA-256 47c4e801968159c76def6c3e3ae2ccf681547a6c4915f1e71976cbba202507f0.
- Dry-run used synthetic account LocalGuest / UID 123456789 to validate the serializer. Runtime uses the actual saved account and authenticated session UID.
- APK artifact Barbosa139-srv-55, artifact ID 18389055969, ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337.
- Signed release APK Barbosa139-srv.apk, size 825499443 bytes, SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c.
- Release URL: https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/build139/Barbosa139-srv.apk.

### Exact next action
User must device-test Build #55 and provide srv139.log. Confirm:
1. Match name equals saved local nickname.
2. Avatar is Adam, not Hayato.
3. Clothes match the local saved selection.
4. Camera and controls remain functional.
5. Captured movement/shooting/magazine/kills still replay (expected; no gameplay logic changed).

After that profile check, investigate the actual client messages for local shots, reloads, magazine/ammo and kills, and separately establish whether match termination is stream exhaustion or a client-awaited result message. Do not implement gameplay logic until those message paths and required server replies are evidenced.

### Separate CI note
The optional incremental candidate workflow #199 failed in its pre-existing tools/test_139_mode_stream_schema.py fixture because the test row lacks required DIRECT_JOIN_REQUEST_HEX. This is separate from the full Build #55 workflow and protocol test #592, both of which passed. Keep this known failure visible; do not misattribute it to the command-101 profile rewrite.

## 2027-01-01 — Direct PvE client-input stream decoded (analysis run #42)

### Evidence provenance
- Workflow: Analyze decrypted 1.39 UDP spawn payloads #42, run ID 53109647312, source commit 8d51d73aa18e5941ff0c3b57f08bd66c5dc0ead6, conclusion SUCCESS.
- Artifact: 139-decrypted-udp-payload-structure, ID 18389901547, GitHub artifact SHA-256 8f0bc5c3ffbf6ac265e485abb7e8bb1b21f92390ecbb29c4ca294f05dd232f73.
- The analysis separates the captured direct-PvE client-to-server UDP stream from the server-to-client replay stream. The extracted client stream is research-only and is not wired into the runtime server.
- Direct PvE capture counts: 24,543 client→server packets over 907,871 ms; 38,030 server→client packets over 913,244 ms.

### Observed input and state command counts

| Direction | Command | Known enum/name | Count | What is established |
|---|---:|---|---:|---|
| Client → server | 104 | RUDP_START_FIRE | 263 | Client emits firing-start/action packets. |
| Client → server | 105 | RUDP_STOP_FIRE | 241 | Client emits firing-stop packets. |
| Client → server | 133 | RUDP_START_RELOAD | 40 | Client emits reload-start packets. |
| Client → server | 134 | RUDP_STOP_RELOAD | 38 | Client emits reload-stop packets. |
| Client → server | 253 | RUDP_PVE_TAKE_DAMAGE | 1,589 | Client emits PvE damage reports; exact field meanings/authority still need handler disassembly. |
| Client → server | 248 | RUDP_FULL_AMMO | 6 | Client emits full-ammo-related packets; do not assume this is a server grant. |
| Client → server | 433 | RUDP_REQUESTREVIVE | 2 | Client emits revive requests. |
| Server → client | 207 | RUDP_WEAPON_AMMO_IN_CLIP_SYNC | 114 | Server stream carries magazine/ammo-in-clip state updates. |
| Server → client | 106 | RUDP_TAKE_DAMAGE | 470 | Server stream carries damage events. |
| Server → client | 107 | RUDP_DEAD | 22 | Server stream carries player-death events; this is not the zombie-kill command. |
| Server → client | 419 | RUDP_AI_DEAD | 185 | Server stream carries AI/zombie-death events. |
| Server → client | 431 | RUDP_PVE_ROUND_NOTIFY | 9 | Server stream carries PvE round notifications. |
| Server → client | 432 | RUDP_PVE_PLAYER_DAMAGE | 1,328 | Server stream carries PvE player-damage events. |
| Server → client | 435 | RUDP_NOTIFYREVIVE | 42 | Server stream carries revive notifications. |
| Server → client | 103 | RUDP_MATCH_END | 1 | An explicit match-end command is present. |

Counts are from the one retained direct Zombie PvE capture, not general 1.39 traffic. Command names are the current protocol enum labels used by the analyzer; exact payload field layouts are not yet fully mapped.

### Match termination — important finding
The server→client stream contains exactly one command 103 (RUDP_MATCH_END) at 900,442 ms. The same server→client stream continues with packets through 913,244 ms. Therefore the match-end signal is not merely the end of the captured UDP stream: an explicit match-end packet occurs about 12.8 seconds before the stream's final packet. This strongly identifies command 103 as the relevant end transition; the precise win/loss/result fields and client handler behavior still require disassembly. Do not simply truncate or exhaust the replay and expect the client to infer a result.

### Payload evidence and limits
- Commands 104/105 are 16-byte/14-byte decrypted payloads in sampled events; the common leading four-byte QWi is 01 00 00 01. The remaining bytes are preserved as opaque fields until the 1.39 structs/handlers are disassembled.
- Commands 133/134 are 12-byte decrypted payloads in sampled events. Their trailing fields differ; do not assign weapon IDs, timers or player IDs from byte patterns alone.
- Command 248 samples are 10-byte payloads. Exact fields remain unresolved.
- Command 253 samples are 95-byte payloads. It is frequent (1,589 packets) and is a strong candidate for the client-side PvE damage/hit report path, but exact per-field semantics and validation are not yet established.
- Command 207 samples are 12-byte server→client payloads. The enum identifies clip-ammo synchronization, but the exact weapon ID, clip count, reserve count and player identity offsets still need the receiving handler/serializer.
- Command 103's one sampled payload is 3 bytes (03 02 00 after decryption). This is not enough to label the result as win or loss without the enum/handler evidence.

### Server-authoritative work implied by the capture
The client→server stream supplies input/action reports; the server→client stream supplies authoritative-looking ammo, damage, AI-death, round, revive and match-end updates. A real playable PvE server must stop replaying the captured values and maintain its own per-session state for firing/reload validation, weapon clip/reserve ammo, zombie health/death, player health/death/revive, round progression, and final match result. It must then emit the corresponding 207/106/107/419/431/432/435/103 updates from that state as appropriate.

Not yet proven: whether each 104/105/133/134 input receives a direct acknowledgement, which messages the client requires before updating local visuals, whether 253 is a client hit report or a separate PvE damage notification with additional conditions, and the exact response/replication order. No one-to-one request/response mapping is claimed from counts alone.

### Next exact research step
Disassemble the 1.39 RUDP command dispatch and receive handlers for 103, 104, 105, 106, 107, 133, 134, 207, 248, 253, 419, 431, 432, 433 and 435. Recover serializer field offsets/types and callsites, then correlate those with the packet samples and event timestamps. In parallel, finish the active run #228 spawn/waiting-room method pass. No gameplay logic or APK build is authorized until the handler contracts are mapped.

## 2027-01-01 — Fire/reload/ammo method evidence from exact 1.39 disassembly run #228

Evidence: Inspect 1.39 spawn and waiting-room methods run #228, ID 53109647491, artifact 139-spawn-narrow-method-bodies ID 18388759425, GitHub artifact SHA-256 e2457e72c118483443659f29388cbda3c0f6fd9e97da8e69bc02c457d382f939.

Confirmed outgoing client action paths from ARM disassembly:
- PlayerNetwork.StartFiring at RVA 0x00951D10 calls GameFacade.Send with message ID 0x68 (decimal 104).
- PlayerNetwork.StopFire at RVA 0x00951A48 calls GameFacade.Send with message ID 0x69 (decimal 105).
- PlayerNetwork.OnWeaponReloadStarted(float) at RVA 0x0094E524 calls GameFacade.Send with message ID 0x85 (decimal 133).
- PlayerNetwork.OnWeaponReloadFinished() at RVA 0x00954158 calls GameFacade.Send with message ID 0x86 (decimal 134).

Confirmed receive/replication methods:
- PlayerNetwork.SyncStartFire(byte) at RVA 0x00952FC4.
- PlayerNetwork.SyncStopFire() at RVA 0x0094AC4C.
- PlayerNetwork.SyncStartReload(float) at RVA 0x00954A6C.
- PlayerNetwork.SyncStopReload(HhTcxLg) at RVA 0x0095012C.
These method signatures establish the client-side fire/reload state update paths. They do not establish that every local input requires a distinct acknowledgement; the exact command-dispatch-to-handler mapping is still being resolved.

Ammo-in-clip path:
- PlayerNetwork.SyncWeaponAmmoInClip(YNZT) at RVA 0x0094F808 receives DTO YNZT.
- Exact 1.39 metadata identifies YNZT fields: QWiJtu0081D uint at object offset +0x08; JPtvYsD uint at +0x0C; MEU_ifX uint at +0x10.
- The method reads the two uints at +0x0C and +0x10 and passes them to 0x01609608, metadata name lu0080_Ek_l(uint,uint), which spans 0x01609608–0x016096DC. Thus both values feed the player weapon-ammo state update. Their individual semantic labels (clip vs reserve or another pair) still require the receiving helper/dataflow trace.
- Capture evidence remains: command 207 appears 114 times server→client, with 12-byte decrypted payloads consistent with QWi plus two uint fields.

PvE kill counter:
- Player.OnPlayerPVEKillCountChanged(uint32,uint32) exists at RVA 0x00919940. This proves a two-uint PvE kill-counter update method exists, but does not yet prove which network command invokes it.
- The direct-PvE capture contains 185 server→client command 419 (RUDP_AI_DEAD) events and 22 command 107 (RUDP_DEAD) events. Command 107 is player-death state, not the zombie-kill notification.
- The precise command-419 handler and the connection to Player.OnPlayerPVEKillCountChanged remain unresolved pending the handler-dispatch pass.

No gameplay implementation or APK build was performed. Keep the current replay unchanged until message DTOs, field meanings, dispatch registrations and state transitions are proven.

## 2027-01-01 — Match-end handler and result DTO confirmed (run #229)

Evidence: exact 1.39 narrow disassembly run #229, workflow ID 53110110964, artifact ID 18390260760, GitHub artifact SHA-256 34324efb186bc4ab541a6cc2c866cd729197171519a8f05de2b4b4a5a0e2663f.

- Exact handler: RobotClient.GameBase.OnMsgMatchEnd(GSwbdM_) at RVA 0x024027F8.
- DTO: GSwbdM_ (TypeDefIndex 4616), fields GcgApGW byte at object offset +0x08 and z_NOyuC ushort at +0x0A.
- GSwbdM_.UnSerialize at RVA 0x0224B8A0 reads one byte into +0x08, then one ushort into +0x0A. This matches the captured decrypted command-103 payload of three bytes: 03 02 00.
- The OnMsgMatchEnd body does not read its res argument or either DTO field. It checks the GameBase state at this+0x14, returns if the state is already 2, changes state 1 to 2, dispatches several match-end UI/event callbacks (event IDs passed include 0x64, 0x67, 0x65, 0x6B and 0x6E), then marks the GameBase completion flag at this+0x18.
- This proves the client has an explicit match-end handler and that command 103 is not merely a stream-exhaustion marker. The direct PvE capture's command 103 occurs at 900,442 ms while server packets continue through 913,244 ms.
- The two DTO fields are not interpreted by this handler. Do not label 03/02 as win/loss based on this code. The handler is the explicit terminal transition; result presentation may be populated elsewhere.
- RobotClient.GameBase.OnMsgPlayerDead(yqE_RGM) is at RVA 0x0240259C. It reads the message's +0x08 value and updates the GameBase/player-death path. This is distinct from the AI-death event command 419.

Important boundary: the registration trace still reports delegate targets unresolved for command 103. The exact named handler + matching DTO type/shape is strong handler evidence, but the command-to-delegate registration edge should still be closed before implementing.

Next: inspect the match-end UI event subscribers / result model to learn where win/loss is supplied; resolve registration table pointers for command 103 and 419; map the AI-death and command-253 damage handlers; disassemble ammo helper lu0080_Ek_l(uint,uint). No gameplay logic or APK build yet.


## 2027-01-01 — Build #54 device validation; Build #55 profile candidate and PvE message map

Build #54 is now device-confirmed: the session UID matches MajorLogin, the local player owns the entity, the camera follows the player, and touch controls respond. The match still shows the captured NeymarBBJr/Hayato profile and captured outfit/vest. MP5, bat and USP appear. Firing, magazine changes, damage and zombie kills continue on the captured replay even while the user stands still; local shooting/reload does not alter the replayed outcome. This confirms ownership/camera/input only, not authoritative gameplay.

Build #55 is the profile-only candidate: command 101 now takes nickname, avatar ID (local saved value, Adam fallback 102000004) and clothing IDs from the persisted local profile. Current MajorLogin UID, QWi 16777217, commands 107/143 and Step 1 +3000 ms are unchanged. Test #592 and full Build #55 passed; dry-run #40 rewrote only command 101. Artifact Barbosa139-srv-55 ID 18389055969; ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337; signed APK SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c. Device test is still pending.

The direct PvE message map is now documented in `docs/research/139-pve-gameplay-message-map.md`. Key findings: client fire/reload inputs are commands 104/105/133/134; the detailed PvE hit report is command 253; server magazine updates are command 207; damage feedback is command 432; zombie deaths are command 419; round updates are 431; and match termination is explicit command 103. Command 103's first payload byte is MatchEndType (PVEWin=1, PlayerDead=2, TimeOut=3); the captured 03 02 00 is TimeOut with secondary ushort 2. The server stream continues about 12.8 seconds after command 103, so return-to-menu is not stream exhaustion.

No gameplay logic has been implemented. The next action is to device-test Build #55 and send srv139.log. After that, proceed to design the local authoritative PvE state engine from the mapped inputs/results; do not replay captured ammo/damage/AI-death/match-end outcomes as live gameplay. Full field and handler-edge limits are recorded in the research document.


## 2027-01-01 — Handler registration MethodInfo mapping closed (run #233)

The registration trace now maps command 103's MethodInfo pointer 0x02E00634 to UekDT_u_dyu0080wQUb at code RVA 0x00AC7FA8. Registration callsite 0x00AD8F94; delegate creation 0x00AD8F68. Command 133 maps to UekDT_u_au0081u007FW__F at 0x00AE3644; command 134 maps to UekDT_u__q_YstJ at 0x00AE11F8. The raw runtime delegate function-pointer table remains unresolved, but MethodInfo-to-code mapping confirms the handler identities.

Run #233: workflow ID 53113414574; artifact ID 18390799982; SHA-256 5095484bc936444da1d9638a79ba9ede374323cddf1593f8420b077c812abdd9. Static analysis only; no gameplay logic changed.


## 2027-01-01 — Build #55 device-confirmed; ammo research next

Build #55 device test PASSED for profile/ownership: saved nickname JamesTasin is visible, avatar Adam is visible, default/starter clothes are used (`clothes=[0,0,0,0]` fallback), camera and controls work. Test log reports `session_uid=611577350`, `qwi=16777217`. Shooting/reload inputs do not control the match yet; kills, ammo, timer, HP and other state still tick from the recording.

Weapons visible (MP5, bat, USP) are consistent with 1.39's default/fixed PvE loadout (MP5 default main weapon; bat and USP fixed); this is distinct from the recorded ammo state, which is confirmed replay-driven. Main-weapon selection is a separate pre-match flow.

Ammo evidence: command 207 DTO `YNZT` is QWi + weapon ID (+0x0C) + clip count (+0x10); `PlayerNetwork.SyncWeaponAmmoInClip` at 0x0094F808 calls inventory helper `_BB_wuZ.lu0080_Ek_l` at 0x01609608. Commands 104/133/134 fields are mapped in `docs/research/139-pve-gameplay-message-map.md`. Capture counts: 104=263 client→server, 207=114 server→client, 133=40 client→server. Command 104 includes READY and FIRE states, so do not decrement once per packet without tracing shot cadence.

Run #234 (workflow ID 53116527547) is active, extending exact disassembly to local weapon fire/update and command-207 dispatch. No gameplay logic or APK build has been made. Next: close local per-shot ammo consumption and handler registration, then design a single-shot-only ammo test that suppresses recorded command-207 updates for that session/weapon. Preserve command-101 UID/QWi, commands 107/143 and Step 1 +3000 ms.
