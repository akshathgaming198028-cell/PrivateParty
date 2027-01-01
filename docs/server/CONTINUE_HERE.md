# PrivateParty 1.39 — Continue Here

This is the short handoff pointer for resuming the 1.39 offline restoration after a chat limit or in a new conversation.

## Active source of truth

- Repository: `akshathgaming198028-cell/PrivateParty`
- Active research branch: `feature/legendary-139-aux-tcp`
- Always read the latest branch HEAD; do not switch to stale `main` or `claude-139-plan`.
- Detailed chronological ledger: `docs/server/LOCAL_MATCH_PROGRESS.md`
- Product acceptance scope: `docs/server/139_ACCEPTANCE_SCOPE.md`

The detailed ledger is authoritative for findings, exact commit/run IDs, caveats and next actions. Update it whenever a meaningful implementation, validation or research finding is completed.

## Current project goal

Restore original Barbosa Free Fire 1.39 as a standalone offline game: first-install guest login and persistent chosen nickname; main menu and modes; profile/backpack/cosmetics/gacha with persistence; correct BR/CS waiting-island local-player spawn and camera; full BR/CS match progression; separate Zombie PvE route; bots, results and return to menu. No PC server or external services should be required during normal final runtime.

## Current status — 2026-12-30

- Latest branch HEAD checked at the 2026-12-30 V4 checkpoint: `4c7efb665745a7d413f567e7d2ef333274a817dc` on `feature/legendary-139-aux-tcp`. Always recheck before work; commits are still moving.
- Latest signed APK candidate remains artifact `18179643312` from workflow `52603572396`, built from commit `6575f7690769fe6fa8e7841c7074b9abbb8b8c58`. SHA-256: `71ca63b2f9f7d0751551be4071572f18c3c90f11ee9a7f2cde994dd01777ca14`. It is a diagnostic candidate, not a feature-complete install.
- Protocol regression workflow `52608166313` passed on commit `95e7b15d8695f9a04e663ee72dc0becf7b904031`. A newer metadata/spawn inspection workflow `52608166179` was still running at the last check; the current branch head is newer than both, so recheck its latest checks.
- No candidate has been validated on a physical device. No guest login, chosen nickname persistence, billboard display, mode visibility, local character spawn, gacha spin, cosmetics, matchmaking or full gameplay is device-confirmed.
- Do not ask the user to install the old candidate yet. The registration route/tag mapping, full local profile response, offline customization gate, 8012/6674 discovery dependencies, and local match-service coverage still need work.
- Project progress is being committed to both this short handoff and the detailed `LOCAL_MATCH_PROGRESS.md`. The detailed ledger now includes nested profile model mapping, gacha/incubator route analysis, likely turntable chest identification, and the opening-info-driven mode visibility gate.

## Key confirmed research

- Exact 1.39 ARM32 metadata and IL2CPP types have been inspected.
- `UIModelLogin.RequestPlatformRegister(String nickname, UInt32 avatar_id)` and `PlatformRegisterReq/Res` exist.
- Generic typed HTTP requests use shared `HttpManager.RequestPost<T>` at `0x01BACA40`; `GameFacade.SendServerRequest<T>` is at `0x01BA6050`.
- Backpack, gacha draw, profile selection and manual-collection fetch have typed HTTP response mappings.
- A new Frida probe logs safe generic HTTP command names/type flags and login/register/profile stages without request bodies, tokens or nickname text.
- The current `POST /PlatformRegister` local handler is provisional: the route and protobuf field numbers still need runtime confirmation.
- `LoginProfileRes` is now mapped through `CSGetProfileListRes`, `AvatarProfile`, `AvatarSkillSlot`, `CSGetSkillListRes` and `PetInfo`. The retained HAR has five profile records while the current static reply has one minimal profile record. Exact ProtoMember tag numbers still need mapping; do not infer them from property order.
- The client contains the warning `AVATAR CUSTOMIZE IS DISABLED IN OFFLINE VERSION, PLEASE LOGIN!`; investigate the offline customization gate before claiming cosmetics work.
- Mode visibility is fed by a lobby TCP `GameOpeningInfoRes` notification handled at `LobbyServiceConnectionHandler.OnMsgGameOpeningInfoNtf` (`0x01CF90C8`), not an HTTP route. A matching 613-byte notification is already present in the bundled `tcp_conv.b64` replay (six opening-info records and three mode-name records); the unresolved issue is whether the client reaches the third replay entry and accepts it.
- The gacha catalog confirms chest ID `9` is `Type_TURNTABLE` (ELottery.Type=1), with 12 prize records and turntable property categories 1/2. The turntable UI exists, but spins, reward results and persistence are untested.
- A runtime Frida hook now correlates protobuf-net property names with actual field tags using `ValueMember` layout; it has not yet been run on a device.
- 8012/6674 discovery and additional match-service ports remain unimplemented locally and require dependency analysis.
- The local billboard value is patched into embedded `assets/localConfig.json` and the version response; client display remains device-unverified.

## Immediate next actions

1. Recheck the latest branch HEAD, candidate build workflow and all checks.
2. Map exact ProtoMember tag numbers for `AvatarProfile`, `PetInfo`, `ClientChestType` and `GameOpeningInfoRes`; then build a local default profile response without copying account-specific HAR values.
3. Confirm the exact platform-registration route and protobuf field numbers with the safe runtime probe.
4. Compare the captured `GameOpeningInfoRes` request/notification sequence with the current client send sequence; the notification is already in the replay, so diagnose ordering/acceptance rather than inventing a payload.
5. Investigate the offline avatar customization gate and actual wardrobe/loadout mutation path.
6. Implement the chest-9 turntable purchase/result flow only after the HTTP request and response schemas are confirmed.
7. Continue mapping 8012/6674 and the later match-service dependencies.
8. Update `LOCAL_MATCH_PROGRESS.md` with every meaningful finding and keep this handoff file concise/current.
9. Only request device installation when a focused test can answer a concrete unresolved question; the signed candidate is not feature-complete.

## New-chat resume instruction

In a new conversation, say:

> Continue PrivateParty 1.39 from the latest `feature/legendary-139-aux-tcp` branch. Read `docs/server/CONTINUE_HERE.md` and `docs/server/LOCAL_MATCH_PROGRESS.md` first, verify the current GitHub branch head and workflow statuses, then continue the next technical task without asking me to repeat prior context.

The Git documents persist independently of chat history. A new conversation should re-read them from the active branch rather than assume its cached summary is the newest state.


## Expanded product target clarified — 2026-12-30

The acceptance scope now explicitly includes the full 1.39 main-menu feature set (Elite Pass/season content, Incubator, Diamond/Gold/Weapon Royale, Store, Armory, Redeem, backpack, profile, avatar/clothing, banners, pets, weapon skins/loadouts and expansion-pack assets), plus durable local progression. Read `docs/server/139_ACCEPTANCE_SCOPE.md` before narrowing implementation.

Important architecture distinction: the Unity/IL2CPP client remains the game; `assets/chaquopy/app.imy` is the embedded Python service payload used for local HTTP/TCP/UDP and offline state. Python is not replacing Unity gameplay. Static captured replies are temporary bootstrap fixtures, not final account persistence. The final state layer must be per-install and durable (SQLite or equivalent), with actions mutating owned items, currencies, draws, profile, equipment and preferences so force-stop/relaunch does not reset them.

The same selected avatar/equipment must carry from main menu into PvP waiting island and the full match. A login-only or menu-only install is not the target. Do not request a broad install test until there is a meaningful focused candidate; the main-menu test should verify all implemented panels/actions and persistence after restart, while match character continuity is a separate acceptance gate.


## Latest continuation notes — 2026-12-30

- Backpack capture inventory: 43,251-byte `GetBackpack` response, 1,773 inventory records, top-level wallet/selected-items/inventory fields 1/2/3. Selected clothing is a packed field 3 (4 values); selected slot values are packed field 7 (15 values). Item records expose varint fields 1,2,4,5,7; semantic mapping is not yet verified. The earlier analyzer's assumed type/subtype fields 8/9 and loadout nested field 4 were incorrect. See the latest Backpack / loadout section in `LOCAL_MATCH_PROGRESS.md`. Expanded safe structural report commit `4d4218933706bfed56105deced2b218668f062a6`, workflow run `52610873919` passed.
- Mode availability is driven by lobby TCP `GameOpeningInfoRes` notification at `LobbyServiceConnectionHandler.OnMsgGameOpeningInfoNtf` (`0x01CF90C8`), not an identified HTTP route. Resolve TCP command ID/framing and delivery before synthesizing mode availability.
- Next: map `InventoryItemInfo`, `SelectedItems`, `LoadoutInfo`, `AccountWallet`, and clothes/loadout request/response fields against exact 1.39 metadata and observed payload shape; verify protobuf-net field tags. Then investigate the local state/persistence implementation. Avoid guessing item IDs, field meanings, draw logic or mode-opening schedule.
- Current branch must always be rechecked before work; concurrent commits are arriving rapidly. The previous status above is a snapshot, not a stable branch SHA.


## Latest implementation increment — durable profile state foundation (2026-12-30)

- The server's old nickname/avatar-only JSON persistence now migrates into a versioned profile schema with profile selections, clothing/pet/weapon/loadout equipment, inventory/currencies, gacha/pass/collection progression and preferences.
- Atomic save and section-update helpers preserve unrelated state; a later nickname/avatar update no longer overwrites future equipment/inventory/progression.
- Regression tests were added for schema creation, legacy migration, reload persistence and identity-update preservation.
- Source commits: 582d09ee235aab129d9858b9522b6d41956ba729, a43b616a7355f62df50467e8ed5c156b9bb1a2f8, d11bb71e1492cb939fa45eb0540e6aba0e2073aa; ledger documentation commit: d35ed6c84c952c7af91256d6840a406fde2cb44c.

This is a storage foundation, not completed client integration: registration route/tags are still provisional, and no cosmetic, pet, weapon, Royale, pass or currency action is yet proven to mutate the store. The automated workflow status for these exact changes was not available through the connector at handoff; do not call tests passing. Read the latest LOCAL_MATCH_PROGRESS.md entry before continuing.


## Latest continuation update — 2026-12-30

Latest validated source change before this handoff: protocol regression repair commit b2a420391fda55234b106b3d04421a1abff5d8b7; protocol workflow 52611468378 passed. The incremental candidate build triggered by that commit (52611468250) was still running when checked. The detailed ledger records the result and limitations.

Important current state distinction: srv_139.py has a versioned, atomically-written per-install JSON state scaffold for identity, profile, equipment, inventory, progression and preferences. It migrates legacy nickname/avatar data and preserves those sections when identity changes. This does not yet make in-game customization or progression functional: /GetBackpack, /ChooseLoadout and /SelectProfile still use captured/static responses, and no confirmed client request route mutates the expanded state. Next work should map exact protobuf tags and request routes, then connect validated local mutations and dynamic response encoders. Do not claim account registration is verified: /PlatformRegister remains a provisional route pending device trace.


### Profile-state CI correction and current status — 2026-12-30

The first profile-state test commits exposed a missing finally cleanup in the test harness. That syntax regression was corrected; the latest three protocol CI runs passed:
- 52611723228 (run 273, af17d09)
- 52611837852 (run 274, cf4c43f)
- 52611863727 (run 275, c66a7e5)

Nested state maps now merge recursively, so updating one currency balance does not erase sibling balances. These are automated storage-helper tests only, not client-side persistence validation.

Newest incremental APK candidate workflow is run 52611863711 (run 113, commit c66a7e5); check whether it completes signing and uploads an artifact before claiming a new candidate exists. See the latest dated entry in LOCAL_MATCH_PROGRESS.md for the other overlapping build runs and evidence limits.


## Focused device-test gate — 2026-12-30

The latest incremental candidate workflow 52611863711 completed successfully for source commit c66a7e51851771989d6d1347a540607387872e1c. It produced signed artifact 18183841525 (`legendary-barbosa-139-match-replay-candidate`, approximately 719 MB). A focused first-install smoke test is now worthwhile: clean install/launch, guest registration + nickname, main-lobby entry, billboard/profile display and mode visibility. This is a diagnostic checkpoint, not a feature-complete release. The registration route/tags and lobby acceptance remain device-unverified; if the smoke test fails, capture logcat and safe Frida registration/lobby stage output. Do not wait for the entire game before checking these early gates, but do not claim cosmetics, Royale, matchmaking, character spawn or full gameplay are ready.

