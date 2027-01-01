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


## Login/new-user, offline and graphics investigation — findings (2026-12-30)

### New-user branch: HTTP 404, not nickname field

The first RequestLogin sends a MajorLoginRes request (HttpManager.RequestPost<MajorLoginRes> at callsite 0x00F54D4C). On nonzero HTTP error, ProcessMiddleLoginRes passes the error to ProcessLoginError. ProcessLoginError (0x00F58AA8) explicitly compares the error code with 0x194 (404) at 0x00F58F7C. On that exact branch it calls the virtual UIBaseModel.NotifyDataChanged with property ID 4 (PropID_LoginRetNewUser). UILoginController_OnDataChanged (0x00C6D968) and UIChangeNamePopupWindowController_OnDataChanged (0x01756A98) both listen for property 4 and enter the name-creation path. Therefore the first-install /MajorLogin HTTP response must be status 404; the response body/protobuf nickname is not the signal. The client then has a RequestPlatformRegister(nickname, avatar_id) path with PlatformRegisterRes(success, reason).

LoginRes.nickname is indeed protobuf field #4, confirmed by its ProtoMember custom-attribute generator at 0x0042FA60 (ProtoMemberAttribute(4)). Its protobuf field key is 0x22; an explicitly encoded empty string is 22 00. This field was a red herring for name creation. The current blank nickname rewrite cannot trigger the branch by itself. No source patch has been made; map the 404 → register → retry flow before implementing.

### Server status/offline

UIModelLogin.RequestServerStatus (RVA 0x00F53BE4) makes a managed HttpManager.RequestGet<UIModelLogin.ServerStatusInfo> call at 0x00F541C8. ServerStatusInfo has code and billboard_msg. The isolated barbosa_skip_serverstatus.json stub suppresses this managed GET; it is not a raw native socket connect. Whether it removes the network error is untested and requires a Pad 6 test plus Android/Unity logcat. The Python server log only records requests that actually reach its listener; it cannot prove that an attempted external GET did not occur.

The patch spec's current source asset is OG.Reference.apk, not the run #174 integrated candidate. A valid isolated test must start from run #174's signed/integrated APK and apply only this stub, preserving all prior localhost/server changes. No APK has been built or proposed. The user requested no new APK before the investigations are answered; retain that hold until the single-variable device test is explicitly scheduled.

### Graphics gate logic

- HasHighFPSSetting: PlayerPrefsUtil.HasKey("HighFPS") — preference existence, not a hardware capability test.
- ShowHighFrameOption: matching DevSpecWhitelistData.bShowHighFramerateUI.
- IsHighFramerate: if HighFPS key exists, GetQuality()==3 and saved GetHighFPSSetting()==EHighFPS.On (0); otherwise matching row's bEnableHighFramerateDefault.
- ShowShadowOption: true if PlayerPrefs has ShowShadow; otherwise matching row's bEnableRTShadow.
- GetShadowSetting: saved ShowShadow value if present; otherwise default Off=1.
- IsHDGraphics: matching row's bEnableHDGraphics.
- GetMemoryLevel: SystemInfo.systemMemorySize compared with internal memory thresholds.

The whitelist row fields are device name, OS, CPU, GPU, RAM range, quality/graphic level and four flags (bShowHighFramerateUI, bEnableHighFramerateDefault, bEnableRTShadow, bEnableHDGraphics). DevSpecWhitelistDataManager.OnInit reads device model, OS, processor type, graphics device name and system memory, then selects the best-scoring matching row via SetupSortPriority.

Files can establish formulas and preference keys. To determine HasHighFPSSetting from files, inspect the current app PlayerPrefs for HighFPS; for ShowShadowOption inspect the ShowShadow key and, if absent, the matched row's bEnableRTShadow; for IsHighFramerate inspect saved HighFPS value + Quality, or the matched row's default flag if no key exists. The current branch does not contain the Pad 6 PlayerPrefs file or actual matched whitelist row. Exact live return values require those files or a device trace. A Xiaomi Pad 6 row can be matched using its device model/Android/Snapdragon 870/Adreno 650/8 GB profile, but enabling UI does not itself prove stable rendering capability.

### Workflow/evidence boundary

Corrected analysis workflow run #17 succeeded (run ID 52723312042, head d696057dd225efcfb3d35110a582119fa00df25a). It produced Capstone ARM disassembly and Il2CppInspector metadata/type output. Earlier Ghidra outputs with incorrect XOR/mode assumptions must not be used; the corrected Capstone ARM instruction report and custom-attribute generator prove the findings above. No APK build was started; #174 remains latest successful candidate. Purchase/account/economy work remains deferred until after the three investigation gates.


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


## 2026-12-30 — High FPS analysis checkpoint

### Repository/build state
- Active branch: `feature/legendary-139-aux-tcp`.
- Branch HEAD before this checkpoint: `98adee9cdeb802c5275f1c17703ab615733ef2da`.
- Latest successful APK candidate build: run #178, ID `52742823121`, source commit `39c4662166262f12e355a2364dd79c24f81654c5`; artifact ID `18236768340`, name `legendary-barbosa-139-match-replay-candidate`, archive SHA-256 `ae4278519027ddefd8d1d6ba285bd9cc360cb658b4d7319d7fb8cdf3dd1e141e`. No graphics patch is included.
- Analysis run #22 succeeded: ID `52763900320`, source commit `0adc85dd4cd3906184d0a3a2f90a971a962d2b22`, artifact ID `18246941170`, archive SHA-256 `71be5217b10b2a66ec8c3e4102a6bd2a7af60ca779ab7d74b5803390b484b106`.
- Analysis run #23 was started from commit `98adee9cdeb802c5275f1c17703ab615733ef2da`, run ID `52764670161`; at checkpoint time it was still in progress at the `Analyze login callbacks and graphics capability gates` step. It includes expanded ARM disassembly targets for the High FPS setter, quality methods, UI toggle callbacks, GraphicQualityConfigData and GameFacade.SetFrameRate. Check final status/artifact before using it.
- This work has not started an APK build, applied a native patch, spoofed a device model, or changed game graphics settings. The user previously requested investigation first and no graphics build yet.

### Exact High FPS gates confirmed from 1.39 ARM disassembly
- `ShowHighFrameOption()` RVA `0x0126F3F8`: UI visibility depends on DevSpecWhitelistDataManager singleton + matching row + row flag `bShowHighFramerateUI` at offset `0x28`. It does not check PlayerPrefs.
- `HasHighFPSSetting()` RVA `0x0126F268`: calls `PlayerPrefsUtil.HasKey("HighFPS", false)`; it answers whether the local preference exists.
- `GetHighFPSSetting()` RVA `0x0126F328`: calls `PlayerPrefsUtil.GetInt("HighFPS", 1, false)`; enum `On=0`, `Off=1`, missing key defaults Off.
- `IsHighFramerate()` RVA `0x0126F0AC`:
  - If the HighFPS key exists: `GetQuality(true) == 3` (Ultra) AND `GetHighFPSSetting() == 0` (On).
  - If the key does not exist: returns matched whitelist row `bEnableHighFramerateDefault` at offset `0x29`.
- Pad 6 user observation: Ultra preset selected; High FPS row absent. This confirms the visibility gate is false. A missing HighFPS key cannot explain row invisibility.
- Forcing ShowHighFrameOption true would only expose the control; it does not itself set HighFPS=On or prove frame-rate application.
- The row data is loaded through ConfigDataManager.LoadCSVNoCache. OnInit gathers Unity device model, processor type, graphics device name and system memory, scores candidate rows and selects a matching row. Actual whitelist CSV rows have not been recovered.
- Neither `ASUS_I001D` (ROG Phone II) nor `SM-G975F` (Galaxy S10+) appears in available metadata/disassembly. Their whitelist eligibility is unconfirmed; do not spoof either based on guesswork.

### New analysis targets
The target list now includes:
- `GameSettingData_SetHighFPSSetting` 0x01270D98
- `GameSettingData_GetQuality` 0x0126EA30
- `GameSettingData_SetQuality` 0x0126E884
- `GameSettingData_GetGraphicQuality` 0x0126EE40
- `GameFacade_SetFrameRate` 0x015FA1AC
- `UISettingController_OnUIInit` 0x01973FF4
- `UISettingToggleGroup_OnEnable` 0x01CA9954
- `UISettingToggleGroup_SetTogglesGroup` 0x01CA9FE8
- `UISettingToggleGroup_OnValueChange` 0x01CAA424
- `UISettingToggleGroup_SetToggleValue` 0x01CAAC30
- `GraphicQualityConfigData_LoadDataFromConfig` 0x0127DE68
- `GraphicQualityConfigData_GetCurrentConfig` 0x0127EED8
Ghidra pseudocode for several targets is unreliable (bad-instruction/context warnings); use Capstone ARM disassembly for exact instruction-level conclusions.

### Next exact operations
1. Inspect run #23's artifact and the newly added ARM disassembly for the High FPS setter, quality methods, frame-rate application and UI toggle callback wiring.
2. Trace callers of GameSettingData.IsHighFramerate and GameFacade.SetFrameRate to determine the frame-rate value applied when HighFPS=On.
3. Recover the DevSpecWhitelistData CSV ResourceID/data rows if possible; determine whether Pad 6 has a matched row and whether 2019 flagship candidates are actually listed.
4. Only after those facts are established, propose a minimal native visibility patch and separate preference-setting route. Do not patch/build without explicit user approval.


## 2026-12-30 — High FPS runtime application chain confirmed

Analysis run #23 succeeded:
- Workflow run #23, ID `52764670161`, source commit `98adee9cdeb802c5275f1c17703ab615733ef2da`.
- Artifact ID `18246467272`, archive SHA-256 `944f101ad348009edfb7c97c96d481f33706386aceee3ae36b925cc784b2cfc6`.
- Artifact contains exact Capstone ARM disassembly for High FPS setter, quality methods, GameFacade frame-rate method, UI toggle group and UI callbacks.

### Confirmed frame-rate mapping
- `GameSettingData_SetHighFPSSetting(EHighFPS value)` at `0x01270D98` calls `GameFacade.SetFrameRate`.
- `EHighFPS.On=0` maps to 60 FPS; `EHighFPS.Off=1` maps to 30 FPS.
- `GameFacade.SetFrameRate(int)` at `0x015FA1AC` accepts -1, 30, 60 or 90. When passed 60, it checks `GameFacade.IsROGPhone` (static field offset `0x78`): false => 60, true => 90. It then calls Unity `Application.set_targetFrameRate` at `0x01F487FC`.
- This proves the 90 FPS gate is the dedicated `GameFacade.IsROGPhone` flag.
- `UISettingToggleGroup_OnValueChange` at `0x01CAA424` calls `PlayerPrefsUtil.SetInt` at `0x01A9BF48` using the serialized `m_SettingKey` and selected content. This generic group stores the HighFPS enum; the GameSettingData setter applies the frame rate.
- UI callbacks include paths that call `GameSettingData.SetHighFPSSetting(1)` (Off) and `SetHighFPSSetting(0)` (On). Thus On persists as enum 0 and applies 60/90 depending on IsROGPhone.

### ROG detection remains to be proven
- `GameFacade.IsROGPhone` is a static bool at field offset `0x78`.
- The user-suggested 2019 ROG Phone II model `ASUS_I001D` is a strong candidate for the device-detection path, but the exact model comparison is not yet inspected and no whitelist row is confirmed.
- Added `GameFacade__cctor` at RVA `0x015FACF4` to the target list.
- Run #24: ID `52765786267`, source commit `4307683da87d08d19216ac58e2db356bd22acb0c`, in progress at checkpoint time.
- Run #25: ID `52765799945`, source commit `16dfb140dc40c0bd6a1cd0c96e2b4627357509a4`, in progress at checkpoint time; includes the static-constructor target in Capstone disassembly. Use this run's artifact for exact instructions.

No native patch, device spoof, PlayerPrefs modification, or graphics APK build has been applied. Next step is inspect GameFacade static-constructor logic, confirm whether ASUS_I001D triggers IsROGPhone, and then recover/check the DevSpec whitelist row needed to expose the High FPS UI.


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

- Confirmed managed reads of GameFacade.IsROGPhone (same GameFacade static-fields block, offset 0x78) in exactly these two methods in the current method-aware xref report:
  - GameFacade.SetFrameRate(int) at 0x015FA1AC: 60-to-90 upgrade gate; then calls Unity Application.set_targetFrameRate.
  - VibrateManager.isAsusRogPhone() at 0x01A58034: getter returning the same bool. No evidence that this getter feeds High-FPS option visibility, shadow visibility, or High-FPS default state.
- No IsROGPhone dependency was identified in GameSettingData.ShowHighFrameOption (0x0126F3F8), ShowShadowOption (0x0126F4EC), or IsHighFramerate (0x0126F0AC). These remain separate whitelist/PlayerPrefs/quality gates.
- The build's relevant ASUS literal is ASUS_Z01QD; ASUS_I001D and SM-G975F are absent. COWGameEntry.Awake compares SystemInfo.get_deviceModel() using String.Contains("ASUS_Z01QD"); on match it sets GameFacade.IsROGPhone=1 at 0x01E3D790 and GameFacade.EnableDTS=1 at offset 0x79 (0x01E3D7A0).
- Key metadata run #9 (52794034437) succeeded; artifact 18259177543, SHA-256 c20071edffdd4486033093fc14fc56d181affad16ea5550b562b447db792d0e8. Metadata input SHA-256: 2ebe1be70c2fdd452001dc189197eb896d4c23696062b6bc11e63de8e0153385. Artifact report not independently inspected; no new key/IV conclusion.
- UnityPy TextAsset workflow run #3 (52794191398) failed with exit 139 after resolving assets/resources/config/bundle.bytes; treat as a parser crash, not absence of data. No artifact produced. Avoid broad UnityPy conversion.
- V9 scope remains: no DES key/IV recovery, no protected-payload decryption, and no proprietary whitelist-row dumping. Continue only safe structural analysis and normal application behavior.
- Next: trace callers of GameFacade.SetFrameRate and separately verify UI callback paths for the three GameSettingData gates. Stable 60 FPS/frame pacing remains the goal. No APK modification or device test performed.


## 2026-12-31 — Combined HighFPS startup writers: exact ARM evidence

Analysis run #2 (focused caller workflow), ID `52842369443`, job ID `163578992741`, completed successfully. Artifact ID `18277269999`, name `139-fps-caller-disassembly`, SHA-256 `cb4265a7b17c55fa202c543bd23507ac288dcb086cd22b0695a25b51afd55a34`. The artifact was generated from the exact Research ARMv7 library and the existing successful metadata artifact (analysis run #22). No APK build or binary modification.

### COWGameEntry startup branch — confirmed

Method entry: `COWGameEntry.Awake 0x01E3CE54`.

1. Calls `GameSettingData.IsHighFramerate` at `0x01E3D7F8`.
2. Moves the return value into r1 at `0x01E3D7FC`.
3. Compares it with 1 at `0x01E3D804`.
4. `bne 0x01E3D83C` at `0x01E3D810` selects the true branch.
5. False path sets r1=60 (`mov r1, #0x3c`) at `0x01E3D834`, then branches to the shared call.
6. True path sets r1=30 (`mov r1, #0x1e`) at `0x01E3D85C`.
7. Both paths call `GameFacade.SetFrameRate` at `0x01E3D864`.

This confirms the inverted mapping: IsHighFramerate=true -> 30; false -> 60. It is not a misread.

### IsHighFramerate decision — confirmed

Method `GameSettingData.IsHighFramerate 0x0126F0AC`:

- `HasHighFPSSetting` call: `0x0126F124`; zero result branches to the no-saved-preference / whitelist path at `0x0126F12C`.
- Saved-preference path calls `GetQuality` at `0x0126F160`; `cmp r0, #3` at `0x0126F168`; `bne 0x0126F224` at `0x0126F16C` returns false unless quality is exactly 3.
- At quality 3, calls `GetHighFPSSetting` at `0x0126F19C`; `cmp r0, #0` at `0x0126F1A4`; `movweq r4, #1` at `0x0126F1A8` returns true only for saved On=0.
- Without a saved preference, it obtains the selected whitelist row and reads byte offset `0x29` at `0x0126F218`. That value is the HighFPS default.

### Setter and UI callback — confirmed, startup ordering still partly unresolved

- `GameSettingData.SetHighFPSSetting 0x01270D98` compares enum input r4 with 0 at `0x01270DF0`. On=0 sets target 60 at `0x01270E4C`; Off=1 sets target 30 at `0x01270E28`. It tail-branches to `GameFacade.SetFrameRate` at `0x01270E58`.
- `UISettingController__OnUIInit_m__3 0x0197C500` is the only direct BL caller of that setter, at `0x0197C598`. Its `r5 == 1` branch is `cmp r5,#1` at `0x0197C554` / `bne 0x0197C5A0` at `0x0197C558`; that path passes enum 1 (Off) in r1 at `0x0197C590`. The callback does not pass On=0 to this setter at that callsite.
- `GameFacade.SetFrameRate` has one direct BL callsite from Awake at `0x01E3D864`; the setter's call is a tail B at `0x01270E58`. The initial fast report counted BL only, so it under-reported the second route in its direct-call inventory. The raw disassembly above independently confirms the tail branch. Update the tracer to count both BL and B.
- The callback is a UI event handler created by the settings controller. The current disassembly does not yet establish whether its event fires automatically during first settings-view initialization. Do not claim it is definitely the last startup writer until the toggle-group registration/initialization path is traced.