The latest dated entry in `LOCAL_MATCH_PROGRESS.md` contains the exact workflow/artifact evidence and test scope.

## Latest device result — 2026-12-30

The first signed candidate was tested on-device. Guest login advances to Start Game after the user's manual assets-folder file placement, but Start Game fails with “Error occurred when connecting to server, please re-login.” The supplied log reaches local `/oauth/guest/token/grant` and `/MajorLogin` only; it contains no `/GetLoginData`, `/PlatformRegister`, or lobby TCP application-frame evidence. The mode-indexed UDP module did log as loaded. This is a partial login milestone, not a working offline lobby.

Important: generated files in the artifact's `build/` directory are build inputs/diagnostics, not files to manually copy into ordinary APK assets. The supported packaging target is the nested `assets/chaquopy/app.imy` archive, and `tools/update_embedded_server.py` is responsible for embedding the generated modules. The next build must inspect the final APK and nested app.imy module inventory/hashes before upload.

The latest source increment adds privacy-safe HTTP request routing, TCP/auxiliary accept, and mode TCP schedule import diagnostics. Next: add an APK packaging assertion/report, then rebuild and use the new log to identify the first failed Start Game endpoint. Do not claim remote Barbosa links are active until the next request/host is observed; do not continue full match work until guest → Start Game → main lobby passes.

Packaging verifier follow-up: `tools/verify_embedded_139_apk.py` now requires the actual `alpha_srv.py` Chaquopy entry module as well as the generated data modules. Its report also records all localConfig keys and network-related values, so remote server/CDN/version endpoints can be inspected rather than guessed. No user installation is required while this CI candidate is being rebuilt.


## Superseding status — embedded packaging and endpoint audit (2026-12-30)

The latest completed candidate workflow is 52626174489 (source commit ea09ca06e265772e83a79bb41a45355a236051e6), with successful signed artifact 18189925537. Its pre-sign APK audit confirms the Python server modules are inside `assets/chaquopy/app.imy`, not loose APK assets. The built localConfig endpoints `serverUrl`, `CDNAddr` and `verAddr` all point to 127.0.0.1:8088; known localConfig values are therefore not remote Barbosa endpoints. Start Game is still failing after MajorLogin, and the current log has no TCP accept or next local HTTP route. The next investigation is the actual post-login client destination and protocol stage.

Compatibility warning: the candidate APK contains only armeabi, armeabi-v7a and x86 native libraries, with no arm64-v8a. This needs resolution for the 64-bit-only Galaxy M56 before this APK line can be called compatible. Do not assume the previous smoke-test device was the M56.

Smokey 2022 remains a behavioural/packaging reference. Its actual APK/ZIP is not currently accessible in the connected repo or Library, so its internals have not yet been decoded. Once the reference archive is available, compare its manifest/ABIs, embedded service payload, startup lifecycle, endpoint configuration, service topology, state storage and version-specific protocol contracts. Reuse proven architecture patterns, not unverified 2022 binaries/protocols in 1.39.

The full evidence and next actions are in the latest appended section of `docs/server/LOCAL_MATCH_PROGRESS.md`. Always read that section before continuing.


## Latest handoff — Smokey reference inspection and debug button (2026-12-30)

User clarified that ARM64 is not an immediate blocker; prioritize current 1.39 functionality. The exact reference release has now been found: **Smoky 2022 version Offline + LAN Reference** (tag `Smokey`), with current `Smokey.2022.arm64.v8a.apk` and `Smokey.2022.v7a.apk`. **Research-Assets** is tag `Research` and includes `2022.Server.stuff.zip`, `PCAPdroid.zip`, `il2cpp.Studio.Export.1.39.zip`, `Laptop.Reliant.Test.kit_v5.zip`, HARs, Frida traces and other supporting files.

Reference inspector created:
- `tools/inspect_smokey_reference.py`
- `.github/workflows/inspect-smokey-reference.yml`

Workflow run 52630822687 is currently in progress; a second run 52630855892 was queued by the follow-up workflow touch. Inspect the first completed run/artifact before editing the 1.39 service architecture. The report inventories nested APK/ZIP payloads and scans textual, DEX, metadata and native library content for debug-related strings. Do not assume Smokey's 2022 protocol or binaries are compatible with 1.39.

User also requested the visible debug button be enabled in the builds. Existing `debugSkipRoomCheck=true` is only a room-check bypass flag, not proof of a visible debug UI switch. Repository search did not find a confirmed toggle. Use Smokey and Research assets to locate the actual debug UI and controlling condition; patch the 1.39 client only after locating the relevant control/flag and verifying the effect. Do not claim it is enabled yet.

Full asset inventory and architecture notes are in the latest appended section of `LOCAL_MATCH_PROGRESS.md` (commit `1fc0814125ae190f0be95435e3cd2a01972ee247`).


## Smokey source inspection update — 2026-12-30

The completed reference inventory reports are downloadable and reviewed. `2022.Server.stuff.zip` contains a 3,651-entry Node.js server source tree under `privateparty-139-embedded/smoky2022-server/`, including HTTP auth/profile handlers, TCP framing/gateway/matchmaking, protocol definitions, database/state modules, LAN services and bootstrap files. This is a substantial source reference, not merely loose binaries. The separate 1.39 IL2CPP export contains the actual `UIDebugInfoController`, `UIDebugLoginController`, `UIDebugSettingView`, `DebugInfoUI` and `UILoginController` C#/IL sources. Exact findings and artifact digests are recorded in the latest Smokey section of `LOCAL_MATCH_PROGRESS.md`.

A targeted extraction step was added in commit `79d2d2234ccf7f35406656880e4576475e9e0f48`, then wired into the reference workflow in commit `6c3e45c4c7da03354102cf05c68c0ab7d2e72d32`. Run `52631172518` is queued. Its artifact should expose selected source excerpts for startup/auth/profile/TCP paths and 1.39 debug UI classes. Next: review those excerpts, trace the actual debug button condition, and compare the 1.39-specific service notes/protocol with our existing Chaquopy server. Do not assume Smokey APK contains this exact source tree, and do not copy 2022 protocol or offsets into 1.39.


### Latest workflow correction (2026-12-30)

Reference archive inventory has now supplied the exact server and 1.39 export paths; the extraction script no longer relies on guessed debug-controller locations. The first source-extraction run failed because a literal escaped newline was inserted into the workflow shell command (APK downloads and initial inventory had succeeded). This was corrected and verified in the committed workflow. Corrected run: `52631494679` (queued at last check). Its intended artifact contains selected source text for the Smokey service startup/auth/TCP/matchmaking paths and 1.39 debug/login/protobuf classes. Review it before deciding any patch or protocol reuse. See the newest workflow-correction section in `LOCAL_MATCH_PROGRESS.md`.


## Latest research update — 2026-12-30

- Smokey/Research extraction workflow `52631494679` completed the inspection step and produced artifact `18191561610` (`smokey-2022-reference-analysis`). Downloaded report contains archive inventory, debug string hits, and selected source excerpts.
- Exact selected-source coverage: 33/33 Smokey server files and 21/21 1.39 IL2CPP export files present.
- Smokey's recovered server is a **1.70 Node.js** stack. Its embedded bootstrap uses one process, SQLite, and local HTTP/TCP/connect services. Its TCP gateway uses AES-128-CBC and 1.70 framing; this is an architectural reference only, not a compatible 1.39 protocol implementation.
- 1.39 debug UI classes and symbols exist, including `UIDebugInfoController`, `UIDebugSettingView`, `DebugInfoOn`, `DebugInfoOff`, and `DegbugInfoButton`. The export's managed bodies are mostly native stubs, so runtime visibility/default state remains unresolved. No visible-debug-button patch has been made or verified.
- Continue from `LOCAL_MATCH_PROGRESS.md` → “Smokey 2022 reference extraction — 2026-12-30” for evidence, caveats, and next actions.

## Immediate next actions

1. Inspect the Smokey APK's actual embedded asset/runtime layout and native unpack path; confirm which files are encrypted payloads versus recovered source.
2. Correlate the 1.39 debug UI method RVAs and resource references against the exact 1.39 IL2CPP binary/metadata to identify the real visibility gate.
3. Continue tracing the 1.39 client after `/MajorLogin` (destination, TCP connect, and next HTTP call) before changing guest/login replies.
4. Preserve the 1.39 protocol implementation; do not copy 1.70 AES framing or server ports.


## Smokey embedded-runtime layout update — 2026-12-30

The APK inventory confirms both Smokey variants embed `libnode.so`, `libnodejni.so`, `libff22guard.so`, `libmatchserver.so`, the 14.9 MB `assets/ff22server.bin` encrypted server payload, and the 609.1 MB `assets/obb.bin` data asset. ARM64 and ARMv7 variants have matching runtime components for their respective ABIs. The server source archive is recovered source, not the same thing as the encrypted APK payload. Details and sizes are in `LOCAL_MATCH_PROGRESS.md` under “Smokey APK payload layout”.

A header scan has been added to the source-extraction script to search the complete generated 1.39 `Assembly-CSharp.h` for native debug UI declarations. Run `52631821439` was queued for the first scan; the later nested-`.bin` OBB inspection change still needs run/artifact confirmation. Do not switch the 1.39 runtime to Node: keep Chaquopy as the active path while the post-`/MajorLogin` client destination and lobby connection are being traced.


The 1.70 reference's `MajorLogin` response returns a token and `server_url`, then expects the client to proceed to `GetLoginData`; unknown accounts are routed to a separate register path. 1.39's `MajorLoginRes` also declares `server_url`, but exact 1.39 sequencing and field tags are not yet proven. The extractor now includes 1.39 `LoginReq`, `LoginRes`, `LoginDescRes`, `LoginProfileRes`, and `PlatformRegisterReq/Res` to support the next comparison. See the detailed progress section “Login handoff comparison from Smokey source”.


## Native debug investigation update — 2026-12-30

The expanded reference artifact `18191507785` (run `52631821439`) contains 27 generated-header matches and exposes 1.39 native method RVAs for `UIDebugInfoController`, `UIDebugLoginController`, and `UIDebugSettingView`. Key addresses: `UIDebugInfoController.GetResourceID=0x01331960`, `OnUIInit=0x013319E0`, `OnDebugInfoClick=0x01331D00`; `UIDebugLoginController.GetResourceID=0x0133207C`, `OnUIInit=0x013320FC`; `UIDebugSettingView.OnInit=0x013329CC`; `UILoginController.InitLoginButtons=0x00C692F0`. These are source-export RVAs only; matching binary identity and native disassembly are required before patching. Some exported field/instance offsets are placeholder values, so do not use those as real offsets.

The same inventory confirms Smokey's `ff22server.bin` and `obb.bin` are opaque binary assets, not ZIP-signature nested archives. Full details and caveats are in `LOCAL_MATCH_PROGRESS.md` under “Native debug-controller address map”. The expanded report predates the latest additional login-schema extraction list; refresh and inspect that artifact before drawing conclusions about 1.39 login fields.


## Smokey service-topology comparison — 2026-12-30

Recovered 1.70 source runs live/version, login, main game API, TCP gateway, TCP matchmaker, and a Garena-connect replacement inside one embedded Node process; SQLite backs its embedded/LAN mode. Its connect replacement supplies a persistent local guest identity/token and is a useful clue for investigating the 1.39 guest-auth handoff. Its TCP framing and AES-128-CBC are different from our captured 1.39 protocol and must not be transplanted. See LOCAL_MATCH_PROGRESS.md under “Smokey 1.70 service topology compared with 1.39”.

Next 1.39 action: trace the client immediately after MajorLogin response parsing. Log only selected URL/host, request type, and TCP connect target (never tokens or personal values), then compare against local HTTP/TCP listener logs. This decides whether the failure is a server_url handoff, a missing SDK/connect endpoint, a failed TCP connect, or a first-frame protocol mismatch.