### Four requested cases

1. No saved HighFPS key: IsHighFramerate reads whitelist byte `0x29`. If true, Awake requests 30; if false, Awake requests 60. Awake is the last *confirmed* writer inside the startup method. A later UI event may overwrite to 30 if the callback is emitted with r5=1; automatic emission at initialization is still unknown.
2. Saved HighFPS=On (0), Quality=3: IsHighFramerate is true by the exact quality and enum comparisons; Awake requests 30. The observed callback branch also writes Off=1/30, not 60. Confirmed static result: this path does not yield 60 at startup.
3. The inverted mapping is real: `cmp/bne` at `0x01E3D804/0x01E3D810`, false branch constant 60 at `0x01E3D834`, true branch constant 30 at `0x01E3D85C`. Confirmed.
4. One saved key HighFPS=0 plus Quality=3 does not produce 60 without a native patch; it makes IsHighFramerate true and Awake requests 30. Confirmed.

`GameFacade.SetFrameRate` accepts 30/60/90; 30 remains 30, while 60 is upgraded to 90 only when IsROGPhone is true. Pad 6 does not match the ASUS_Z01QD ROG branch.

### Workflow and scope

- The full Il2CppInspector/Ghidra feature workflow attempts #56 and #57 were interrupted by runner shutdown during metadata generation and produced no new artifacts. The focused lightweight workflow run #2 succeeded by reusing the already successful metadata artifact.
- The new focused trace is static-only. No on-device test, PlayerPrefs edit, whitelist change, native patch, or APK build was performed.
- Protected whitelist payload decryption remains out of scope.

### Exact next action

Trace `UISettingController.OnUIInit` callback registration and `UISettingToggleGroup` initialization to establish whether the m__3 event callback is automatically raised during first settings-view construction. Correct `tools/trace_139_fps_callers.py` to report the setter's B tail-call as well as BL references. Then update both Markdown checkpoints and re-verify branch HEAD.


## 2026-12-31 — UI initialization and all FPS setter callers (B + BL corrected)

Focused trace run #6: workflow ID `52844294431`, job `163585536362`, success. Artifact `139-fps-caller-disassembly` ID `18278713567`, SHA-256 `89793c32fb594e82cd6e3f984c52354353de2cac2514292020ef3dde2b9a8a61`.

### Corrected full setter caller inventory

The first focused report counted BL instructions only. The tracer now scans both ARM immediate B and BL instructions, so tail calls are included.

- `GameFacade.SetFrameRate`:
  - BL from `COWGameEntry.Awake` at `0x01E3D864`.
  - Tail B from `GameSettingData.SetHighFPSSetting` at `0x01270E58`.
- `GameSettingData.SetHighFPSSetting`:
  - Tail B from `UISettingController_OnQualityChange` at `0x0197B1CC`; registers pass enum 1 (Off).
  - BL from `UISettingController__OnUIInit_m__3` at `0x0197C598`; its `r5==1` branch passes enum 1 (Off).
  - Tail B from `UISettingController__OnUIInit_m__E` at `0x0197D594`; registers pass enum 0 (On).
- Setter mapping itself remains confirmed: On=0 -> 60; Off=1 -> 30.

### UI-init selection path

- `UISettingController_OnUIInit` entry `0x01973FF4` obtains `IsHighFramerate` at callsite `0x01975CD0`.
- It computes `r1 = r0 XOR 1` at `0x01975CE8` and calls `UISettingToggleGroup_SetToggleValue` at `0x01975CF4`.
- `UISettingToggleGroup_SetToggleValue` at `0x01CAAC30` calls `UIToggle_set_value` at `0x01CAACE4`.
- `UIToggle_set_value` at `0x0250FCEC` checks `mStarted` (object byte offset `0x4D`). When the toggle is already started and a value change is required, it sets notify=1 and branches to `UIToggle_Set` at `0x0250FD24`.
- `UIToggle.Start` at `0x02510E5C` sets `mStarted=1` at `0x02510EF4`, calls `UIToggle_Set` using the serialized `notifyChangeOnStart` field at `0x02510F08`, and clears `mInitSet` at `0x02510F10`.
- `UIToggle_Set` dispatches its event delegate through `blx r3` at `0x025101B4` when notification is requested and the state changes.

The two generated OnUIInit callback methods map to the two setting values:
- `UISettingController__OnUIInit_m__E` tail-calls SetHighFPSSetting with enum 0 (On), yielding 60.
- `UISettingController__OnUIInit_m__3` calls SetHighFPSSetting with enum 1 (Off) only on its `r5==1` branch, yielding 30.

### Correct combined result and confidence

The Awake branch is definitely inverted: IsHighFramerate true -> 30; false -> 60. UISettingController.OnUIInit later selects the opposite-index toggle based on that same boolean, and a changed, already-started UIToggle can dispatch the selected callback, which corrects the requested FPS to the intended On/Off value.

However, the event only dispatches if the selected toggle state differs from its serialized current state. The exact prefab `startsActive` values are not in the IL2CPP disassembly/metadata artifact, and the direct delegate registration binding has not yet been resolved. Therefore:

1. No saved key: Awake requests 30 when whitelist default is true, 60 when false. If UI-init event fires, the final request is corrected to 60 for true/On or 30 for false/Off. Final cold-start writer/value is conditional on prefab state.
2. Saved HighFPS=0 + Quality=3: IsHighFramerate=true; Awake requests 30. UI init selects On and may invoke m__E to request 60 if the On toggle changes. 60 is possible with no patch or whitelist change, but it is not yet proven unconditional.
3. The inverted true->30 / false->60 branch is confirmed, not a misreading.
4. A single saved HighFPS=0 key plus Quality=3 does not by itself guarantee 60 from the startup method. It yields 60 only if the UI On callback is emitted; otherwise the Awake request of 30 remains.

The quality-change callback `UISettingController_OnQualityChange` is separate and forces Off=1/30 on its relevant branch; do not mistake it for the initial UI-selection callback.

### Next investigation

Inspect the actual UI prefab serialized `startsActive` values and verify which delegates are bound to the On and Off toggle events. Use only the unprotected ordinary UI asset if available; do not decrypt protected whitelist/config payloads. No device test, PlayerPrefs edit, whitelist modification, native patch, or APK build was performed.


- Follow-up asset availability check: the Research release asset listing has no standalone Unity prefab, scene, or asset-bundle file. Therefore the serialized `UIToggle.startsActive` values (field offset `0x24`) cannot be verified from the currently inspected release assets. Keep the final startup result conditional until an ordinary, unprotected UI asset containing that component data is available.
- `tools/trace_139_fps_callers.py` now scans ARM B and BL immediate branches (including the SetHighFPSSetting tail-call) and its header documents that coverage. Indirect/Thumb call references remain outside the scan.


### Correction — OnQualityChange also mirrors IsHighFramerate (not always Off)

A closer read of `UISettingController_OnQualityChange` at `0x0197ABD0` corrects the shorthand above:

- It calls `GameSettingData.IsHighFramerate` at `0x0197B15C`.
- It compares the returned value with 1 at `0x0197B168`; `bne 0x0197B1A0` at `0x0197B174` selects the false path.
- True path sets r1=0 (HighFPS On) at `0x0197B198` and tail-branches to `SetHighFPSSetting` at `0x0197B1CC`.
- False path sets r1=1 (HighFPS Off) at `0x0197B1C0` and reaches the same tail branch.

So OnQualityChange re-applies the current IsHighFramerate choice: true -> On=0 -> 60; false -> Off=1 -> 30. It is a quality-change event handler, not proven to run unconditionally during first startup. If it does run after UI selection, it reinforces the intended setting rather than always forcing Off.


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


## Match runtime packaging repair — 2026-12-31

### Device feedback and preserved FPS item
- User reports run #33 feels smooth / approximately 60 FPS on Xiaomi Pad 6.
- HighFPS three-key write remains unchanged.
- High FPS and Shadow settings toggles remain hidden. This is an open investigation: the effective PlayerPrefs key read by the game is still unproven, and whether the settings visibility gate can be unhidden remains unresolved. Do not change the preference probe or graphics/UI gates during match-data packaging work.

### Why run #33 lacked match data
- The build step in `.github/workflows/build-139.yml` generated only `replies_data.py` and passed that one generated data module to `docs/server/build_139.py`.
- The transplant script wrote only `alpha_srv.py`, `replies_data.py`, and `guest_accounts.py` into `assets/chaquopy/app.imy`.
- Separate extraction workflows generated data in temporary CI workspaces, but the main APK build did not run those extractors or consume their outputs. The mode-capture workflow's artifact also did not supply the exact module names imported by the server; the TCP schedule workflow uploaded only a summary.
- Consequently, the embedded server could not import `mode_streams_data`, `udp_capture_data`, or `mode_tcp_schedule_data`. In addition, the optional `mode_routing` and `matchmaking_protocol` helpers were not transplanted, disabling those runtime helpers.

### Packaging fix committed; CI verification pending
- `docs/server/build_139.py` now accepts and embeds the five runtime modules in the Chaquopy app archive:
  - `mode_streams_data.py`
  - `udp_capture_data.py`
  - `mode_tcp_schedule_data.py`
  - `mode_routing.py`
  - `matchmaking_protocol.py`
- The main build workflow now downloads the Research `PCAPdroid.zip`, generates the mode-indexed UDP module, legacy UDP capture module, and per-mode TCP schedules, validates the schedules, then passes all five modules into the APK transplant.
- Added `tools/verify_139_apk_runtime_modules.py`. It opens the built APK, lists the embedded app.imy files, imports the embedded server and modules from that exact archive, and asserts all three mode IDs (1, 15, 101) loaded for TCP schedules and mode-indexed UDP streams, with routing helpers available.
- Build workflow commit: `08591655350e956c9d0fec7bacf51d39d8a3df89`.
- Earlier implementation commits: `d92e83bb7ce92933259bd0520c6aa094f8986cb6`, `213acbdfc7d5d30b11639a774599324719d61619`, `7cab52a6aa5fdb238866693dccfe45c2e48bafc3`, `a89e3683635386818adb399a239b500c196ee3f2`.
- No install candidate is approved yet. Wait for the build run and require the APK-inspection/import verification step to pass before asking the user to install.
- Exact next action: inspect the build triggered by commit `08591655350e956c9d0fec7bacf51d39d8a3df89`; review its prep, transplant verification, signing, and artifact steps. If successful, report the run number, artifact name, exact embedded Python file list, and runtime import assertions. If failed, inspect logs and fix only the concrete packaging failure.


### Latest build poll — run #39 (2026-12-31)
- Run ID: `52865056962`; source commit: `5bfe738d5124d49c6ebeb59b6836225b1602a2ef`.
- Status at checkpoint: in progress. Tool install and download of the Barbosa base + Chaquopy hybrid completed; manifest rebuild is still running. Data extraction, APK transplant verification, signing and artifact upload have not yet run.
- Follow-up correction: the Research PCAPdroid release download in the prep step now receives `GH_TOKEN: ${{ github.token }}`. The workflow path filter also includes the APK verifier and the two static mode-routing dependencies.
- Artifact name expected from the workflow naming rule is `Barbosa139-srv-39`, but it does not exist yet and must not be represented as available until the run uploads it.
- Do not install run #33 or any candidate until run #39 passes the `Verify` step and the output confirms the embedded file list plus successful import of `alpha_srv`.


## Run #39 approved + Zombie PvE slice 1 contract — 2026-12-31

### Run #39 installation decision (supersedes the earlier hold)

User accepted the per-file-size gap as non-blocking because the embedded-archive import test is the decisive runtime packaging evidence. Run #39 is **cleared for installation**; do not create or trigger another APK build for this decision.

- Workflow run: #39 / ID `52865056962`
- Source commit: `5bfe738d5124d49c6ebeb59b6836225b1602a2ef`
- Workflow conclusion: success. Build, embedded-module verifier, signing, artifact upload and release publish succeeded. A later status-publishing push was rejected non-fast-forward but was continue-on-error and did not invalidate the candidate.
- Artifact: `Barbosa139-srv-39`, artifact ID `18288577673`
- APK release asset: `Barbosa139-srv.apk`
- APK SHA-256: `90a8d4fd0e45054c9cc01dfc7dd996cb100ff0c5f899a29d329cacbbc51b776b`
- Embedded `app.imy` filenames verified: `alpha_srv.py`, `guest_accounts.py`, `matchmaking_protocol.py`, `mode_routing.py`, `mode_streams_data.py`, `mode_tcp_schedule_data.py`, `replies_data.py`, `udp_capture_data.py`.
- Exact verifier output:
  - `Embedded alpha_srv import: OK`
  - `MODE_TCP_SCHEDULES_IMPORT_ERROR: None`
  - `Loaded TCP schedule modes: 1, 15, 101`
  - `Loaded mode-indexed UDP stream modes: 1, 15, 101`
  - `Mode routing and matchmaking protocol imports: OK`
- Individual embedded file sizes were not printed. This is accepted as non-blocking; no new build is needed. Installation is now user-authorized.

### Slice 1 — Revolta Mortal / Zombie PvE / Normal

**Definition of done:** From the 1.39 main menu, selecting mode 101 (Revolta Mortal) on Normal starts a locally authoritative, playable PvE match in about 3 seconds, creates the user's own character with the saved profile appearance, runs killable zombie waves, spawns a final boss, resolves either victory or defeat, shows the 1.39 results screen, and returns to the lobby. The route is direct PvE, not the PvP waiting-island/battle replay.

#### Server state model (Smokey 2022 lifecycle principles, expressed in 1.39 terms)

Use a per-match authoritative state record, keyed by a generated local match ID and bound to the local guest profile:
- `phase`: `queued -> starting -> active -> boss -> won|lost -> results -> lobby`
- `mode`: 101; `map_id=6`; `match_mode=1`; `difficulty=normal`
- `player`: saved UID/open ID, nickname, avatar ID, saved-character/appearance string, equipped loadout snapshot, current/max health, alive flag, owned network identity/controller
- `wave_index`, wave definitions/spawn queue, live enemy IDs, per-enemy type/position/current-max HP/alive state
- `boss_spawned`, boss identity/type/current-max HP/alive state
- `terminal_reason`: `boss_defeated` or `player_health_zero`; set once
- `result_sent` and `settled`: idempotency guards so duplicate damage/death/end messages cannot award or settle twice.

Borrow from Smokey's match logic the authoritative room/match lifecycle, roster/entity bookkeeping, health/alive transitions, phase gates, one-time terminal settlement and result persistence. Smokey 2022 is a **state-rule reference only**: its 1.70 packet IDs, framing, serializers, entity IDs, assets and native match-server are not to be copied into the 1.39 runtime. The recovered Smokey bot source map establishes spawn/step/combat/retirement and result-settlement areas, but is not proof of a ready-made Zombie boss implementation.

#### Checkable slice requirements

| Gate | Server state change required | Client-facing 1.39 message/result expected | Pass condition |
|---|---|---|---|
| Match starts in ~3 seconds | On accepted mode-101 request, create a fresh match record, set `phase=starting`, bind the client/profile and transition to `active`. | Captured 1.39 TCP cmd=3 ACK/status sequence followed by the captured MatchmakingSussNtf envelope, with metadata `map_id=6, game_mode=101, match_mode=1`, local UDP endpoint and valid 16-byte match secret; then the captured direct-PvE UDP welcome/stream handshake. | Stopwatch from the client's accepted match request to the client entering the PvE scene is <= about 3,000 ms. Preserve the 1.39 envelope/field layout; shorten captured wait timing only after proving the client accepts the status sequence. Current captured mode-101 notification delay is about 73,045 ms, so the current replay schedule does **not** meet this gate. |
| Own character spawns with saved look | Load the durable local profile snapshot; allocate a unique netId and playerControllerId; create one player entity owned by this client; retain avatar ID, nickname, saved-character string and equipment snapshot. | 1.39 Unity HLAPI ObjectSpawn system message ID 3 with netId/assetId/position/payload/rotation; Owner system message ID 4 with packed netId then packed playerControllerId; SpawnFinished ID 12 when the spawn batch is complete. The ownership chain must reach SetLocalPlayer -> InternalAddPlayer -> PlayerSetup.OnStartLocalPlayer. Accept the client's PlayerSetup CmdCreateChar (saved-character string + avatar ID) and return the matching RpcCreateChar. | Device trace proves the local identity is owned, OnStartLocalPlayer and UMAFinished complete, camera follows the local avatar, and visible appearance matches the saved profile/loadout. A captured remote-player replay is not a pass. |
| Zombie waves spawn and are killable | Maintain wave index and spawn queue; create each enemy with unique identity, position, health and alive state; process client hit/damage requests authoritatively; decrement enemy HP; mark dead once HP reaches zero; advance only when the current wave has no living enemies or pending spawns. | Use the actual 1.39 mode-101 `zbi.pcap` direct-PvE UDP message families and their 1.39 deserializers/handlers for enemy creation, state/position, damage and death. Client must receive spawn/state updates and the corresponding death/kill notification so the enemy appears, reacts and can be eliminated. | At least one full configured normal-difficulty wave can be spawned and every enemy can be damaged/killed; server and client alive counts agree; next wave begins only after the previous wave is cleared. |
| Boss appears at the end | After the final normal wave is cleared, set `phase=boss`, `boss_spawned=true`; create a distinct boss entity with its own netId, HP and alive state. | The matching 1.39 captured/decoded PvE entity-spawn and state-update message family; the client must render the boss as a distinct target with a health/state representation. | Boss appears only after all normal waves are cleared, is targetable and its health changes when hit. |
| Win: boss defeated | On authoritative boss HP <= 0, mark boss dead, set `phase=won`, `terminal_reason=boss_defeated`; freeze further combat mutations and settle exactly once. | 1.39 match-end/result message handled by the client's `RobotClient_GameBase.OnMsgMatchEnd`-family equivalent / verified production handler, with a victory result payload; then the client's normal results-to-lobby transition. | Victory results appear, no later damage changes the settled result, and continuing from results returns to the lobby. |
| Lose: player health reaches 0 | On authoritative player HP <= 0, mark player dead, set `phase=lost`, `terminal_reason=player_health_zero`; freeze combat and settle exactly once. | 1.39 player-death notification handled by the client's `OnMsgPlayerDead`-family equivalent, followed by the same match-end/result envelope with defeat outcome; then results-to-lobby transition. | Defeat results appear, no further player actions alter the terminal state, and continuing from results returns to the lobby. |