The login schema extractor now includes both C# and IL exports for the seven 1.39 login/registration types (`LoginReq`, `LoginRes`, `LoginDescRes`, `LoginProfileRes`, `MajorLoginRes`, `PlatformRegisterReq`, `PlatformRegisterRes`). This update is committed at `6d14fef01cf088664841c22952f494d39fb1b648`; no fresh artifact has yet confirmed the extracted IL, so protobuf field tags remain unmapped. Do not infer them from property order. Latest detail: LOCAL_MATCH_PROGRESS.md → “Expanded 1.39 login IL extraction coverage”.


The native disassembly helper `tools/disassemble_139_methods.py` now includes the 1.39 debug controller methods and `UILoginController.InitLoginButtons` as targets. It has not yet been run against the exact binary/metadata pair; use it to recover function bodies and direct callers before patching visibility. See `LOCAL_MATCH_PROGRESS.md` → “Native disassembly tooling prepared for debug UI”.


## Active CI at latest handoff — 2026-12-30

- Run `52632505628`: expanded Smokey/Research extraction including 1.39 login C# + IL targets; APK downloads were in progress at last check.
- Run `52632588257`: native 1.39 method-resolution workflow with added debug UI targets; exact native library/metadata download and .NET setup completed, Il2CppInspector build was in progress.

No new login-tag report or debug disassembly artifact is available yet. Recheck both runs before interpreting results. Latest detailed ledger update: `LOCAL_MATCH_PROGRESS.md` → “CI jobs started for the expanded login and debug work”.


## Latest completed investigations — 2026-12-30

The two previously active CI runs are now complete and artifacts have been inspected:

- Run `52632505628`, artifact `18191786584`: expanded 1.39 login/registration C# + IL extraction succeeded. The export confirms field/property names, including `MajorLoginRes.server_url`, but its generated C#/IL is obfuscated/stubbed and does **not** expose reliable ProtoMember tags or wire types. Do not infer tags from property order.
- Run `52632588257`, artifact `18191469983`: Il2CppInspector parsed the ARM32 ELF and metadata v23 and resolved 1.39 debug method names/RVAs. But the generated disassembly at target addresses is implausible and direct-caller results are empty; method resolution is not proof of valid disassembly. Confirm binary identity, Thumb state, and ELF address mapping before patching.

Useful details are in LOCAL_MATCH_PROGRESS.md → “Expanded login extraction and native debug analysis results”.

**Not finished:** guest login → Start Game → real lobby is still unresolved; visible debug button is not proven enabled; login protobuf field tags are still unmapped; no clean installable candidate or device-verified gameplay build exists. Continue with the post-`/MajorLogin` destination/transport trace first, and separately repair/validate native address decoding before any debug UI patch. No install yet.


## 2026-12-30 follow-up status

The previous debug disassembly artifact was invalid for code interpretation because Il2CppInspector had applied its XOR decryptor (key 0x4B, stripe size 0) while the standalone disassembler read raw .text. The helper was rewritten to XOR-decode .text before Thumb disassembly; commit: 96b8408bb8b93af19261697f172c1f3cd6cee873. Fresh run 52633979731 is in progress. Do not patch debug visibility until the corrected output is inspected.

Login handoff review: the current server rewrites /GetLoginData field 32 to 127.0.0.1:10702; captured field 14 is documented as the local 10701 lobby endpoint. But the reported device log stops after /MajorLogin and never reaches /GetLoginData, so the present rewrite is downstream of the observed failure and cannot fix it by itself. Next priority: verify the exact MajorLogin response bytes and trace why the 1.39 client does not issue the next request. The guest-to-lobby flow remains unverified.

Visible debug menu is not enabled yet. No new installable APK or device-verified fix exists. See LOCAL_MATCH_PROGRESS.md → “Follow-up: corrected native disassembly and login handoff review”.

## New login endpoint finding — 2026-12-30

Decoded the captured 1.39 HTTP replies and found that the old server rewrite missed two endpoints:
- `MajorLoginRes.server_url` (field 10) still pointed to `https://client.barbosasmobile.com`.
- `GetLoginData` field 14 still pointed to `129.121.41.138:10701`; only field 32 had been rewritten.

Committed a correction:
- MajorLogin field 10 → `http://127.0.0.1:8088/`
- GetLoginData field 14 → `127.0.0.1:10701`
- GetLoginData field 32 → `127.0.0.1:10702`

Commits: server fix `704c435c`; regression test `3ddc558b`. CI run `52634333463` passed all protocol tests. This is a strong candidate explanation for the old no-`/GetLoginData` stall, but not a proven device fix yet.

Candidate build run `52634333476` is underway, currently in the incremental APK patch stage. Do not install until the build completes and nested Chaquopy payload verification succeeds.

Debug menu is still **not enabled**. Corrected analysis artifact `18192336897` resolved method names but standalone disassembly remains unreliable; no debug patch is authorized from those RVAs. Continue by validating native code address mapping / runtime hooks, then trace the actual debug resource and visibility path.


## Login and debug investigation update — 2026-12-30

- Decoded 1.39 `POST /MajorLogin`: protobuf field 10 is `MajorLoginRes.server_url` and the captured value is `https://client.barbosasmobile.com`.
- Current `srv_139.py` already rewrites field 10 to `http://127.0.0.1:8088/`; the regression test asserts the remote host is absent. Candidate build run `52634350507` / run 124 passed its server tests (38) and nested Chaquopy package verification; signed APK artifact `18192498253` was produced (788 MB). This candidate has not been device-tested, so login is still unverified.
- Native disassembly is ARM-state, not Thumb. Dual-decode artifact `18192549317` confirmed coherent ARM prologues. Updated method-boundary/ARM-only analysis is being run from commit `d81a748d3d7dbdf1e47631443e5f3bc3651c9fb5`.
- Debug UI methods are real native functions. `GetResourceID` returns a value through a global object at offset 0xAE4; actual resource ID remains unresolved. `OnUIInit`, `OnDebugInfoClick`, and `UILoginController.InitLoginButtons` need full ARM body and resource/reference analysis before any patch.
- Do not claim guest login fixed or debug menu enabled. The immediate next evidence gate is a fresh test of the newly built candidate and inspection of the full ARM-state debug methods. No debug patch has been applied.


### Debug menu lead: GameConfig gates

New 1.39 metadata evidence identifies `GameConfig.get_ShowDebugInfo` (0x0255C898), `set_ShowDebugInfo` (0x0255C7E4), `get_DisplayDebugInfo` (0x0255CA14, Nullable<bool>), `get_DebugSkipRoomCheck` (0x0255CBF4), and `get_TestChangeClothIngame` (0x025652F8). The 1.39 string table also contains `DebugInfoOn/Off`, `DebugInfoTab`, and `DegbugInfoButton`. These are likely visibility/configuration gates, but their semantics are not yet confirmed. ARM-state analysis and type extraction now target GameConfig and its local-config reader. Do not patch `debugSkipRoomCheck` as if it controls debug-button visibility.


### Debug config override is now in the candidate build path

Native ARM analysis confirms `GameConfig.LocalConfig.debugInfoOverride` and `debugInfoDisplay` are the two fields used by `GameConfig.get_DisplayDebugInfo`; `GameConfig.get_ShowDebugInfo` honors that nullable override. `UIDebugInfoController.OnUIInit` reads ShowDebugInfo to select DebugInfoOn/Off, and the click handler calls the ShowDebugInfo setter.

The updater now embeds both keys as true in `assets/localConfig.json`; updater and final-APK verifier enforce them, and the updater test asserts them. This enables the debug-info setting at config level. The visible debug panel's resource/open route and runtime appearance are not yet proven. Native patch not applied.


### Latest debug-controller review

Retrieved dual-decode artifact 18192549317 confirms ARM-state decoding is coherent after the 1.39 .text XOR transform; Thumb decoding is not. UIDebugInfoController_OnUIInit initializes and binds UI components; OnDebugInfoClick is a real click/toggle handler; the test-cloth checkbox writes GameConfig.TestChangeClothIngame. These findings do not yet prove the debug-button visibility gate or resource/prefab ID. The current corrected ARM-state method-boundary workflow (run 52635832122) is still running and includes GameConfig.ShowDebugInfo, DisplayDebugInfo, and local-config reader targets. No debug patch yet.

Latest server-side milestone remains the MajorLogin field-10 rewrite to local HTTP 127.0.0.1:8088; protocol regression tests passed. The incremental candidate build run 52635985904 is still in progress. Wait for the signed artifact and nested payload verification, then arrange a controlled device trace before claiming guest login is fixed.


## Candidate 126 + debug gate — 2026-12-30

- Candidate build run 52635985904 completed successfully; artifact 18192849977 contains the signed 788 MB APK plus embedded-payload manifest. Protocol tests, PCAP extraction (11 captures, 4 waiting candidates, 4 battle candidates), nested Chaquopy verification, and APK v1/v2/v3 signature verification all passed.
- The candidate includes the MajorLogin field-10 server_url rewrite to http://127.0.0.1:8088/. It is not device-verified; the next runtime evidence gate is whether the client accepts MajorLogin and proceeds to the next request.
- Debug menu config is now enabled in the candidate: assets/localConfig.json receives debugInfoOverride=true and debugInfoDisplay=true. 1.39 native getter analysis confirms DisplayDebugInfo returns the configured nullable override and ShowDebugInfo uses it; UIDebugInfoController.OnUIInit calls ShowDebugInfo. This is the actual display gate, unlike debugSkipRoomCheck. Patcher and regression test both verify the two booleans. Actual on-screen visibility still needs runtime confirmation.
- Candidate native ABIs are armeabi, armeabi-v7a, x86; no arm64-v8a. It cannot run on the user's 64-bit-only Galaxy M56. ARM64 remains deferred as a separate compatibility task; do not suggest installing this candidate on M56.

Next: finish the remaining 1.39 native analysis of waiting-room spawn and UI resource resolution, then arrange runtime testing on a compatible 32-bit-capable device/environment. Do not claim lobby, modes, matchmaking, or full match success based on CI alone.


### Candidate with debug-info override built

Run 128 `52636026574` succeeded at commit `3858f064c5de29477af7b952cbffaafbc1687b28`. Artifact `18193756569` contains the signed APK (719,292,115 bytes). 39 tests passed; nested Chaquopy verification passed; final APK report confirms `debugInfoOverride=true` and `debugInfoDisplay=true`. APK SHA-256: `24220a2d95bae2193f8c68c840ba7003a2c47413942ec4422aa9cc4df270cb26`. This candidate has not been device-tested; UI tab reachability and login handoff remain runtime gates.


### Waiting-island character trace update

The first complete ARM-state spawn artifact shows `OnMsgMatchMakingSussNtf` reads `prepare_token` (object offset 0x18), `sleep_ms` (0x1C), `map_id` (0x20), `game_mode` (0x24), and `match_mode` (0x28). Player creation resolves to `Player.CreatePlayer[PlayerNetwork]` at 0x01002B6C. `PlayerNetwork.SetIsInWaitingRoom` writes the waiting-room flag at object offset 0x4CC. `SyncStateWithServer` calls the local-player predicate, and revive initialization chains from PlayerNetwork to Player.ReviveInitMotionState. These are useful path anchors, not a proven fix.

The next native run 52636419231 / run 102 expands analysis to `GameFacade.LoadMPWaitingGame`, no-waiting-room logic, local-player getters, `ArenaPlayerManager.CreatePlayers`, `PlayerNetwork.InitProperties/OnUpdate`, and Unity local-client spawn callbacks. Do not patch until this call chain is reviewed.


Settings-page evidence: 1.39 `UISettingView` exposes `DebugInfoTab` and `DegbugInfoButton` fields. `UIDebugInfoController` is the debug panel and initializes the On/Off controls. Current native analysis targets `UISettingView.OnInit`, `UISettingController.OnUIInit`, and `UISettingController.OnTopTabClick` to prove the tab's visibility/open route. Config override is in the signed candidate; runtime visibility remains unverified.


Additional confirmation: generated 1.39 type layout resolves `GameConfig.LocalConfig.debugInfoOverride` at offset 0x27 and `debugInfoDisplay` at 0x28, exactly matching the native getter's reads. The localConfig keys now embedded as true are confirmed by both field names and native offsets.


Settings type layout now confirms `UISettingView.DebugInfoTab` is a GameObject at 0x158, `DegbugInfoButton` is a UIToggleButton at 0x15C, and `UISettingController.m_debuginfoController` is a `UIDebugInfoController` field at 0x68. The debug page is integrated into the regular settings controller. Full ARM call/visibility analysis is pending.