#### Wire-evidence boundary — do not invent packets

Already verified 1.39 facts:
- Mode 101 is `Revolta Mortal`; route metadata is `(map_id=6, game_mode=101, match_mode=1)`.
- Mode 101 uses a direct-PvE UDP stream from `zbi.pcap`, not PvP waiting-island then battle streams.
- The captured TCP schedule contains 1 ACK, 30 status frames and 1 success notification; the captured success notification currently arrives at about 73,045 ms.
- The 1.39 server cmd=3 notification parser verifies nested metadata fields 6/7/8, endpoint, opaque token and 16-byte secret.
- Unity ObjectSpawn(3), Owner(4) and SpawnFinished(12) are system-message IDs; ObjectSpawn and Owner field layouts are mapped. Owner body is packedUInt32(netId), packedUInt32(playerControllerId).
- PlayerSetup's local character creation is a CmdCreateChar -> RpcCreateChar round-trip carrying saved-character string and avatar ID.
- 1.39 exposes `OnMsgPlayerDead`, `OnMsgBattleStart` and `OnMsgMatchEnd` methods, but the production RUDP registration IDs, all PvE wave/boss/damage message IDs and the exact result serializer/field tags are not yet established.

Therefore the table specifies the required client message families and outcomes, not fabricated bytes. Before implementing the wave/boss/result senders, map each message family from the 1.39 capture and exact client serializers/deserializers; distinguish custom RUDP command IDs from Unity HLAPI system IDs. The existing mode-101 direct stream is capture evidence, not yet a dynamic authoritative wave simulation.

#### Validation gates before calling Slice 1 complete

1. Unit tests for every state transition, normal difficulty wave order, damage/HP boundaries, boss gating, both terminal outcomes and duplicate-message/idempotency behavior.
2. Golden-wire tests generated from 1.39 capture/serializer evidence for match-start, spawn/owner, PvE enemy state/damage/death and result messages. No 1.70 bytes.
3. Integration test proving the server starts mode 101 and all state changes emit the mapped client messages in order.
4. Device acceptance on run #39: match starts within about 3 seconds; saved-look local player is controllable and camera-owned; zombies spawn and die from attacks; boss appears after final wave; separately test boss-kill victory and player-health-zero defeat; both show results and return to lobby; no PC/external service required.
5. Only after these gates pass is Zombie PvE Slice 1 complete. No new APK build until the slice implementation reaches its agreed finish line and its PC/wire checks pass.

### Open mode and feature backlog (not implemented / not accepted)

| Backlog item | Status | Notes |
|---|---|---|
| Full original 1.39 mode inventory | OPEN | Reconcile all original menu/opening-info entries and route each through verified 1.39 metadata; do not infer hidden modes. |
| Classic BR / mode 1 | OPEN | Captured route exists; local owned player, bots, match lifecycle, death/placement/results and return to lobby remain incomplete. |
| Zombie PvE / Revolta Mortal / mode 101 beyond Slice 1 | OPEN | Slice 1 is the first target; further difficulties, full progression and replayability remain later work. |
| Ranked BR | OPEN | No separate Ranked entry is established in the retained 1.39 opening-info capture; determine whether it is a Classic sub-selection or separate route before implementing. |
| Clash Squad / Contra Squad / mode 15 | OPEN | Captured route exists; local player spawn/camera, teams, rounds, bots, round settlement and results remain incomplete. |
| Big Head | OPEN | Original 1.39 availability, mode metadata, client handlers and capture evidence must be verified before implementation. |
| Custom Rooms | OPEN — LATER | Defer until the normal match lifecycle and mode routes are stable; later adapt Smokey room lifecycle rules to 1.39 messages. |
| Other original 1.39 modes/events | OPEN | Inventory from 1.39 UI/opening-info/captures first; no speculative menu buttons or guessed IDs. |

### Immediate next technical work (no APK build)

1. User may install the already-approved run #39 APK and report mode-101 behavior/logcat/server log. Do not trigger another build.
2. Map the 1.39 `zbi.pcap` direct-PvE command inventory to client message registrations and serializers/deserializers; identify enemy spawn, movement/state, damage, death, wave and boss/result families.
3. Recover the production PlayerJoin/ownership path and exact PlayerSetup Cmd/Rpc hash/transport so the local saved-look avatar is created, not replayed.
4. Design the server-side match state and unit-test the Slice 1 lifecycle without changing APK packaging.
5. Reduce mode-101 match-start delay to <=3 seconds only after validating the 1.39 client accepts the compressed captured ACK/status sequence.
6. Implement and test dynamic wave/boss/damage/result messages only after their exact 1.39 wire contracts are proven.
7. Keep HighFPS three-key write unchanged; High FPS and Shadow toggles remain separate open items.


## 2026-12-31 — Correction: Smokey is not a Zombie PvE reference

This correction supersedes the earlier Slice 1 wording that attributed general authoritative match-state/lifecycle rules to Smokey 2022 for Revolta Mortal.

- Smokey has no Zombie PvE / Revolta Mortal mode and no boss implementation. Its bot logic is relevant only to its BR and Clash Squad contexts. It must not be used to infer Zombie wave, enemy, boss, damage, death, or PvE settlement rules.
- Training is Smokey-only and is excluded from the original 1.39 feature scope.
- For 1.39 Revolta Mortal (mode 101), use the direct PvE `zbi.pcap` capture as evidence for the actual message sequence, direction, cadence and timing. Recorded capture inventory: 38,030 packets over approximately 913 seconds. Numeric command IDs remain semantically unmapped until correlated with 1.39 registrations and serializers.
- Use the original 1.39 client classes—including `PVEAISpawnPoint` and `AISpawnInfo`—to recover the PvE spawn/state data model and its actual method/field behavior. Follow references, callers, serializers/deserializers and state transitions in the 1.39 build. Class names alone do not prove a complete runtime lifecycle.
- The quoted correction did not include the class addresses. Do not invent RVAs: resolve and record the exact 1.39 addresses, fields, methods and cross-references from the generated metadata/disassembly before relying on them.
- The Slice 1 state machine and acceptance checklist remain a proposed implementation contract only. Their PvE semantics must now be justified by 1.39 evidence, not Smokey. Keep the wire contract grounded in 1.39 capture/client code; do not copy Smokey/1.70 packets or Training behavior.

### Revised next research order

1. Resolve `PVEAISpawnPoint` and `AISpawnInfo` in the exact 1.39 metadata; record TypeDef/field/method identities and method RVAs.
2. Trace their constructors, spawn selection, AI creation, update/state, health/damage/death and wave/boss callers. Separate directly observed behavior from inferred design.
3. Correlate each relevant 1.39 method/serializer with `zbi.pcap` command IDs and packet timing. Decode only where the client code or capture supports the mapping.
4. Establish whether the capture contains normal-wave, boss, player-death and result sequences; identify gaps explicitly rather than filling them from Smokey.
5. Revise the Slice 1 state machine only after the 1.39 PvE lifecycle is evidenced. No APK build is authorized by this correction.

### Run #39 device feedback

The user reports that run #39 was tested and confirmed. The exact on-device actions, screens and pass/fail observations have not yet been specified in this checkpoint; do not infer that Zombie PvE gameplay or Slice 1 passed from the word “confirmed” alone.


## 2026-12-31 — Run #39 confirmed install/startup; PvE weapon route investigation