Latest server tests: run 352 `52636815397` passed 40 tests, including real HTTP handler route checks for `/MajorLogin` (local server_url) and `/GetLoginData` (local TCP endpoints 10701/10702). The signed candidate's runtime code is unchanged from this tested source; the new test addition only expands regression coverage.


Disassembly caveat: `UISettingController.OnUIInit` contains an inline data pool near 0x01974174; the initial ARM output stopped there before the later setup blocks. The method spans 0x01973FF4–0x01976B1C. The disassembler now skips invalid 4-byte ARM data words and resumes aligned code; run 106 adds the `_OnUIInit_m__E/F` callbacks for the debug-tab route.


Callback correction: `UISettingController._OnUIInit_m__E/F` are high-FPS settings callbacks, not debug-tab callbacks. Continue tracing the full OnUIInit body and the actual DebugInfoTab/DegbugInfoButton event binding; do not treat E/F as the debug route.


### Spawn investigation: identified the real path

Artifact 18194840472 resolves `GameFacade.LoadMPWaitingGame` (0x015F9470), `IsNoWaitingRoomGame` (0x015FA2B0), local-player getters, `ArenaPlayerManager.CreatePlayers` (0x01EFA650), and Unity network spawn callbacks (`ClientScene.OnLocalClientObjectSpawn` 0x00EE7ED8; `OnObjectSpawnFinished` 0x00EE6870). Crucial correction: `ArenaPlayerManager.CreatePlayers` iterates the arena NPC suit list and calls `ArenaNPCPlayer.CreatePlayer`; it is not the normal local-player creation path. The actual avatar likely depends on the Unity network object pipeline: `ClientScene.OnObjectSpawn`/`OnLocalClientObjectSpawn`, `AddPlayer`/`InternalAddPlayer`, and `NetworkIdentity.SetLocalPlayer`.

`GameFacade.IsNoWaitingRoomGame` compares current mode field offset 0x5C with 101. This is a mode-specific branch, not a general spawn switch. No spawn patch applied. Latest source adds Unity ownership and AddPlayer methods to the next disassembly target list; await the resulting CI artifact before proposing a fix.


Disassembly update: Capstone skip-data alone still stopped `UISettingController.OnUIInit` at the inline pool around 0x019741A8. New control-flow-aware ARM basic-block traversal is committed at `a25d0b6bd27cc32c11eb8b7490eb796daf78879c`; inspect run 108 output before concluding the settings debug-tab route.


The decoded `UISettingController.OnTopTabClick` handles ordinary settings tabs but does not touch `DebugInfoTab` (0x158) or `DegbugInfoButton` (0x15C). Trace the separate debug child-controller/event binding in the full `OnUIInit` body.


### Latest continuation — Unity spawn targets and server replay lifecycle (2026-12-30)

Commit `def252669495731bdfb80dd8249d2ac0950a0959` expands the native disassembler to include actual Unity network spawn and local ownership methods (`ClientScene.OnObjectSpawn`, `AddPlayer` overloads, `InternalAddPlayer`, `NetworkIdentity.SetLocalPlayer`, and NetworkServer player assignment). CI run 109 (`52638363194`) is still resolving this target set; download and inspect its artifact when ready.

Reviewed the active server flow: TCP cmd=3 chooses a mode-specific TCP schedule and stores the pending mode by client IP. UDP hello/cmd=100 then chooses that mode's embedded stream. PvP sends waiting-island first and advances to battle when the waiting replay completes; PvE is direct. This is only the server's intended replay lifecycle. It does not establish that the client accepted the packets, spawned a Unity network object, or marked it local. Correlate the new native call chain with actual captured UDP frames before changing spawn behavior.


### Latest continuation — corrected native disassembly and login redirect guard (2026-12-30)

The first expanded spawn artifact (`18194106776`) revealed a disassembler bug: it stopped at the first PC-relative literal load, so major methods such as `ClientScene.OnObjectSpawn` were only partially decoded. Fixed the control-flow walker in commit `898b0c1ede5a4ae30d9208581756f636eaa4ed12`; run `52639057298` is rebuilding the native method report. Do not draw conclusions from the previous artifact's zero call-xref counts.

Also changed `/MajorLogin` handling to fail closed with HTTP 502 if protobuf field 10 cannot be redirected to `http://127.0.0.1:8088/`, rather than returning a potentially remote captured endpoint. Regression test is in place and protocol test run `52639157226` passed. Candidate run `52639157132` is building this version. Still need a device/client trace to prove the client accepts MajorLogin and proceeds to `/GetLoginData` or local TCP.


## Captured waiting-stream inventory — 2026-12-30

Inspected generated capture artifact `139-mode-capture-data` (`18194326520`) at raw UDP-record level. Classic BR waiting stream contains 4,681 records over 32,734 ms; Clash Squad waiting contains 2,349 over 32,386 ms. Their battle streams contain 47,798 records over 414,767 ms and 33,553 over 455,778 ms respectively. Both waiting captures include cmd 100 as the initial match packet and then many repeated cmd 1001 / 500 / 1000 / 1011 records, plus smaller groups including 104 and 105. These are observed numeric command IDs only; payloads are not yet decoded into Unity object-spawn semantics. This confirms the embedded replay has substantial waiting-room traffic, but it does not prove it includes the correct local-player spawn/ownership event. Correlation is pending the corrected full-method disassembly and protocol decoding.


## Character-spawn implementation entry point identified — corrected metadata reading — 2026-12-30

The corrected full-method disassembly artifact `18195565234` and its IL2CPP metadata identify the actual generic spawn-payload method as **`ClientScene_ApplySpawnPayload` at `0x00EE27BC`**, with signature `ApplySpawnPayload(NetworkIdentity, Vector3, Byte[], NetworkInstanceId, GameObject)`. This was previously misattributed to `PlayerSetup_CmdCreateChar`; that attribution was wrong and is corrected here.

The separate `PlayerSetup` chain is also relevant: `PlayerSetup_OnStartLocalPlayer` is at `0x01B61688` and calls `PlayerSetup_CallCmdCreateChar` at `0x01B61748`. `PlayerSetup_CmdCreateChar` at `0x01B619F0` has signature `CmdCreateChar(String, UInt32)` and its first instruction branches to `PlayerSetup_CallRpcCreateChar` at `0x01B619F4`; it is not the ApplySpawnPayload routine. The next disassembly pass adds the ClientScene payload method and the PlayerSetup command/RPC wrappers, including `PlayerSetup_RpcCreateChar`, `InvokeCmdCmdCreateChar`, `InvokeRpcRpcCreateChar`, and `UMAFinished` (commit `699faeb731eb0735c073753789a443ed82cf2b47`).

`ClientScene_OnLocalClientObjectSpawn` calls `NetworkScene_GetNetworkIdentity` (`0x00EE5194`) and branches into a follow-up handler when a matching identity is found; `ClientScene_OnObjectSpawnFinished` also contains ownership-check logic. The next task is to inspect `ClientScene_ApplySpawnPayload` and `ClientScene_CheckForOwner`, then map their expected network message payloads to decrypted captured UDP structures. No spawn patch has been applied, and no local-avatar spawn success is claimed.


## Decrypted UDP command inventory and runtime trace correction — 2026-12-30

Analyzer workflow `52640130621` completed successfully and produced artifact `18194234669`. It extracted the 16-byte match secret from each mode's TCP matchmaking notification and successfully TEA-decrypted/checksummed all selected captured UDP commands across BR, Clash Squad, and PvE: zero decode errors in every phase. In the PvP waiting captures, cmd 101 is present near the initial handshake; cmd 104 and cmd 105 recur heavily (Classic BR: 1,000 and 350 packets; Clash Squad: 60 and 32). Their payloads mostly do not parse as protobuf, so these IDs remain opaque game-message candidates rather than confirmed player-spawn commands. The report emits only lengths, hashes, command counts, and safe protobuf shapes; no payload bytes or token values.

The Frida probe is now being corrected to match the actual binary instruction state: 1.39 methods disassemble as ARM-state, so hooks must use aligned raw RVAs, not Thumb-bit-adjusted addresses. It now traces `ClientScene.ApplySpawnPayload`, `CheckForOwner`, `OnOwnerMessage`, `NetworkIdentity.SetLocalPlayer`, `OnStartClient` / `OnStartAuthority`, and the `PlayerSetup` Cmd/Rpc character-creation chain. The probe also tracks all 98 UDP command IDs observed in the retained captures, allowing runtime handler registrations to identify which message handlers correspond to cmd 104/105 and other waiting traffic. Commits `ca9b1cfd1d9d2ca9582316699c83a1c41cd829a7` and `f77e4e024e62863093bf9b9c2ac32d4b7aab861f` contain these probe changes; CI syntax validation is pending.


## Confirmed Unity local-player ownership chain — 2026-12-30

Full disassembly artifact `18195960807` resolves the critical client-side sequence:

- `ClientScene_ApplySpawnPayload` (`0x00EE27BC`) validates the supplied `NetworkIdentity`, applies the spawn transform, registers the object through `ClientScene_SetLocalObject`, and, when the scene is ready, invokes `NetworkIdentity_OnStartClient` followed by `ClientScene_CheckForOwner`.
- `ClientScene_OnObjectSpawnFinished` likewise calls `NetworkIdentity_OnStartClient` and then `ClientScene_CheckForOwner` for the spawned identity.
- `ClientScene_CheckForOwner` (`0x00EE3240`) compares the identity's owner/controller information against the client's local-player controller list. On a match it calls `NetworkIdentity_SetLocalPlayer` (`0x00EEC710`) and then `ClientScene_InternalAddPlayer` (`0x00EDBDE0`).
- `ClientScene_OnOwnerMessage` (`0x00EEBF80`) is an alternate ownership path: it resolves the referenced `NetworkInstanceId` with `NetworkScene_GetNetworkIdentity`; when found it calls `NetworkIdentity_SetLocalPlayer` and `ClientScene_InternalAddPlayer`.
- `NetworkIdentity_SetLocalPlayer` sets `isLocalPlayer` at object offset `0x2C`, stores the player-controller ID at `0x38`, and dispatches local-player callbacks. `PlayerSetup_OnStartLocalPlayer` (`0x01B61688`) is one such callback; it starts the `PlayerSetup` CmdCreateChar path. `PlayerSetup_RpcCreateChar` (`0x01B61C70`) is the character-creation RPC, and `PlayerSetup_UMAFinished` (`0x01B61FEC`) is a later avatar-generation callback.

This establishes the prerequisite chain: a valid spawned identity plus matching owner/controller assignment (or a resolvable owner message) is required before the PlayerSetup local-player character creation callback can run. The current captured UDP replay has not yet been mapped to these exact Unity messages, so the missing owner/spawn event is still a hypothesis to verify—not a patch target yet. The updated Frida probe now records these callbacks and all observed UDP handler registrations, with ARM-state-correct hook addresses.


## Unity UNet system-message registration map and Smokey reuse scope — 2026-12-30 (corrected IDs)

The full native disassembly of ClientScene.RegisterSystemHandlers (0x00EE00B0) confirms that 1.39 registers Unity UNet system-message handlers using these numeric IDs. Names are cross-checked against Unity's legacy HLAPI message table; numeric IDs are loaded directly before NetworkClient.RegisterHandlerSafe:

- 1 ObjectDestroy
- 2 Rpc
- 3 ObjectSpawn
- 4 Owner
- 7 SyncEvent
- 8 UpdateVars
- 9 SyncList
- 10 ObjectSpawnScene
- 12 SpawnFinished
- 13 ObjectHide
- 15 LocalClientAuthority
- 40 Animation
- 41 AnimationParameters

Correction: the previous note incorrectly assigned names to IDs 4, 7, 8, 10, 12, 13 and 15. The correct legacy table identifies 4 as Owner, directly relevant to local-player ownership. Some IDs are registered twice for distinct local/remote-client paths. These are Unity UNet system-message IDs, not the game's UDP command IDs 104/105. Do not equate them or assume one-to-one packet mapping. The Frida probe records registration IDs and handler delegate pointers; next correlate incoming Spawn (3), Owner (4), SpawnFinished (12), and Rpc (2) callbacks with NetworkIdentity and PlayerSetup hooks.

The user's clarified strategy is to keep 1.39's original visual/client identity (2019 lobby, cloudy pink-blue skybox, UI/font, first Clash Squad, Zombie PvE) and convert/reuse functional server logic from Smokey 2022 wherever protocol-compatible. This does not authorize replacing the 1.39 client or importing 2022 protocol IDs/framing. The existing branch remains the 1.39 runtime path. A new reference extraction pass includes Smokey's TCP matchmaker/room/CS modules, profile/auth/rank persistence, inventory/store, Gacha, rewards, daily ranking, Fire Pass quest, and match-history handlers. These are candidates for domain-logic reuse only after their 2022 message schemas are mapped to 1.39's captured/exported protocol.

The source archive inventory contains no obvious standalone bot/NPC implementation file by name. Bot-match behavior must be located by searching the actual room/match source and capture/native behavior; it is not assumed to be a drop-in module. The next deliverable remains the 1.39 waiting-island local-player trace, then a PC-kit persistence test, then bot match lifecycle—using Smokey's state and room lifecycle logic where compatible.


## Smokey functional modules mapped for conversion — 2026-12-30

Expanded the CI source-extraction scope beyond login/mode selection to include the Smokey 2022 modules that contain reusable domain behavior: TCP matchmaker, room lifecycle and CS advanced settings; fleet routing; match settlement; SQLite account/profile/rank/level persistence; economy/wallet/backpack; store purchases; Luck Royale/Gacha; daily attendance, activity, Elite Pass, mail and match-history handlers. These are being inspected as logic references, not copied wholesale. The 1.70 protocol definitions, ports, cryptographic framing and item IDs remain version-specific and are not imported into the 1.39 client path.

The first source pass shows Smokey's Node matchmaker is a human-player queue with configurable minimum-player and timeout thresholds, while custom-room start reuses the same match token/fleet helpers and pushes a MatchmakingSussNtf to each member. This is a useful lifecycle pattern for 1.39 mode/match handling. However, a standalone bot/NPC implementation has not been found in the Node source archive; bot simulation may live in the embedded native match-server binary or the game client. We must inspect that separately before claiming Smokey supplies a directly portable bot engine.

For the 1.39 waiting-island gate, the key correction is now explicit: Unity UNet system message ID 4 is Owner (not UpdateVars), and ID 3 is ObjectSpawn. The disassembly confirms both are registered in ClientScene.RegisterSystemHandlers. The next trace must prove whether incoming Owner(4) and ObjectSpawn(3) reach the client and whether they cause SetLocalPlayer -> InternalAddPlayer -> PlayerSetup.OnStartLocalPlayer. This remains the immediate priority; account persistence and bot match are the next milestones, not parallel distractions.


## Exact Owner/Spawn wire-schema extraction queued — 2026-12-30

A further metadata pass found the concrete Unity message types that were missing from the earlier method set: `OwnerMessage.Deserialize` at `0x00F3616C`, `OwnerMessage.Serialize` at `0x00F361AC`, `ObjectSpawnMessage.Deserialize` at `0x00F35DD4`, and `ObjectSpawnMessage.Serialize` at `0x00F35EB8`. The 1.39 `ClientScene.OnOwnerMessage(NetworkMessage)` handler is at `0x00EEBF80`; `ClientScene.OnObjectSpawn(NetworkMessage)` is at `0x00EE371C`. The next disassembly job now includes these serializers/deserializers plus `NetworkReader.ReadNetworkId` and `ReadInt16` so we can recover the exact field order and byte layout rather than guess from generic Unity documentation (commit `79989c7cc39cff1d666a9af6950cadd5678630a1`). This is the direct route toward Claude's requested checkable Owner/Spawn message result. No fabricated reply bytes are being supplied before this analysis.


## Smokey bot engine confirmed in native match-server — 2026-12-30

The native string scan of both Smokey 2022 APK ABIs completed successfully (artifact `18198679888`). This resolves the earlier uncertainty: bot logic is not in the Node.js matchmaker/room source; it is inside the embedded Go `libmatchserver.so`. Its retained Go strings include `MATCH_BOT: filled the opponent with a bot`, `MATCH_BOT: no players found`, `cmd=101 BOT ...`, and source paths `libmadoka/match-server/message/training.go` and `libmadoka/match-server/training.go`. It also contains training-mode command/spawn strings. So the suggested Smokey bot-engine reuse is a real lead, not rubbish—but its 1.70 wire protocol and internal entity model still need conversion to 1.39.

Next targeted step: extract the native match-server from the Smokey APK and use Go's build-info/pclntab tooling (`go version -m`, `go tool nm`, and selected `go tool objdump`) to recover bot/match/training function names and call paths. This is relevant to milestone 3, but the immediate milestone 1 remains 1.39's exact OwnerMessage/ObjectSpawnMessage serializer schema and runtime local-player trace. No 1.70 bot command IDs are being transplanted into 1.39.


## Cross-version cmd=101 bot-spawn lead — hypothesis only — 2026-12-30

The Smokey native match-server string scan surfaced `cmd=101 BOT ...` and `MATCH_BOT` entity-spawn/fallback messages. Separately, the 1.39 decrypted BR waiting capture contains 50 cmd=101 records (and the Clash Squad waiting capture contains 6), with large payloads around 560–586 bytes. This is an interesting possible cross-version match: cmd 101 may carry player/bot entity records in both clients. It is **not confirmed** that the 1.39 cmd=101 handler has the same schema or semantics as Smokey 1.70. The next comparison will use Smokey's `cmd_map.json`/`udp_cmds.txt`, the 1.39 runtime `NetworkMessageDispatcher` registration trace, and the exact 1.39 payload handler. No command payload is copied between versions until the schema is proven.


## 1.39 OwnerMessage wire schema decoded — 2026-12-30

The new disassembly artifact `18199259683` resolves the Owner message body exactly at the field level:

- `OwnerMessage.Deserialize` (`0x00F3616C`) reads two `NetworkReader.ReadPackedUInt32` values in order.
- The first is stored as `netId` at message-object offset `0x08` (`NetworkInstanceId`).
- The second is stored as a 16-bit `playerControllerId` at message-object offset `0x0C`.
- `OwnerMessage.Serialize` (`0x00F361AC`) writes those same two values in the same order through `NetworkWriter.WritePackedUInt32`.
- The system message ID is `4` (`Owner`), registered by `ClientScene.RegisterSystemHandlers`.

Therefore the logical Owner(4) payload is **packedUInt32(netId) followed by packedUInt32(playerControllerId)**. The exact packed integer byte encoding is the next tiny disassembly target (`ReadPackedUInt32` / `WritePackedUInt32`), and the runtime Frida probe now logs the parsed netId/controller pair without exposing raw buffers. `ObjectSpawnMessage.Deserialize` also confirms its first field is a packed netId at object offset `0x08`; the remaining spawn fields are still being mapped. This is a real protocol milestone, but no match reply bytes are invented without the actual runtime netId/controller values and packed encoding.


## 1.39 ObjectSpawnMessage fields decoded — 2026-12-30

The same artifact `18199259683` also resolves the ObjectSpawn message layout from its serializer/deserializer call targets:

1. `netId`: packed UInt32, stored at message-object offset `0x08`.
2. `assetId`: `NetworkHash128` (16 bytes), offset `0x0C`.
3. `position`: `Vector3` (three floats), offset `0x1C`.
4. `payload`: length-prefixed byte array via `ReadBytesAndSize`, pointer at offset `0x28`.
5. `rotation`: `Quaternion` (16 bytes), offset `0x2C`; the deserializer reads it when at least 16 bytes remain, while the serializer writes it.

This is now enough to recognize a real Unity ObjectSpawn message structurally once its enclosing transport frame is located. The Frida probe has been extended to log parsed spawn netId, position and payload length, without dumping the payload. The Owner(4) message separately supplies the local controller assignment. Expected successful order is therefore spawn/register identity -> OnStartClient -> owner assignment/CheckForOwner -> SetLocalPlayer -> InternalAddPlayer -> PlayerSetup.OnStartLocalPlayer. Still need packed-UInt32 byte encoding and capture/runtime correlation before constructing a server reply.


## PlayerSetup requires a client Command -> server RPC round-trip — 2026-12-30

The recovered 1.39 PlayerSetup methods show that ownership alone is not the whole character spawn:

- `PlayerSetup.OnStartLocalPlayer` (`0x01B61688`) obtains the local player's saved-character string and avatar ID, then calls `PlayerSetup.CallCmdCreateChar` (`0x01B61748`).
- `CallCmdCreateChar` checks client/server state and serializes the string plus UInt32 avatar ID before calling Unity `NetworkBehaviour.SendCommandInternal` (`0x00EF4C7C`).
- The server-side generated command entry is `PlayerSetup.CmdCreateChar` (`0x01B619F0`); its body routes to the generated RPC-send wrapper.
- `PlayerSetup.CallRpcCreateChar` (`0x01B619F4`) sends the same saved-character string and avatar ID via `NetworkBehaviour.SendRPCInternal` (`0x00EF5180`).
- The client receives `PlayerSetup.RpcCreateChar` (`0x01B61C70`), after which `PlayerSetup.UMAFinished` (`0x01B61FEC`) handles the later avatar-generation completion path.

This means a valid match server must support more than ObjectSpawn(3) and Owner(4): it must accept the PlayerSetup CmdCreateChar command and return RpcCreateChar, with the exact Unity command/RPC hash and payload encoding. The next native pass now includes `SendCommandInternal`, `SendRPCInternal`, the command-name hash helpers, and `String.GetHashCode` to recover that wire contract. The runtime probe already watches OnStartLocalPlayer, RpcCreateChar and UMAFinished. Do not patch only the Owner packet and call the avatar spawn fixed.


## ARM conditional-branch decoder correction — 2026-12-30

The packed-UInt32 disassembly exposed one more analysis-tool issue: Capstone names ARM conditional branches such as BLS/BLE/BLT with mnemonics beginning `bl`, and the walker incorrectly treated them as calls instead of following their branch targets. Fixed in commit `ef42ecf272609043b9b919b5baebc38d78b66dbb`: only exact `bl`/`blx` mnemonics are now treated as calls. The previous `ReadPackedUInt32` output omitted a conditional block, so its final decode path is not yet accepted. A fresh disassembly is required before publishing the complete packed-integer encoding. The writer-side code already shows the prefix families, but the decoder must be cross-checked against them.


## Smokey command map confirms cmd=101 is PlayerJoin — 1.39 capture correlation strengthened — 2026-12-30

The extracted Smokey 1.70 `protocol/udp_cmds.txt` identifies the opening game commands explicitly: `100 = RUDP_JOIN_MATCH`, `101 = RUDP_PLAYER_JOIN`, `102 = RUDP_PLAYER_QUIT`, `103 = RUDP_MATCH_END`. It also names `150 = RUDP_NOTIFY_AI_INFO`, `238 = RUDP_SYNC_AI_SKILL`, and `239 = RUDP_SYNC_AI_DEATHEXPLOSION`. The native Go match-server logs `cmd=101 BOT ...` when creating/filling a bot entity, so bot creation is carried through the normal PlayerJoin command path, not a separate bot-only command.

This strengthens the 1.39 correlation: its captured BR waiting stream contains exactly 50 cmd=101 records; CS waiting contains 6. BR battle contains 50, CS battle 10. Both modes also have cmd=100 match-join records, and BR battle includes cmd=102 player-quit records. The 1.39 captures show no 238/239, while cmd=150 appears only twice in BR battle. This is compelling evidence that 1.39 cmd=101 is likely the same PlayerJoin family, but its payload schema and bot flag still need verification against the 1.39 client handler. The next analysis correlates the `NetworkMessageDispatcher.RegisterHandler` call sites and cmd=101 runtime delegate to the 1.39 PlayerJoin message type. We can then use Smokey's bot roster/fill behavior as a logic reference while encoding the actual 1.39 message.


## Smokey Go bot engine functions recovered from stripped .gopclntab — 2026-12-30

The initial GoReSym attempt failed because this Smokey binary reports Go 1.27.0 and the external parser returned `no valid pclntab found`. This was not a loss of metadata: both ARM64 and ARMv7 ELF files retain a `.gopclntab` section. A direct test using Go's own `debug/elf` + `debug/gosym` standard-library parser recovered 17,129 function entries from the ARM64 binary, including source file paths and line numbers. The CI helper `tools/go_pclntab_dump.go` now automates that route.