User clarified the run #39 result: install and embedded server startup only. The three “unavailable” log lines are gone; TCP schedules and UDP streams load for modes 1, 15 and 101. The user has NOT entered Revolta Mortal and has NOT tested gameplay. The only PvE interaction was tapping the Zombie menu's weapon option.

That tap caused two observed `POST /ChoosePVEPrimaryWeapon` calls. The server returned `UNKNOWN` / empty replies for both. The checked `docs/server/srv_139.py` has no handler/string for this route. This confirms an unhandled HTTP route, not the request schema or the correct response.

Exact request fields/types, success reply fields/types, matching zbi.pcap event, and the next outbound PvE request after successful selection are all **UNRESOLVED**. They must be traced from exact 1.39 request/response DTO metadata, caller/serializer and callback, then correlated with capture order. Do not guess field tags, response bytes, or next request. No APK build.

Detailed confirmed-vs-unresolved ledger and next evidence steps: `PVE_WEAPON_SELECTION_INVESTIGATION.md`. Scope remains Slice 1 only: Revolta Mortal (mode 101), Normal. Smokey remains excluded as a PvE reference.


## 2026-12-31 — Separate LDPlayer graphics whitelist finding

User reports the same 1.39 build in LDPlayer 64-bit shows High FPS, Shadow and Brightness rows. High FPS visibility confirms the selected row has bShowHighFramerateUI=true. Shadow visibility can come from either an existing ShowShadow PlayerPrefs key or the row's bEnableRTShadow flag. Brightness is not in the DevSpecWhitelistData schema and needs a separate UI-gate trace. Nothing here proves a Pad 6 match.

Run #44 artifact `139-feature-method-decompilation` (ID 18253196056; SHA-256 `2e8231c3ef404573e1ad9ff439d86d332bdebae57a108692f7e05631a5d54112`) confirms the four matcher inputs:
- device model: `SystemInfo.deviceModel`, RVA 0x02314950
- CPU: `SystemInfo.processorType`, RVA 0x02313E98
- GPU: `SystemInfo.graphicsDeviceName`, RVA 0x02314168
- RAM: `SystemInfo.systemMemorySize`, RVA 0x02314048

`SetupSortPriority` (0x01E4BD18) receives exactly those four values. CPU/GPU populated row values are optional case-insensitive equality constraints; a mismatch resets row priority to zero. A configured RAM range changes priority when the current memory value is inside its bounds. Device model participates in the weighted `GetStringCompDistance` comparison; the exact distance routine is now queued as an analysis target. The exact LDPlayer runtime values and winning row are not in evidence, so we cannot attribute the match to one specific field. Keep this separate from weapon selection. See `LDPLAYER_WHITELIST_MATCH_INVESTIGATION.md`.

## 2026-12-31 — Zombie PvE weapon DTO recovery

Run #44 metadata also recovered TypeDefIndex 5233 `CSChoosePVEPrimaryWeaponReq`: `primary_weapon_id` is UInt32 and `group_id` is UInt64. Caller `UIModelPVE.ChoosePVEPrimaryWeapon` is at RVA 0x01564AC0; response callback is at 0x01565B5C. Numeric ProtoMember tags, concrete response DTO, callback success branch, and next request remain open. Analysis targets were added in commits 657809e5 and 9440d6a9; no new analysis run or APK build is claimed. See `PVE_WEAPON_SELECTION_INVESTIGATION.md`.


## 2026-12-31 — Weapon menu clarification and evidence correction

Slice 1 weapon menu is **main weapon only**: three slots total, with fixed bat melee and USP sidearm; MP5 is the default main weapon and other owned main weapons can be selected from Special or Character tabs. Round one starts with the player in a graveyard on the dedicated PvE map. Do not implement a four-selectable-slot system.

Re-audited the actual run #44 artifact (ID 18253196056). It confirms the DTO fields/types and method addresses but does not include the weapon method or ProtoMember generator machine-code bodies. Thus numeric protobuf tags remain unresolved; earlier generator addresses are not the tag values. `ChoosePVEPrimaryWeapon` callback metadata takes `HttpErrorCode` plus generic `Object res`; the concrete response DTO and whether generic success is enough remain unresolved pending callback disassembly.

Account evidence: `CSGetBackpackRes` exposes `selected_items` and `items`; `SelectedItems` includes `pve_primary_weapon_skin`; `CSSharedAvatarData` includes `pvePrimaryWeapon`; UIModelPVE exposes `PrimaryWeapon`, `AvatarDefaultWeapon`, `CurrentAvatarDefaultWeapon`, `AllPVEWeapons`, and `WeaponIsUnlock`. This supports an inference that weapon choices/current default are backed by account/shared-avatar state, but the exact MP5 ID, selected field flow, and `group_id` meaning remain unproven.

See `PVE_WEAPON_SELECTION_INVESTIGATION.md` for the full evidence classification. Next analysis: exact caller/callback + ProtoMember generator disassembly, then trace the Special/Character tab callsites. No build.


## Priority order (2026-12-31)
Make Zombie PvE playable first (Slice 1: Revolta Mortal / Normal). FPS toggle/graphics settings work comes after the PvE slice is playable and validated. Do not start the FPS-toggle implementation ahead of Zombie PvE. Weapon-trace work in this checkpoint remains analysis-only; no APK build.


## 2026-12-31 — Run #181 weapon-menu request capture (analysis only)

- Run #181 (ID `52883019411`) completed successfully; artifact `legendary-barbosa-139-match-replay-candidate` (ID `18295138586`), GitHub artifact digest `sha256:0d9af5ffb5a9cc4590c3cce716992dd6e89ea3b1035089baa14cf3447b165aa0`.
- User reports that on Xiaomi Pad 6, tapping MP5 in the pre-match Zombie PvE weapon menu emits `POST /ChoosePVEPrimaryWeapon` with body `08 c2 ff c4 b0 03`.
- Protobuf decode: field 1 / varint = `907100098` (`0x36113FC2`); no field 2 or other field is present.
- **CONFIRMED:** field 1 maps to `CSChoosePVEPrimaryWeaponReq.primary_weapon_id: UInt32` from exact 1.39 TypeDefIndex 5233 metadata. **Device-action correlation:** user reports the value was emitted on MP5 tap. An independent static weapon-catalogue row mapping the ID to MP5 is still not recovered.
- **CONFIRMED:** `group_id: UInt64` is absent in this request. **UNRESOLVED:** this does not prove default-character semantics or that group_id is an avatar ID.
- **UNRESOLVED:** callback response DTO/fields/success branch; do not guess a reply. `WeaponIsUnlock` exact account field is also unresolved. User reports backpack `local_items=0`, `clothes=4`, Adam only, and Eve must be unlocked before MP5 is accepted; these observations do not identify the exact unlock field.
- Full evidence ledger and next analysis tasks: `PVE_WEAPON_SELECTION_INVESTIGATION.md` (commit `5ffd8940273e83490cdd10a9c45205eaf6677ba9`).
- No APK build was started by this investigation. Continue analysis only; Zombie PvE Slice 1 remains ahead of FPS settings.

## 2026-12-31 — Backpack reply provenance and unlock trace queued

**Repository capture audit:** `docs/server/replies.json` contains one GetBackpack response entry: `POST /GetBackpack`, with declared body length **43,251 bytes**. There is no `GET /GetBackpack` entry in that file. This is important because the user described a captured GET reply while the checked-in 43,251-byte fixture is labelled POST; do not silently treat them as the same transaction or method. The local server's `POST /GetBackpack` response observation (`local_items=0`) is separate from the captured fixture and does not establish what the client-side unlock check consumes.

The 43,251-byte fixture was decoded structurally: top-level fields 1 and 2 are present, followed by **1,773 repeated field-3 nested records**. The nested record's numeric ProtoMember tags have not yet been fully verified, so no item ID is being labelled Eve and no ownership flag is being guessed from provisional field numbers.

**Exact 1.39 method metadata:** `UIModelPVE.WeaponIsUnlock(UInt32)` is at RVA `0x01565480–0x01565614`. Related methods and the data path were added to the focused Ghidra target set, including `UIModelPVE.PrimaryWeapon` (`0x01564908`), `AvatarDefaultWeapon` (`0x01564D4C`), `CurrentAvatarDefaultWeapon` (`0x01564EDC`), `AllPVEWeapons` (`0x01564FE8`), `AvatarAssociatedWithDefaultWeapon` (`0x01565614`), `CSSharedAvatarDataManager.FindAvatarDataByPVEWeapon` (`0x01E44248`), `UIModelInventory.RequestBackpack` (`0x01105D8C`), `UIModelInventory.UpdateBackPackInfo(CSGetBackpackRes, Boolean)` (`0x011087E4`), and avatar-backpack dictionary processing.