The recovered native match-server inventory confirms full bot simulation modules, not just bot placeholders:

- BR: `spawnBRBots`, `sendBRBotJoinsTo`, `sendBRBotEquipsTo`, `stepBRBots`, `relayBRBots`, `brBotLootTarget`, `findBRBotTarget`, pathing/locomotion, combat movement, vehicles, gloo, skills, drops and retirement (`br_bots.go`, `br_bot_loot.go`, `br_bot_styles.go`, `br_bot_drop.go`, `br_world_nav.go`).
- Clash Squad: `spawnCSBots`, `sendCSBotJoinsTo`, `sendCSBotEquipsTo`, `stepCSBots`, `relayCSBots`, round reset, equipment, death loot, route assignment, locomotion, combat and gloo (`cs_bots.go`).
- Training: `initTrainingBots`, `sendTrainingBotJoinsTo`, `stepTrainingBots`, training pathing/aiming/combat (`training_bots.go`).
- Match lifecycle/results: `PlayerJoin` serializer (`message/playerjoin.go`), `JoinMatchFinished`, `computeMatchRankPoints`, `publishResult`, `writeLocalResult` (`results.go`).

This confirms Smokey 2022 contains reusable BR, CS and training bot behavior. The fastest viable conversion is now clearer: reuse its roster/fill, bot state machine, navigation/combat and result/progression logic as references; reimplement the network output through 1.39's actual `PlayerJoin`/entity messages and captured command schemas. Do not drop the 1.70 native binary or command map directly into the 1.39 build. The 1.39 `cmd=101` PlayerJoin-family correlation remains strong but still requires 1.39 handler/schema confirmation.


## 1.39 packed UInt32 byte encoding and Owner body helper — 2026-12-30

The corrected ARM disassembly confirms the exact packed-UInt32 format used by OwnerMessage:

- `0x00..0xF0`: one literal byte.
- `0xF1..0x8EF`: two bytes: prefix `0xF1 + ((value - 0xF0) >> 8)`, then the low byte of `value - 0xF0`.
- `0x8F0..0x18EF`: `F9`, then the low/high bytes of `value - 0x8F0`.
- `0x18F0..0xFFFFFF`: `FA`, then three little-endian value bytes.
- `0x1000000..0xFFFFFFFF`: `FB`, then four little-endian value bytes.

Added `tools/unet_139_wire.py` with encoder/decoder and `encode_owner_message_body(net_id, player_controller_id)`. Added boundary-vector and Owner body tests in `tools/test_unet_139_wire.py`; the protocol workflow now runs them. Example only: `Owner(4)` body for `netId=1`, `playerControllerId=0` is `01 00`. That is the serialized body, not the complete transport frame; the outer frame still must be mapped. Negative Int16 controller IDs are sign-extended to UInt32 for writing and truncated back to Int16 on read.

The Frida probe now watches `PlayerSetup.CallCmdCreateChar` and `CallRpcCreateChar`, logs packed UInt32 values written during those calls, logs the command/RPC method names and channel, and records incoming `NetworkServer.OnCommandMessage` / `ClientScene.OnRPCMessage`. This will reveal the actual command hash and client/server round-trip when the probe is run against a 1.39 client. Saved-player contents remain unlogged.


## 1.39 PlayerJoin handler identified in the client — 2026-12-30

The exact 1.39 IL2CPP metadata contains a game-specific handler named `RobotClient_GameBase.OnMsgPlayerJoin` at `0x0240234C`, with message type `i_u0080u0080tuP`. The same class exposes `OnMsgJoinMatchRes` (`0x02402158`), `OnMsgPlayerDead` (`0x0240259C`), `OnMsgBattleStart` (`0x024026B0`), and `OnMsgMatchEnd` (`0x024027F8`). This is much stronger than inferring PlayerJoin solely from Smokey: 1.39 itself has a dedicated PlayerJoin handler. The 1.39 capture's 50 BR / 6 CS cmd=101 waiting records now have a concrete client-side handler candidate.

The disassembler and type-layout extractor now include these five methods and their obfuscated message classes. Frida now hooks them alongside `NetworkMessageDispatcher.RegisterHandler`, so the next device trace can correlate exact RUDP command registration -> handler invocation -> message object. The exact numeric command mapping is still to be confirmed from registration call sites/runtime; do not yet state that cmd 101 is definitively the PlayerJoin handler. This is the direct bridge between Smokey's `RUDP_PLAYER_JOIN`/bot-fill logic and 1.39's own message pipeline.


## 1.39 RUDP registration/send path added to trace — 2026-12-30

The 1.39 metadata also exposes `RobotClient_GameBase.Send(UInt32, UDPClientMessageBase, Byte)` at `0x02401E60`, plus `Start` (`0x02401354`), `OnConnected` and `OnDisconnected`. The disassembler now includes the GameBase constructor/start/send/lifecycle methods, where the cmd-to-handler registrations are expected to be initialized. Frida now logs outgoing RUDP command numbers and flags, and connection lifecycle events, in addition to the five receive handlers. This should let us verify the exact cmd=101 -> `OnMsgPlayerJoin` mapping and observe whether the local server's response causes the client to construct/own the local identity.


## Go pclntab extraction CI verified for both Smokey ABIs — 2026-12-30

The CI artifact `18200517903` confirms the new standard-library parser works on both embedded match-server libraries: ARM64 recovered 17,129 Go function entries; ARMv7 recovered 17,258. Both expose 105 source-file paths, including the full `libmadoka/match-server` tree. The report includes function address ranges, names, source files and line numbers, so the bot/CS/training/result routines can be selected reproducibly without the ELF symbol table. The extracted binaries are retained only inside the research artifact; no native 1.70 code has been inserted into the 1.39 APK.


## Caution on the RobotClient PlayerJoin handler — 2026-12-30

The new `RobotClient_GameBase.OnMsgPlayerJoin` disassembly shows that its final action calls `StressTestMatch.AddPlayer`, and it only reaches that path when a `StressTestMatch` object is present. This may be an internal stress-test/robot-client handler rather than the normal live match player's spawn path. It remains a useful candidate for mapping cmd=101 and understanding the message object, but it is **not yet accepted as the production local-player spawn handler**. The type-layout pass now also extracts `RobotClient_GameBase`, `RobotClient`, `StressTestMatch`, and the nested PlayerJoin message types to establish whether this code is optional test infrastructure. Keep the primary spawn proof anchored on Unity ObjectSpawn(3) + Owner(4) + NetworkIdentity.SetLocalPlayer + PlayerSetup.OnStartLocalPlayer.


## RobotClient test-network registration table recovered — 2026-12-30

`RobotClient_GameBase.Start` (`0x02401354`) statically registers message IDs `100`, `103`, `101`, `107`, and `110` through the generic `NetworkClient.RegisterHandler` instance at `0x01BACCA8`. The third registration is ID `101`, and the class has `OnMsgPlayerJoin` at `0x0240234C`, making the cmd=101/PlayerJoin correlation plausible. However, `OnMsgPlayerJoin` only forwards the decoded player ID and position to an optional `StressTestMatch` object; if that object is absent, it returns without normal player creation. This strongly suggests the RobotClient path is test/stress instrumentation, not proof of the production game client's spawn path. Frida now hooks the exact generic registration call so we can see whether this subsystem is active at runtime. Continue to prioritize the Unity UNet ObjectSpawn/Owner -> local player -> PlayerSetup chain for actual avatar creation.


## 1.39 custom RUDP dispatcher separated from Unity UNet — 2026-12-30

The metadata distinguishes two layers that must not be mixed:

- Unity HLAPI system messages: `ClientScene.RegisterSystemHandlers` registers IDs such as ObjectSpawn(3), Owner(4), Rpc(2), and SpawnFinished(12).
- Game-specific RUDP commands: `NetworkMessageDispatcher.GetCmdType(UInt32)` (`0x021FA254`) maps a command number to its message type, and `NetworkMessageDispatcher.Invoke(UInt32, Object)` (`0x021FA324`) dispatches the decoded object. Generic registration entry points are `NetworkClient_1.RegisterHandler` (`0x01BACCA8`) and `NetworkMessageDispatcher.RegisterHandler` (`0x01BACD10`).

This is the correct route to prove the cmd=101 PlayerJoin mapping: trace the custom RUDP registration (command -> delegate/message type), then `GetCmdType` and `Invoke`, separately from Unity's system message IDs. Frida now hooks all three custom dispatcher stages and logs command numbers/type pointers. The RobotClient registration table is only a stress-test candidate; the custom dispatcher is the broader production message path under investigation. The type-layout and disassembly passes now include `NetworkMessageDispatcher`, `NetworkClient_1`, and Unity `NetworkMessageHandlers` for this distinction.


## 1.39 cmd=101 PlayerJoin message type layout identified — 2026-12-30

The 1.39 message class `i_u0080u0080tuP` is confirmed as the parameter type of `RobotClient_GameBase.OnMsgPlayerJoin`. It derives from `UDPClientMessageBase` and contains three top-level fields: `x_ya_u0080F` at offset `0x08`, a UInt32 at `0x0C`, and `NaLeUvx` at `0x10`. The nested `x_ya_u0080F` contains a 64-bit player identifier, UInt32, string name, a three-int `My_x_u0081o` structure, another nested structure, lists, flags and additional metadata. `NaLeUvx` contains multiple UInt32s, lists of UInt32s, and strings—likely player equipment/appearance state. This is the actual 1.39 RUDP PlayerJoin object, not the Unity UNet ObjectSpawn message.

The exact serializer/deserializer entry points are now added to the native disassembly pass: `i_u0080u0080tuP.Serialize/UnSerialize`, `x_ya_u0080F.Serialize/UnSerialize`, `NaLeUvx.Serialize/UnSerialize`, and `My_x_u0081o.Serialize/UnSerialize`. Their field order and primitive encoding will let us compare 1.39's cmd=101 payload with Smokey's 1.70 `RUDP_PLAYER_JOIN` and adapt bot player records without importing 1.70 bytes. The production dispatcher mapping still needs confirmation through the call-site xrefs/runtime hook; the RobotClient registration candidate is stress-test-only.


## Latest PlayerJoin serializer checkpoint — 2026-12-30

- Latest progress ledger entry: `1.39 PlayerJoin nested field layout cross-checked against native serializers` in `docs/server/LOCAL_MATCH_PROGRESS.md`.
- The exact PlayerJoin class and nested types are identified; the three-Int32 `My_x_u0081o` subrecord is confirmed in native serialization order. The larger nested `x_ya_u0080F` and `NaLeUvx` records still need ordered wire-field extraction and virtual-slot resolution.
- Latest protocol regression workflow at the prior checkpoint: `52657475339`, run 439, passed on `bb5fa157f117833fffa9f55a1991f0cd0d70a1a6`. The ledger update itself is a newer commit; always recheck HEAD and checks.
- Immediate next task: resolve `UDPClientMessageBase` virtual serializer slots and extract the complete ordered PlayerJoin field schema. Then trace the production custom RUDP registration/handler separately from the RobotClient stress-test path. Do not fabricate cmd=101 or Unity ObjectSpawn/Owner frames.


## V4 product-direction checkpoint — 2026-12-30

The user's explicit direction is to restore a complete playable 1.39 offline experience by reusing/converting Smokey 2022's proven logic where compatible, not to port a broken shell or rebuild everything from scratch. Keep the 1.39 visual identity and unique Zombie PvE / Death Uprising mode. Recovered Smokey Go match-server maps already identify BR/CS/training bot systems and match-result/rank settlement; adapt those behaviors through verified 1.39 schemas rather than copying 1.70 packets/binaries. Priority: guest account + persistent profile; 1.39 local-player waiting-island spawn/camera; BR bots and full results; CS rounds/bots; profile progression/rewards/skins/gacha/incubator; then Zombie PvE and optional training. PC kit is development validation only; final runtime is standalone offline. See the latest matching section in `LOCAL_MATCH_PROGRESS.md` for details and caveats.

At V4 checkpoint, branch HEAD before these handoff updates was `4c7efb665745a7d413f567e7d2ef333274a817dc`; protocol workflow #441 passed. The new product-direction ledger update follows in the next commit. Recheck HEAD/checks before coding.