**Analysis-only workflow:** Run **#60**, ID `52896762622`, was triggered by target-list commit `20e0069cd284c2c5a5a189bafd9a4119774ef20e`. At this checkpoint the workflow has successfully installed Ghidra/PyGhidra, built Il2CppInspector, and downloaded the exact 1.39 native library + metadata; metadata generation is still in progress. It is not an APK build. Await its decompilation output before answering whether `WeaponIsUnlock` reads `CSGetBackpackRes.items`, `selected_items`, or a different avatar ownership structure.

**Current answer status:** Which HTTP method the client actually uses for the unlock source, Eve's exact item ID, and the owned marker are still **UNRESOLVED**. The 43,251-byte checked-in fixture is a POST response, not a GET response. No build started.


## 2026-12-31 — Run #60 retry status
Run #60 attempt 2 completed as failed: metadata generation was cancelled by a runner shutdown signal; later disassembly and artifact upload steps were skipped. No method-body evidence was generated. Eve item ID, ownership field, and the response consumed by `WeaponIsUnlock` remain unresolved. Continue with a more reliable/split static-analysis workflow; no APK build.


## 2026-12-31 — Captured backpack diagnostic probe
POST `/GetBackpack` temporarily serves the captured 43,251-byte backpack response (the GET lookup falls back to the captured path entry) and logs `DIAGNOSTIC GetBackpack captured-inventory route ACTIVE`. Regression test updated to require byte-for-byte equality; workflow #571 passed. Candidate build #183 / ID `52903648227` passed protocol tests and remains in progress during the integrated Barbosa build download. No artifact/hash yet. Pad 6 test after artifact: Zombie PvE weapon selection → tap MP5 → note whether Eve message disappears. Diagnostic only; no other gameplay logic changed.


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

- Current branch HEAD verified as `980e53c82f74343bfed77f66932ab33018cfa702`; run #214 (`52922209098`) succeeded, artifact `18312870227`.
- Command-101 registration site is confirmed (`0x00AD8D78`, delegate creation `0x00AD8D4C`, parent method `0x00AD886C`), but handler method pointer is still unresolved at metadata/GOT table `0x02D567FC`; message type and ID-storage instruction remain unknown.
- Local-owner method remains `yTXBUny_u0082nl_A_f` at `0x00E68808`, which calls `Player_IsLocalPlayer_1` at `0x00E6892C`; on the matching path it stores the created Player at `yTXBUny.clPeVU_ + 0x10` (`0x00E68DCC`) and sets FollowCamera target at `0x00E68E54`. Identity test uses client/game identity and 64-bit local account ID fallback.
- Camera manager candidate `yTXBUny_LzK__oY` at `0x00E57914` calls `CameraControllerManager_ChangeCamera` at `0x00E58424` and `0x00E586FC`; second call's `r3` comes from `[sl,#0x0C]` at `0x00E586E8`. It is not yet proven to be the local Player; earlier `CurrentLocalPlayer()` call at `0x00E57A50` has not been data-flow linked to this argument.
- `Player_CreatePlayer_1` at `0x01002B6C` is called from `0x00E68C8C` and `0x00E68D28`; its `Player_IsLocalPlayer` call at `0x010031FC` is a predicate, not proof it owns the assignment.
- Next: resolve command-101 handler pointer/message/ID store and trace the ChangeCamera argument. No build, patch, J7 dump, or Pad 6 test.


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


## 2026-12-31 — Zombie PvE Step 1: accelerated match-start candidate

### Captured wait and message order — confirmed

The paired Zombie PvE capture `zbi.pcap` shows the client match-start request followed by:
1. Server cmd=3 ACK at +347 ms (1 frame).
2. Nine cmd=8 status/queue responses between +4.026 s and +68.033 s.
3. Server cmd=3 MatchmakingSussNtf at +73.045 s (775 bytes).
4. Further cmd=8 status frames after the notification.

There are 30 cmd=8 status frames in the complete retained schedule, plus one ACK and one MatchmakingSussNtf: 32 frames total. The observed server response sequence is confirmed. The interpretation that the client is waiting for matchmaking success while receiving repeated status replies is inferred from that sequence; the capture alone does not expose the client's internal wait-state implementation.

### Candidate change — complete, awaiting Pad 6 test

- `tools/extract_139_tcp_schedule.py` now scales only Zombie PvE's pre-notification timeline so MatchmakingSussNtf is sent at +3000 ms after the match-start request.
- No captured frame is removed, rewritten, or reordered by the timing transform. The original post-notification inter-frame deltas are preserved.
- New Zombie PvE pre-notification timing: ACK +14 ms; nine status frames +165, +491, +821, +1154, +1478, +1806, +2134, +2463, +2794 ms; MatchmakingSussNtf +3000 ms.
- First status after MatchmakingSussNtf remains +5921 ms, retaining its original 2921 ms relative delay.
- The schedule validator now expects the 3-second Zombie PvE notification and checks retained counts/order.

### CI/build evidence

- Source change commit: `85bd66b511aa683db5c32b07d473811263cd79dc`.
- Validator commit: `5b71e43876f92ddb46d317c93bef5cac3e08f47c`.
- Schedule extraction run #17 / ID `52933510580`: PASS; artifact `139-mode-tcp-schedule-summary`, ID `18315773292`.
- APK build run #46 / ID `52933510596`: PASS; artifact `Barbosa139-srv-46`, ID `18317071053`; 714,454,034 bytes; SHA-256 `ed9da70e66a28211a22d7c75b958bbdc511bf594cd8f9d9adef3717840646695`.
- Build validation, server/runtime transplant, signing and artifact upload succeeded. No Android runtime test has been performed for this candidate.

### Strict next action

Install and test the run #46 candidate on Xiaomi Pad 6, select Zombie PvE, and measure whether MatchmakingSussNtf arrives and the client advances within approximately 3 seconds. Record the actual screen transition, logcat and server timestamps. Do not investigate spawn, PlayerJoin identity, or camera until this Step 1 test result is known.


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


## Direct-PvE identity scope audit — 2027-01-01

Reconciled pre-audit branch HEAD: `35b935b6904bc37991f8b9a69c00620e45feeee8`. The command-101 identity report was present on that head and contained all three known values: command-101 payload offset 0, captured UID 10980858 (`fa8da70000000000`), and local UID 897059078 (`0609783500000000`).

Full direct-PvE stream audit:
- 38,030 packets decrypted with the captured match secret; zero identity-audit decode errors.
- Exact leading 8-byte captured UID match count: command 101 = 1; total = 1.
- Additional all-offset scan: command 101 = 1 at offset 0; total = 1. No other packet contains the same 8-byte UID sequence anywhere.
- Run #34 / ID `53039232740`, success, commit `bd4f20802339077423102e682db89aec5e0e13ba`, artifact ID `18358954120`, SHA-256 `81771b270ecf28c090e7ff19a05cb06814130f48271a66b73d8d816e4c6363b7`.
- Run #35 / ID `53039378036`, success, commit `55d9125a69c6480a31105b970e298c4ec67f231a`, artifact ID `18359698017`, SHA-256 `3e8e72a0bbe200ed28071ffe771f0b4ad9886d47bca97905a31c56cdbc473e35`.

Conclusion:
- The only packet carrying the captured 64-bit account UID is the command-101 PlayerJoin candidate.
- Movement/state-update packets do not contain that same 64-bit UID byte sequence, even at nonzero offsets. Their compact player/entity ID or implicit association is still unknown.
- Command 101's PlayerJoin semantics are supported by its registration enum and nested ulong DTO field, but exact delegate/DTO handler pairing remains inferred.
- Do not broaden the account-UID rewrite to movement packets. Candidate scope remains command 101 only, pending exact handler/serializer and CRC/TEA framing confirmation.

No rewrite, injection, build, or device test. Step 1 timing remains +3000 ms. See `docs/research/139-command101-identity-check.md`. Next: resolve the command-101 handler/serializer binding and identify the player/entity reference used by movement-state messages.


## Command-101 delegate + compact player ID resolved — 2027-01-01

Correction to earlier handoff: command 101 is **not** `EfBQTtW` / `UekDT_u_Oku0081dGRK`; that is command 182. Actual command-101 handler is `UekDT_u_u0080qUe_u0081m` at `0x00AD35C4`, DTO `i_u0080u0080tuP`.

Static evidence:
- Registration routine `UekDT_u_oZhEIs_` `0x00AD886C`; command-101 registration `0x00AD8D78`; delegate creation `0x00AD8D4C`; handler MethodInfo pointer `0x02E005F8` maps to the actual handler.
- Serializers: `i_u0080u0080tuP_UnSerialize` `0x022537A0`; nested `x_ya_u0080F_UnSerialize` `0x021CEFD8`.
- Handler reads UID low/high from nested +0x08/+0x0C at `0x00AD36FC/0x00AD3700`, QWi from +0x10 at `0x00AD3708`; calls player-creation path `0x00E68808` at `0x00AD3764`; calls `Player_IsLocalPlayer_1` `0x008E6AAC` at `0x00AD37C8`.
- `Player_IsLocalPlayer` `0x008D5020` loads UID from Player +0x38/+0x3C and QWi from +0x40. `Player_IsLocalPlayer_1` first compares QWi with match-local QWi, then compares UID with `GameFacade_GetLocalPlayerUserID` `0x015F5FD4`; either match returns true.