## Latest Smokey conversion map — 2026-12-30

Inspected artifact `18201925932` from workflow `52655502619`. Both Smokey ABIs now have recovered Go match-server function RVAs for BR bot spawn/join/equipment/AI/relay/loot, CS spawn/round reset/AI/relay, training bots, PlayerJoin serializer, rank points, match result publication and local result persistence. See the latest detailed ledger entry for the ARM64 and ARMv7 RVA table. Treat these as library RVAs, not runtime addresses; never mix ABIs. This gives us a concrete reuse/conversion map, but 1.70 packet formats must still be translated through confirmed 1.39 serializers.

Immediate focus: compare Smokey's PlayerJoin schema with 1.39's nested PlayerJoin records and resolve the 1.39 serializer virtual slots; keep local-player Unity spawn/ownership/camera as the waiting-island acceptance gate. The user reaffirmed the overall goal: fully playable 1.39 offline restoration, retaining 1.39's UI/skybox/CS/Zombie PvE identity while reusing Smokey logic where compatible. Guest account/persistent profile -> waiting-island spawn -> BR bots/results -> CS -> account progression/cosmetics/gacha -> Zombie PvE; training is optional later. PC kit is dev-only, not a final runtime dependency.


## V5 handoff — first-install guest login and 1.39 mode menu are gate one (2026-12-30)

User clarified that Training does not exist in the 1.39 target; it is not a required mode or milestone. Smokey training routines may remain research references only. Do not add Training to the 1.39 menu.

Priority order is now explicit: first fix the first-install offline login/network-error path and reach the real 1.39 main menu with the intended mode list; only then proceed to waiting-island character/camera, full BR/CS matches, and Zombie PvE completion. The first gate requires guest registration/login accepted by the client, nickname/profile persisted across force-stop/relaunch, and the actual 1.39 menu exposing and routing Classic BR, Ranked BR if present in this 1.39 build, Clash Squad, and Zombie PvE / Death Uprising. A rebuilt APK that still shows a network error, or an unmodified client shell, does not pass.

Current evidence: local endpoint rewrites and profile scaffolding exist in srv_139.py, but OAuth currently replays captured token strings with adjusted expiry fields; this is not a fresh durable guest identity and end-to-end login remains unproven. HTTP routing is still largely path-based. The current verified mode metadata tuples are Classic BR (1,1,1), Clash Squad (1,15,1), and Zombie PvE (6,101,1); Ranked's exact 1.39 tuple remains unverified. See the new first-gate sections in docs/server/139_ACCEPTANCE_SCOPE.md and docs/server/LOCAL_MATCH_PROGRESS.md.

Immediate technical task: trace the first-install HTTP/OAuth -> MajorLogin -> GetLoginData request sequence against the actual 1.39 capture and client response handling; identify the precise request or returned field that triggers the network/login error. Replace static captured identity replay with per-install local guest identity and durable profile state. Keep the client UI and mode list original; don't invent Ranked metadata. Then validate clean-install login/menu on a compatible device with external connectivity disabled. No device pass is claimed yet.


## V6 handoff — Gate 1 guest account implementation landed (2026-12-30)

The first gate is still first: clean install -> local guest grant/inspect -> MajorLogin/GetLoginData -> original 1.39 name creation -> real main menu/mode routes. Training is not part of 1.39.

New implementation: `docs/server/guest_accounts.py` is packaged in app.imy by `docs/server/build_139.py`. It writes generated UID/open ID/access/refresh credentials and expiries into the same `privateparty-profile.json` used by profile state. Grant is idempotent; inspect validates only the stored unexpired access token and returns JSON; captured OAuth grant/inspect fixtures and timestamp-refresh logic are removed from runtime. MajorLogin now rewrites UID and replaces the captured field-8 session JWT with a locally generated per-account HS256 JWT; GetLoginData rewrites UID and nickname, leaving first-install nickname empty. PlatformRegister persists name into the same file.

PC smoke test `tools/test_139_guest_login.py` passes through grant, valid/invalid inspect, MajorLogin identity/session token, nickname and purchase-state persistence, then fresh-store relaunch continuity. Protocol CI run #462 passed (42 server regression tests + 5 UNet tests + 2 analyzer tests + compile checks + smoke script).

Caveats: this is PC/code-level proof, not device proof. The generated session JWT uses a per-install local signing secret; client acceptance is unknown until device validation. The purchase persistence helper is tested but the actual 1.39 in-game purchase endpoint has not yet been identified/wired. Verify real first-install request ordering/token placement and client response acceptance before claiming Gate 1 passed.

APK workflow changes now package the account module and upload the signed APK as a workflow artifact. Build runs #19 and #20 were pending at the time this handoff was written; previous runs reached signing but failed optional release upload with HTTP 404. Check latest run/artifact status next. Then continue with actual first-install login/menu verification, not waiting-island work until Gate 1 passes.


## V7 handoff — real OAuth HTTP shapes and GetLoginData gate (2026-12-30)

Gate 1 now has HTTP-level regression coverage for the observed 1.39 client shape. Grant POST accepts form-encoded uid, password, response_type=token, client_type=2; empty, new, and legacy numeric UID hints are treated as hints only and never adopted. It always generates a fresh local UID/open ID and returns only the expected grant JSON fields. Inspect accepts /oauth/token/inspect?token=..., validates only the locally persisted unexpired token, returns the expected inspect JSON fields, and rejects unknown tokens with JSON 401.

The test also verifies MajorLogin account/session response and GetLoginData's top-level + nested UID rewrite, blank nickname on first install, and saved nickname after name creation. Latest protocol CI run #472 passed 43 server tests, 5 UNet tests, 2 analyzer tests, compile checks and the guest-login relaunch smoke test.

Training does not exist in original 1.39; it is excluded from this restoration and mode-list scope. The next step is finish candidate APK CI, then validate the actual first-install request order and local session JWT acceptance on-device. After first menu, identify the actual 1.39 mode list and mode-selection routes from the original client/captures. Keep Smokey Training as reference-only, not a 1.39 feature.


## V8 handoff — captured 1.39 mode list identified (2026-12-30)

The captured GameOpeningInfoRes mode-name list contains exactly three entries, repeated identically in two notifications: ID 1 `MODO CLASSICO` (Classic BR), ID 15 `Contra Squad` (Clash Squad), ID 101 `Revolta Mortal` (Zombie PvE). These IDs align with independently decoded request/notification tuples. The field mapping remains a candidate until the 1.39 ValueMember/runtime probe confirms the exact property tags. No separate Training or Ranked row was observed; do not add Training. Ranked may be a Classic sub-selection but is not established as a separate menu entry.

Analyzer/test: `tools/analyze_139_game_opening_replay.py` and `tools/test_139_game_opening_replay.py`. Workflow #186 uploaded artifact `139-mode-capture-data` (ID 18208212924) containing `game_opening_mode_candidates.json` and mode stream data. The regression test now runs in protocol CI and the mode-stream workflow.

Continue first-install Gate 1 validation and make the client accept the local session. In parallel, use the mode list above to trace each of the three actual 1.39 buttons to its matching local route; Classic BR and Clash Squad use PvP waiting-island flow, while Revolta Mortal uses direct PvE flow.


## V9 handoff — embedded guest account module fixed in candidate APK (2026-12-30)

Important audit finding: incremental candidate #144 omitted guest_accounts.py, so do not use it. The packaging updater now embeds guest_accounts.py, and the APK verifier makes it mandatory. Regression test covers the updater adding the module.

Candidate #148 succeeded end-to-end and contains guest_accounts.py inside assets/chaquopy/app.imy (7,319 bytes; SHA-256 470b419141376ec63bed1f67c9f1e83c82fa9034c68e59b7eb3a6c15bfa21028). Artifact ID 18209660010; signed APK SHA-256 a9da06bce269b3c2184d03811a7e88920c43c04e9564bc1875762aba97b9698b; 788 MiB. v1/v2/v3 signatures pass. Run #148: https://github.com/akshathgaming198028-cell/PrivateParty/actions/runs/52673328532

The APK only contains armeabi, armeabi-v7a and x86 native libraries; it has no arm64-v8a. It cannot run on a 64-bit-only Android device. Device validation needs a 32-bit-compatible device; don't direct the user to install on their 64-bit-only M56.

Latest known passing protocol CI #478: 43 server tests + 2 updater tests + 5 UNet tests + 2 analyzer tests + compile + guest login persistence smoke test. New mode-label test had a double-escaped frame magic bug, fixed in commit 22e26661a8a434e192f103bc30af964f7812683e; verify the next run.

Continue first-install client validation only on compatible hardware, then trace actual menu mode selection for MODO CLASSICO / Contra Squad / Revolta Mortal. Do not add Training.


## V10 handoff — all three 1.39 mode routes paired to captures

Mode-stream workflow #190 passed and uploaded safe schedule summary artifact 18209541031. It pairs the three GameOpeningInfo labels to actual request/success metadata:
- 1 MODO CLASSICO → (map 1, game 1, match 1), success notification at 15.256s, 777 bytes, 22 scheduled frames.
- 15 Contra Squad → (1,15,1), notification at 72.995s, 772 bytes, 32 frames.
- 101 Revolta Mortal → (6,101,1), notification at 73.045s, 775 bytes, 32 frames.
Each schedule includes one ACK and the repeated status frames before the success notification. UDP stream routing is PvP waiting/battle for Classic and CS, direct PvE for Revolta Mortal.

Caveat for quick matchmaking: the current implementation replays captured timing, so CS and Zombie may wait roughly 73 seconds before success. That is faithful to capture but not quick. Once Gate 1 is device-validated, inspect 1.39 status-message handling and compress the schedule only with evidence that the client accepts the faster cadence.


## V11 handoff — captured post-auth HTTP order

Retained lobby HAR analysis #7 (artifact 18208427991) contains 72 entries. The post-auth lobby sequence begins POST /MajorLogin (762-byte body, 629-byte protobuf response), POST /GetLoginData (762-byte body, 296-byte protobuf response), POST /LoginGetDesc, GET /LoginGetProfile, POST /LoginGetSplash, POST /LoginGetBroadcast. MajorLogin and GetLoginData handlers are now covered with the captured 762-byte request size and Authorization header in the HTTP tests.

Important gap: this HAR contains no /oauth/guest/token/grant or /oauth/token/inspect entries, so it does not prove the guest OAuth request order or exact body/query. Those are covered against the handoff-supplied shape only. Also, HAR CDN paths show 1.39.5 while the rebuilt APK is 1.39.0, so treat this as protocol-shape evidence, not exact-build validation. Next: identify where the actual 1.39.0 client performs guest OAuth (likely outside this retained lobby HAR), then confirm first-install order and session acceptance on a compatible device.


## V12 handoff — name creation now tested through HTTP

Protocol CI #493 passed the expanded HTTP suite. The first-install test now posts a protobuf-shaped PlatformRegisterReq (nickname field 1, avatar ID field 5) to the candidate /PlatformRegister route, checks the success response, then confirms the next 762-byte GetLoginData response contains the saved nickname. This tests the actual local HTTP handler and shared account file, not just a direct persistence helper.

Caveat: the HAR did not capture PlatformRegister, so the path itself is still a candidate pending device/native call-path confirmation. First-install client acceptance of the local JWT and OAuth grant/inspect order also remain device/trace gates.


## V13 handoff — MajorLogin JWT schema matched to target APK

Compared captured field-8 JWT claim keys/types. The observed set includes head_pic and client_version, but no open_id (open_id remains in local account and OAuth grant/inspect JSON). Added head_pic to the local token and aligned client_version from 1.39.5 to the actual rebuilt APK's 1.39.0. Smoke test CI #497 passed. This is structural alignment only; client signature/claim acceptance is still unproven until device trace.


## V14 handoff — complete OAuth response schemas restored

A field-name/type-only inspection of the captured OAuth response fixtures showed extra fields beyond the shorter Claude checklist. Grant now returns the full captured shape: code, uid, open_id, access_token, refresh_token, expiry_time, refresh_expiry_time, expires_in, token_type, main_active_platform, platform, create_time, scope. Inspect returns expiry_time, uid, open_id, main_active_platform, app_id, platform, create_time, scope, login_type, login_platform. Local store already has these fields; only the response projections needed restoring. Tests now assert exact sets. Never output captured token values.


## V15 handoff — current complete APK artifact

Latest successful full candidate is run #155 (commit cb81b9f279abb12cd1718dea897fbb2a884da396), artifact ID 18209366490. APK SHA-256 ddabe0ead0604970c0fb7438d7d6ca7bb4c45ce1f6af4951a5ba01ce401d691b, size 788M; v1/v2/v3 signature checks pass. Embedded manifest confirms guest_accounts.py (7,522 bytes, SHA-256 b2dd612d412bf4f2ee19aefd498f8e260099918c01659a3f7ba889cc029c89ef). It includes full captured OAuth grant/inspect response shapes and target 1.39.0 JWT claims.

A later run #157 failed at base download because the build139 release asset was absent. Incremental workflow now prefers a successful build-139 workflow artifact and uses the release asset only as fallback; run #159 is checking this fix. Run #155 is still the latest completed full APK artifact.


## V16 handoff — captured login tokens removed from generated APK data

The runtime reply generator now strips all `/oauth/*` fixture routes and blanks the captured JWT payload in `POST /MajorLogin` field 8. The original field remains empty so srv_139.py can insert the new per-account JWT. It fails the build if any JWT-like `eyJ` remains in HTTP reply payloads. Raw `docs/server/replies.json` stays intact for research; only generated `replies_data.py` is sanitized. Both base and incremental build workflows use the new generator.

Protocol CI #521 passed: 43 server tests, 2 updater tests, 1 token-sanitizer test, 1 mode-label test, 5 UNet tests, 2 analyzer tests, compile and guest-login smoke. Do not use candidate #155 because it predates runtime-fixture sanitization. Candidate #169 is currently through signing/verification and awaiting artifact upload; verify its manifest and SHA before handoff.


## V17 handoff — sanitized candidate #169 ready

First fully sanitized candidate #169 completed successfully: run ID 52676010338, commit 1c73075862f1d0ac938244cdc586a68c6cfe4158, artifact ID 18209691818. APK SHA-256 960e44532dcf5a6cbf70e11a669c2e281e2dee49e3a916a33b072c2f266eec3a; 788M; v1/v2/v3 signatures pass. Embedded manifest confirms guest_accounts.py and sanitized replies_data.py. Build log: 2 captured OAuth fixtures filtered; captured MajorLogin field-8 JWT cleared before packaging. Protocol CI #521 passed the full current test set.

Important: this is not yet device-verified. OAuth grant/inspect are absent from retained lobby HAR, local HS256 session JWT acceptance is unknown, and PlatformRegister's exact endpoint path is not captured. A 64-bit-only Android device cannot run this APK because the native libraries are armeabi, armeabi-v7a and x86 only; the M56 is not a valid test target. The exact device check must be on 32-bit-compatible hardware: first install → grant/inspect → MajorLogin → GetLoginData → name creation → lobby with MODO CLASSICO / Contra Squad / Revolta Mortal.


## V18 continuation pointer — current next checks (2026-12-30)

Current branch HEAD at this checkpoint: `b4544c35dab29cf0a8f80b71117f173765ecab78`. Latest complete sanitized APK is still run #169 / artifact 18209691818. Protocol CI #526 passed on the previous docs-only checkpoint; run #528 is queued for the added mismatched-open_id PlatformRegister rejection test. Native metadata/string scan workflow #147 is in progress and should clarify login/account class names and whether `/PlatformRegister` appears as a literal. Continue from these runs; do not rebuild unless runtime source changes. Do not use candidate #155; it predates fixture sanitization.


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


## 2027-01-01 — Build #55 profile candidate is ready for device validation

Build #54 device result: local ownership is confirmed. The local character spawns, camera follows, and touch controls respond. Captured profile/replay remains: NeymarBBJr, Hayato, default-looking clothes, vest, MP5/bat/USP, automatic shots/kills/magazine changes, then return to main screen. Do not revisit the old UID mismatch as the active blocker.

Build #55 now rewrites only command 101 using the saved local profile (nickname, avatar ID, clothes IDs) while retaining the authenticated MajorLogin UID, QWi, commands 107/143 and Step 1 +3000 ms. The default avatar fallback is 102000004; default local clothes are [0,0,0,0]. Skin color remains 5; skill list remains captured because no local skill-selection state exists yet.

Build #55 passed:
- Protocol tests #592.
- Full APK build #55.
- Real direct-PvE command-101 dry-run #40 (one command 101; 22 command 107 and 9 command 143 untouched; CRC7/TEA checks passed).

APK artifact: Barbosa139-srv-55, ID 18389055969, ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337.
Signed APK SHA-256: 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c.
Release: https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/build139/Barbosa139-srv.apk.

Next: test Build #55, send srv139.log, confirm saved nickname/Adam/clothes and that camera/controls remain. Only after that, map shot/reload/ammo/kill messages and match termination; no gameplay logic changes yet.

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


## 2027-01-01 — Latest checkpoint: Build #54 confirmed; Build #55 pending device test

Build #54 device test confirms local ownership, camera follow and responsive touch controls. The captured match profile remains visible (NeymarBBJr/Hayato, captured clothes/vest); recorded fire, ammo, damage and zombie kills continue independently of the user's live inputs. This is expected from the current replay architecture.

Build #55 changes only command-101 profile fields to the persisted local nickname, avatar (Adam fallback 102000004) and clothes. Current session UID, QWi 16777217, commands 107/143 and Step 1 +3000 ms remain unchanged. Test #592, dry-run #40 and full APK Build #55 passed. Artifact ID 18389055969; ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337; signed APK SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c. Device test pending.

The direct Zombie PvE message map is in `docs/research/139-pve-gameplay-message-map.md`. Inputs: 104/105 fire, 133/134 reload, 253 PvE damage; ammo state: 207; damage feedback: 432; AI death: 419; round: 431; match end: 103. The captured command-103 result is TimeOut (enum 3), and it arrives 12.8 seconds before the stream's final packet. No gameplay logic has been added.

Next: test Build #55 and provide srv139.log. Then design the local authoritative PvE state engine; do not start gameplay implementation until the profile test is confirmed and the user authorizes that phase. Preserve +3000 ms Step 1 and command-101 ownership/QWi invariants.


## Latest UDP diagnostic checkpoint — 2027-01-01

- The current priority before ammo work is to validate UDP ping and reliable ACK behavior.
- Exact 1.39 metadata confirms C2S_UDP_Ping_Req / S2C_UDP_Ping_Res each carry Int32 SendTickCount; client callback RVA 0x00AEAFE4 still needs its RTT instructions disassembled.
- Server source previously had no cmd=3 echo. Commits 05644f26a3bc896aee721a9acada6455ef65dcd3 and bbcd00585d2155ed39306d8720f5786854323a5f add live echo, ping/heartbeat timing logs, reliable ACK/expiry counters, and suppress stale replayed cmd=3 responses. No gameplay state or replay timing changed.
- Missing cmd=3 echo is the leading concrete suspect for 999+; replay bursts remain a possible secondary contributor, not yet ruled out.
- Test run 53117360131 passed on the first patch; follow-up test 53117480459 and newer candidate builds are in progress. No device match log exists yet.
- Do not start ammo testing until a match log provides cmd=3 send/echo evidence and final reliable ACK counts. See docs/research/139-udp-ping-rtt-ack-diagnostics.md.

## Immediate continuation — ping candidate ready

Install/test the incremental ping-response candidate from workflow #201 (run ID 53117480500), artifact `legendary-barbosa-139-match-replay-candidate`, APK `Barbosa139-match-replay-candidate.apk`, SHA-256 `b915281045f8b334d76f1d8c5ed9457fea59bcd29b8c73a694dc053ad7fdaac9`. Artifact URL: https://github.com/akshathgaming198028-cell/PrivateParty/actions/runs/53117480500/artifacts/18393127627

The APK is based on Build #55 and CI says only app.imy was replaced. Ping echo/diagnostics changed; gameplay, ammo, profile, and Step 1 +3000 ms unchanged. One device match is needed. Compare cmd=3 client send count to `UDP PING cmd=3` lines (last bad match: 87 sends). Server turnaround is not RTT; read client-reported ping. Check reliable sent/acked/pending/expired. Ammo remains blocked.

Run #235 mapped response callback 0x00AEAFE4 to GCommon.PingCounter.PushPingPack(int) at 0x01A8C9B0. Run #236 is tracing PingCounter's RTT computation.


## 2027-01-01 — Resume after device-confirmed ping fix

User tested incremental ping candidate #201: client display is now ~17–18 ms (not 999+); device review reports 95 cmd=3 echoes and ~0.1–0.2 ms server turnaround. Ping fix is accepted; ammo investigation can proceed.

Reliable ACK diagnostics are emitted in `/sdcard/Android/data/com.tech.barbosa/files/srv139.log` and optionally `/sdcard/Download/srv139.log`: `UDP ACK cleared=...`, `UDP RELIABLE expired ...`, and `UDP <stage> replay finished ... reliable_sent/acked/pending/expired`. ACK lines currently appear only when an ACK clears >=1 sequence; the summary appears only after the replay sender finishes. User did not see the counters in the reviewed log, so treat actual ACK health as unverified until the full log confirms a replay-finished summary or further diagnostics are added.

Correction to command-101 records: profile rewrite decrypted payload length is 555 -> 554 bytes (one byte shorter); encrypted wire length remains 580 bytes, CRC7 changes and validates. Device accepted it.

Next work:
1. Finish exact one-shot validation and command-207 response contract before implementing ammo. Do not treat command 104 START_FIRE as a per-projectile event without evidence; it is a READY/FIRE state DTO.
2. Build only the smallest ammo candidate: one validated shot, one decrement, one cmd-207 response, suppress replayed cmd-207 only for that weapon. Preserve the ping fix, profile behavior and Step 1 +3000 ms.
3. Separately research Classic BR waiting-island and battle captures: count cmd-101 joins; decrypt and compare UID at offset 0, QWi 16777217, payload length and field layout against direct PvE. No BR build until the ammo device result is back and user confirms.

Run #236 (workflow 53148336261, artifact 18405203733, artifact SHA-256 551e5597acf263e60b5260eb9f7d9e6a1054ec2aa8d71b0a63155b82be24d998) closes client RTT calculation:
- command-3 response callback passes echoed SendTickCount to `GCommon.PingCounter.PushPingPack(int)` at RVA 0x01A8C9B0.
- PushPingPack rejects stale/out-of-order echoes, computes elapsed time from the client's current tick source minus echoed SendTickCount, converts to milliseconds, clamps against the configured ping maximum, then calls PushPingValue.
- PushPingValue updates the current ping and rolling aggregates/buckets (100–200, 200–300, 300–400, 400–500, 500+ ms). CurrentPingValue returns the current value while the configured sampling window remains valid, otherwise falls back to 100 ms.
- PingSent records the send tick and resets the last-response marker; the callback's echoed tick is therefore the input used for client RTT calculation.


## 2027-01-01 — Current ammo research gate (no candidate build)

Ping remains device-confirmed at ~17–18 ms with 95 cmd=3 echoes; preserve the ping fix, profile rewrite, and Step 1 +3000 ms.

Command 207 wire payload is 12 bytes: little-endian uint32 QWi at payload +0x00 (DTO object +0x08), weapon ID at payload +0x04 (DTO object +0x0C), clip count at payload +0x08 (DTO object +0x10). Samples decode to QWi=0 / weapon 100001 / clip 48 and QWi=0 / weapon 100009 / clip 20. Receiver PlayerNetwork.SyncWeaponAmmoInClip is RVA 0x0094F808; inventory helper _BB_wuZ.lu0080_Ek_l is RVA 0x01609608. No reserve-ammo field. Preserve observed QWi=0 unless routing evidence proves another value.

Still missing: exact client-side per-projectile validated-shot event and the data it checks. Do not use command 104 READY/FIRE state or per-frame PlayerNetwork.UpdateBehavior as a proxy. Focused disassembly extension commit: a91159d17ac2fb8effe66c0a93b5b6ae4d962c99. No ammo build until this evidence is complete.

Terminology: Modo Classico / Classic mode / BR all refer to the same battle-royale mode and capture.