Compact ID = **16777217 / 0x01000001**:
- Command101 carries it in join profile and passes it to player creation.
- Command107 handler `UekDT_u__pp_WZU` `0x00AE4BFC` calls `yTXBUny_LzK__oY` `0x00E57914`, which reads QWi from `yqE_RGM+0x08`, looks up the Player with `yTXBUny_r_zu007FmBi` `0x00E1155C`, then registers it through `yTXBUny_PJJPuBJ` `0x00E58E7C`. Match data reuses/registers the ID; it does not mint a different one.
- Command143 handler `UekDT_u_XSkcG_u0080` `0x00AEAD8C` takes `_xwY_h`; reads QWi from message +0x08 at `0x00AEAE38`, then looks up Player via `0x00E1155C` from `0x00AEAE78` before state dispatch.
- Full capture counts: command101 1/1; command107 22/22; command143 9/9 all use QWi 16777217. No other QWi in those groups.

Runs/artifacts:
- #37 ID `53076235357`, artifact `18376326178`, ZIP SHA-256 `1a34e9038a5c7e2b5f20a021fb53febddeaaa6c0b839cac46458adabab688d85` — full compact-ID counts.
- #226 ID `53076067702`, artifact `18376431358`, ZIP SHA-256 `f0192166ea1e2748e56567fe67929c8d294fc87f6de11aaa148243e56fc290f8` — handler/serializer/player lookup disassembly.
- #38 ID `53076543837`, artifact `18375918249`, ZIP SHA-256 `0e2e82fc52203fd97e253f2853cba134d61129c653e264320b2e253868d40ebc` — dry-run candidate validation.

Candidate (offline only): rewrite command101 payload [0:8] from UID 10980858 (`fa8da70000000000`) to local UID 897059078 (`0609783500000000`); preserve QWi `0x01000001` and every other byte. One packet only: seq3/order2, +352ms; plaintext555/cipher568/wire580 unchanged; CRC7 69 -> 87. TEA decrypt-after-encrypt, CRC7 and lengths validated. Original packet SHA `b3cfe9e1b34a8a976457c77f367f6bc77d0d53104441a17cdcdaef20fe6dabaa`; candidate packet SHA `560eb8036dbc385f8293194d6abad07732de618193d4df52fffc8db2d5aaad98`. Command107 22 and command143 movement 9; **movement rewrites = 0**.

No server source change, packet injection, APK build, or device test. Step 1 remains exactly +3000 ms. Detailed report: `docs/research/139-command101-identity-check.md`.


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


## 2027-01-01 — Device result and profile-candidate checkpoint

Build #54 is now device-confirmed: session UID 875943804 matched command-101 ownership, the character spawned, camera followed the player, and touch controls responded. The remaining issue is replay, not local ownership. User observed NeymarBBJr/Hayato, default-looking clothes plus vest, MP5/bat/USP, automatic shots/kills/magazine changes while standing still, and eventual return to the main screen. The cause of match termination is not yet proven.

Build #55 implements a one-packet command-101 profile rewrite using the saved local profile:
- Saved nickname replaces captured NeymarBBJr.
- Saved avatar ID replaces captured Hayato; local default fallback is 102000004 (Adam).
- Saved equipment.clothes_ids replaces captured clothes; default local selection is [0, 0, 0, 0].
- Skin color stays 5; captured avatar-skill IDs remain unchanged because no local skill-selection field is currently persisted.
- Session UID remains dynamic from MajorLogin; QWi 16777217 unchanged; commands 107/143 byte-identical; Step 1 remains exactly +3000 ms.

Build #55 source commit 3bacc9c225bcb5566bf535fe4040fce58edb26f4.
- Test #592: PASS.
- Full APK Build #55: PASS.
- Dry-run #40: PASS; 1 command 101 rewritten, 22 command 107 and 9 command 143 unchanged, CRC7/TEA checks pass.
- APK artifact Barbosa139-srv-55, ID 18389055969, ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337.
- Signed APK SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c; release asset size 825499443 bytes.
- Download: https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/build139/Barbosa139-srv.apk.

Dry-run #40 artifact 18388606854, SHA-256 47c4e801968159c76def6c3e3ae2ccf681547a6c4915f1e71976cbba202507f0. It used a synthetic LocalGuest profile/UID solely to validate the captured packet serializer; the installed build reads the actual saved profile and MajorLogin session UID.

Next: test Build #55 and send srv139.log. Verify saved nickname, Adam avatar and local clothes. Do not expect shooting/reload/ammo/kills to become authoritative yet. After this profile check, trace shot/reload/magazine/kill messages and the match-end cause statically before implementing gameplay logic.

Optional incremental workflow #199 still has a separate stale schema-test fixture missing DIRECT_JOIN_REQUEST_HEX; full Build #55 and protocol test #592 passed.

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


## 2027-01-01 — PvE serializer follow-up (#232)

Run #232 disassembled the command serializers and ammo helper. Command 104's _C_BTOw_Serialize writes four 32-bit fields (QWi, weapon ID, tick, READY/FIRE state); command 133's Zaf_MKF_Serialize writes QWi, reload-duration float and weapon ID. Command 134's BDVMLj__Serialize writes QWi, int and uint (12 bytes). The captured command-105 payload is 14 bytes, so its last two bytes remain unexplained and must not be treated as padding.

Command 207's PlayerNetwork.SyncWeaponAmmoInClip passes the two DTO uints at +0x0C/+0x10 to _BB_wuZ_lu0080_Ek_l at 0x01609608. Capture samples (weapon 100001, ammo 48) and (weapon 100009, ammo 20) strongly identify these as weapon ID and magazine count; the message has no separate reserve-ammo field. Command 253's serializer is confirmed as hSwTHu007FP_Serialize at 0x02251C4C.

Build #55 profile scope: nickname/avatar/skin colour/clothes only; it leaves skills and weapon-skin pairs unchanged and does not alter the separate PvE main-weapon selection. Bat and USP are fixed; MP5 is the default main weapon. Run #233 is pending to close the production command-handler MethodInfo mapping. No gameplay logic changed.


## 2027-01-01 — Handler registration MethodInfo mapping closed (run #233)

The registration trace now maps command 103's MethodInfo pointer 0x02E00634 to UekDT_u_dyu0080wQUb at code RVA 0x00AC7FA8. Registration callsite 0x00AD8F94; delegate creation 0x00AD8F68. Command 133 maps to UekDT_u_au0081u007FW__F at 0x00AE3644; command 134 maps to UekDT_u__q_YstJ at 0x00AE11F8. The raw runtime delegate function-pointer table remains unresolved, but MethodInfo-to-code mapping confirms the handler identities.

Run #233: workflow ID 53113414574; artifact ID 18390799982; SHA-256 5095484bc936444da1d9638a79ba9ede374323cddf1593f8420b077c812abdd9. Static analysis only; no gameplay logic changed.


## 2027-01-01 — Build #55 device confirmation and ammo checkpoint

Build #55 is device-confirmed: saved nickname JamesTasin, Adam avatar, default/starter clothing, camera follow and controls all work. Runtime rewrite line: `session_uid=611577350 qwi=16777217`. Clothing fallback is `[0,0,0,0]`. Shooting/reload do not alter the match; kills, ammo, match timer, HP and other values continue from the recorded server stream.

The visible MP5/bat/USP are consistent with the default/fixed PvE loadout (MP5 default main weapon; bat and USP fixed); this is separate from replayed magazine values. Build #55 does not alter the separate PvE main-weapon selection flow.

Command 207: YNZT = QWi + weapon ID + clip count; receiver `PlayerNetwork.SyncWeaponAmmoInClip` 0x0094F808 passes weapon ID and clip count into inventory manager helper `_BB_wuZ.lu0080_Ek_l` 0x01609608. Command 104 carries QWi, weapon ID, tick and READY/FIRE state; 133 carries QWi, reload-duration float, weapon ID; 134 carries QWi, current clip count, weapon ID. Capture counts: 104=263, 207=114, 133=40.

Run #234 (53116527547) extends disassembly to local weapon fire/update and handler registration. A one-decrement-per-104 proposal is not approved yet because 104 includes READY and FIRE and is a state event, not proven per-bullet. No gameplay logic/APK build yet. Full details and candidate log lines are in `docs/research/139-pve-gameplay-message-map.md`.
