# PrivateParty 1.39 — Zombie PvE weapon selection investigation

Date: 2026-12-31
Scope: Slice 1 only — Revolta Mortal (mode 101), Normal.
Build policy: no APK build or runtime implementation in this investigation.

## Device observation

**CONFIRMED — user report from run #39:** Run #39 passed installation/server startup checks. The three “unavailable” lines are gone. TCP schedules and UDP streams load for modes 1, 15 and 101. The user has not entered Revolta Mortal and has not tested gameplay. The only PvE menu interaction was tapping the weapon option.

**CONFIRMED — user-reported server log:** The client issued `POST /ChoosePVEPrimaryWeapon` twice after the PvE weapon-menu tap. The current server returned `UNKNOWN` / an empty reply for both requests. This is a real unhandled HTTP route in the local server. It does not, by itself, reveal the protobuf field layout or the client-required response.

## Requested protocol findings

| Question | Status | Evidence / boundary |
|---|---|---|
| Does the route get called from the PvE weapon menu? | CONFIRMED | User's run #39 action + server log: POST `/ChoosePVEPrimaryWeapon` observed twice after tapping the weapon option. |
| Does the current server handle it? | CONFIRMED: NO | User reports UNKNOWN / empty reply twice. Current `docs/server/srv_139.py` has no `ChoosePVEPrimaryWeapon` route string/handler in the checked branch file. |
| Exact 1.39 request fields and types? | UNRESOLVED | Must recover the 1.39 request DTO/ProtoMember metadata and the caller's serialization path. No field tags/types are established by the route name or empty server response. |
| Exact 1.39 success reply fields and types? | UNRESOLVED | Must recover the response DTO and client callback/acceptance logic. Do not return an empty body or guessed success protobuf. |
| Matching `zbi.pcap` message / sequence? | UNRESOLVED | Need identify whether this menu selection is represented in the capture's HTTP traffic, TCP, or custom direct-PvE UDP stream; correlate exact direction, payload and timing. Packet count/command IDs alone do not identify semantics. |
| Next PvE request after accepted weapon selection? | UNRESOLVED | Requires tracing the 1.39 success callback and the next outbound request/callsite, then correlating it with the capture. Do not guess that it is match-start, spawn, or a particular route. |
| Has PvE gameplay passed? | NO — NOT TESTED | User explicitly has not entered Revolta Mortal. Weapon-menu tap is the only PvE interaction. |

## Required evidence collection

1. In exact 1.39 metadata, locate the request and response types referenced by `ChoosePVEPrimaryWeapon`; record TypeDef indices, field names/types/ProtoMember tags and method RVAs.
2. Trace the UI/controller button handler to the request constructor/serializer and the HTTP/transport invocation. Record the actual path, HTTP method, headers and encoded body shape without exposing live tokens.
3. Trace the response callback and its success/error branch. Record all required response fields, defaults, enum values and state changes.
4. Search the 1.39 `zbi.pcap` for the corresponding user-action sequence. Determine whether the weapon-choice request appears there; if absent, explicitly classify it as an HTTP flow not represented by that capture. Do not force-match unrelated UDP IDs.
5. Follow the success callback to the next outbound request or transition. Confirm the next step from both client call graph and capture ordering if captured.
6. Add a golden request/response fixture and route test only after the schema is established. No APK build until the Slice 1 wire and PC gates are met.

## Evidence discipline

- `PVEAISpawnPoint` and `AISpawnInfo` are relevant 1.39 PvE class leads for spawn/state research; their addresses and connected methods still require exact metadata/disassembly verification.
- `zbi.pcap` is the source for observed direct-PvE stream sequencing/timing, not proof that a particular command ID means “weapon selection”.
- Smokey is not a Zombie PvE reference; its BR/CS bot logic and Training behavior are excluded.
- Keep all conclusions scoped to 1.39 Revolta Mortal mode 101, Normal.
- No route behavior, request fields, reply bytes, or next-step request should be invented.

## Current conclusion

The immediate defect is confirmed: the local server does not answer the client's `POST /ChoosePVEPrimaryWeapon` call. The correct fix is blocked on the exact 1.39 request/response contract and the success callback's next transition. This checkpoint records the observed failure without fabricating a reply or claiming a gameplay pass.


## 2026-12-31 — 1.39 request DTO recovered from run #44 metadata

New evidence source: successful analysis run #44 (ID `52778899594`), artifact `139-feature-method-decompilation` (ID `18253196056`, SHA-256 `2e8231c3ef404573e1ad9ff439d86d332bdebae57a108692f7e05631a5d54112`), generated from exact 1.39 metadata/disassembly.

**CONFIRMED request DTO identity and fields**
- TypeDefIndex 5233: `CSChoosePVEPrimaryWeaponReq`, marked `ProtoContract`.
- `primary_weapon_id`: UInt32; backing field offset `0x08`; getter RVA `0x02575A30`; setter RVA `0x02575A38`; ProtoMember custom-attribute generator at `0x0041B3E8`.
- `group_id`: UInt64; backing field offset `0x10`; getter RVA `0x02575A40`; setter RVA `0x02575A48`; ProtoMember custom-attribute generator at `0x0041B3FC`.
- Caller: `UIModelPVE.ChoosePVEPrimaryWeapon(UInt32 weapon, UInt64 groupid, Boolean showTips, UInt32 httpOption)`, RVA `0x01564AC0–0x01564D4C`.
- Callback: `UIModelPVE+<ChoosePVEPrimaryWeapon>c__AnonStorey0.<>m__0(HttpErrorCode, Object)`, RVA `0x01565B5C–0x01565DB8`.
- Metadata also contains the string literal `PVEPrimaryWeapon` at VA `0x02E14C88`.

**Still unresolved**
- The numeric ProtoMember tags have not yet been decoded from the two custom-attribute generator bodies. Their generator addresses are now included in the analysis target script.
- The callback's response object has not yet been identified as a concrete response DTO; its success/error behavior and required response fields remain unresolved.
- The next outbound request/state transition after an accepted response remains unresolved.
- The request DTO proves the two semantic fields, but does not yet prove exact serialized bytes, HTTP headers, or whether additional transport metadata is added outside the DTO.

Analysis target updates:
- `657809e5cd8a64e1b57b17b75603c142d8e3a70e` adds the whitelist string-distance method to the focused disassembly target set.
- `9440d6a94e8f2c23057893793bc2365d4e1fff2c` adds the PvE weapon caller/callback, request accessors, and ProtoMember generator addresses.
- No new workflow run or APK build is claimed by those target-list commits.

The earlier route observation remains unchanged: the user's run #39 log showed two `POST /ChoosePVEPrimaryWeapon` calls and the local server returned UNKNOWN/empty replies. No gameplay test has occurred.


## 2026-12-31 clarification — main-weapon-only pre-match selection

User clarification for Slice 1:
- The menu selects **only the main weapon**. The mode has three weapon slots total: selected/default main weapon, fixed bat melee, fixed USP sidearm.
- MP5 is the default main weapon. Other owned main weapons can be selected from the Special tab or Character tab.
- Round one begins with the player spawning in a graveyard on the dedicated PvE map.
- Do not model the bat or USP as extra selectable requests, and do not introduce a four-slot loadout.

## Re-audit of exact 1.39 evidence (run #44 artifact)

The run #44 artifact `139-feature-method-decompilation` (ID `18253196056`) was downloaded and its actual contents inspected. It contains `types.cs`, `metadata.json`, `login-method-report.txt`, and a disassembly report focused on login/graphics/spawn targets. It does **not** contain the machine-code disassembly of the weapon caller, callback, or ProtoMember attribute generators. Therefore the following distinctions are important:

### 1. Request fields and tags

**CONFIRMED:** TypeDefIndex 5233 is `CSChoosePVEPrimaryWeaponReq`, marked `ProtoContract`. It has:
- `primary_weapon_id`: UInt32, backing field offset `0x08`, getter RVA `0x02575A30`, setter RVA `0x02575A38`.
- `group_id`: UInt64, backing field offset `0x10`, getter RVA `0x02575A40`, setter RVA `0x02575A48`.

**NOT YET CONFIRMED:** Numeric protobuf tags. The generated `types.cs` output displays `[ProtoMember]` but omits constructor arguments. `metadata.json` lists ProtoMember custom-attribute generator addresses `0x0041B3E8` and `0x0041B3FC`, but run #44's artifact does not include their function bodies. Do not label these tags as decoded or invent values. The focused analysis target script includes both generators for the next exact disassembly pass.

### 2. Meaning of group_id

**CONFIRMED:** `ChoosePVEPrimaryWeapon(UInt32 weapon, UInt64 groupid, Boolean showTips, UInt32 httpOption)` takes the group ID as a separate caller-supplied parameter; the request DTO carries it as UInt64.

**INFERRED, not proven:** It is likely tied to the character/avatar grouping context rather than the three weapon slots. Nearby 1.39 PVE model methods include `AvatarDefaultWeapon(UInt32 avatarId)` and `AvatarAssociatedWithDefaultWeapon(UInt32 weaponID)`; `CSSharedAvatarData` has a `pvePrimaryWeapon` field. This is suggestive of an avatar-associated default-weapon mapping, but does not prove that `group_id` itself is an avatar ID. It could still be another grouping key. Need caller argument provenance and the request method body before naming it character-group or loadout-group.

### 3. Response handling

**CONFIRMED:** The callback is `UIModelPVE+<ChoosePVEPrimaryWeapon>c__AnonStorey0.<>m__0(HttpErrorCode errorCode, Object res)`, RVA `0x01565B5C–0x01565DB8`. Its metadata signature accepts a generic `Object` response parameter.

**NOT YET CONFIRMED:** Whether the callback checks only `HttpErrorCode`, casts `res` to a specific generated response DTO, reads response fields, or updates local selected-weapon state. The actual callback body is absent from run #44's artifact. Therefore we cannot say that a generic success is sufficient. For a faithful server, the response must match the exact transport/client callback contract; the concrete type and fields need the callback disassembly. Do not assume an empty body or generic success response is accepted.

### 4. Saved account source

**CONFIRMED:** The 1.39 account/backpack response model `CSGetBackpackRes` exposes `selected_items` and `items`. `SelectedItems` includes `pve_primary_weapon_skin`; `CSSharedAvatarData` includes `pvePrimaryWeapon`; the PVE model exposes `PrimaryWeapon()`, `AvatarDefaultWeapon(avatarId)`, `CurrentAvatarDefaultWeapon()`, `AllPVEWeapons()`, and `WeaponIsUnlock(weaponID)`.

**INFERRED:** The UI's owned-weapon choices and current/default PVE main weapon are derived from account/backpack/shared-avatar data, not hardcoded as an arbitrary server-side MP5 selection. The server can persist the selected main-weapon ID and return account-owned inventory/selection data. However, exact dataflow from the saved account to the argument passed into `ChoosePVEPrimaryWeapon`, the exact MP5 numeric ID, and the meaning/source of `group_id` are still not proven by the available artifact.

### Next exact evidence required

- Disassemble `UIModelPVE.ChoosePVEPrimaryWeapon` and its callback.
- Disassemble ProtoMember generators at `0x0041B3E8` and `0x0041B3FC` to recover numeric tags.
- Trace the call sites from the Special and Character tabs to identify where `weapon` and `groupid` originate.
- Trace `PrimaryWeapon`, `CurrentAvatarDefaultWeapon`, `AvatarDefaultWeapon`, `AllPVEWeapons`, and `WeaponIsUnlock` to the account fields.
- Keep all findings within Zombie PvE Slice 1. No build or implementation is authorized by this investigation checkpoint.


## 2026-12-31 — Run #181 pre-match weapon request capture

**Run/artifact provenance**
- Incremental candidate workflow run **#181**, run ID `52883019411`, source commit `cb0b96d0e65ac9c7962e101f2846cbcb6d2e9066`.
- Artifact: `legendary-barbosa-139-match-replay-candidate`, artifact ID `18295138586`.
- GitHub artifact digest: `sha256:0d9af5ffb5a9cc4590c3cce716992dd6e89ea3b1035089baa14cf3447b165aa0`.
- Workflow completed successfully. The digest is GitHub's artifact ZIP digest; it is not a separately computed digest of the installed APK.
- Device observation supplied after the run: Xiaomi Pad 6, one MP5 tap; request observed on repeated taps. This is a pre-match Zombie PvE menu action, before matchmaking or character spawn.

**Captured request**
- Path: `POST /ChoosePVEPrimaryWeapon`.
- Body: `08 c2 ff c4 b0 03` (6 bytes).
- Protobuf decode: `08` = field number 1, wire type 0 (varint); following varint decodes to decimal `907100098` = `0x36113FC2`.
- No second field or other field is present in this six-byte body.

**Field identity**
- **CONFIRMED:** field 1 is `primary_weapon_id`. Exact 1.39 TypeDefIndex 5233 `CSChoosePVEPrimaryWeaponReq` declares `primary_weapon_id: UInt32` and `group_id: UInt64`; this matches field 1's varint encoding and the field-1 request observation. The type/member evidence is from the run #44 exact-1.39 metadata already recorded above; the observed wire tag/value is from the run #181 device log supplied by the user.
- **CONFIRMED as device-action correlation, not independently as a static game-data lookup:** the user reports this exact value was emitted by the client after tapping MP5 in the Zombie PvE menu. Therefore `907100098 (0x36113FC2)` is the client ID used for the MP5 tap in this tested build/menu.
- **NOT YET CONFIRMED from an independent 1.39 weapon catalogue/data-table source:** no extracted source row or static mapping from `0x36113FC2` to the display name `MP5` has yet been located in the checked repository evidence. Do not describe this as a separately code-proven catalogue mapping until that row/table is recovered.

**Absent group_id**
- **CONFIRMED:** field 2 (`group_id: UInt64`) is absent from the observed request. The entire request contains only field 1.
- **NOT CONFIRMED:** absence does not by itself prove “default character”. For protobuf, an omitted scalar may mean its default/zero value or that the sender did not populate it; it does not identify the semantic meaning of that default.
- **NOT CONFIRMED:** `group_id` is the avatar ID. The earlier nearby avatar methods and the Eve-unlock observation are suggestive context only. The caller's argument provenance and the exact field consumer still need disassembly. Do not equate `group_id` with Eve/Adam/avatar ID.

**Response callback**
- **CONFIRMED:** client callback metadata is `UIModelPVE+<ChoosePVEPrimaryWeapon>c__AnonStorey0.<>m__0(HttpErrorCode, Object)`, RVA `0x01565B5C–0x01565DB8`.
- **NOT YET CONFIRMED:** the callback's accepted `HttpErrorCode`, whether it casts/reads `res`, concrete response DTO, required response fields, and the exact local state update. The run #181 device request log does not include the callback body or response acceptance trace. The request bytes do not determine the reply contract.
- **Implementation consequence:** do not implement a guessed empty or generic success reply. Callback disassembly and a response-side device trace are still required.

**Eve / account unlock**
- **CONFIRMED from user-reported account observation:** this account's backpack reply shows `local_items=0`, `clothes=4`, and Adam as the only character; the device UI indicates Eve must be unlocked before MP5 is accepted.
- **CONFIRMED from exact 1.39 metadata already recovered:** `CSGetBackpackRes` exposes `items` and `selected_items`; `CSSharedAvatarData` exposes `pvePrimaryWeapon`; `UIModelPVE.WeaponIsUnlock(UInt32 weaponID)` exists.
- **NOT YET CONFIRMED:** which exact field or nested collection `WeaponIsUnlock` reads for character/avatar unlock status. `local_items=0` and `clothes=4` are counts/observations, not proof of the unlock storage field. The method body and the relevant character inventory DTO/field must be traced before naming the field.
- Do not conflate weapon ownership, character unlock ownership, and selected PVE primary weapon; they may be separate account fields.

**Next analysis-only tasks**
1. Recover the exact 1.39 weapon catalogue/data-table row for `0x36113FC2` and its MP5 display-name mapping.
2. Disassemble `ChoosePVEPrimaryWeapon` and callback; identify response DTO and success criteria.
3. Trace the caller's `groupid` argument and all callers of `WeaponIsUnlock`; identify the exact Eve unlock field/collection and whether that check gates MP5 selection.
4. Trace account/backpack serializers for `items`, `selected_items`, character/avatar ownership, and `pvePrimaryWeapon`.
5. No APK build. Keep PvE Slice 1 first; do not start FPS-toggle work.

## 2026-12-31 — Backpack reply provenance and unlock trace queued

**Repository capture audit:** `docs/server/replies.json` contains one GetBackpack response entry: `POST /GetBackpack`, with declared body length **43,251 bytes**. There is no `GET /GetBackpack` entry in that file. This is important because the user described a captured GET reply while the checked-in 43,251-byte fixture is labelled POST; do not silently treat them as the same transaction or method. The local server's `POST /GetBackpack` response observation (`local_items=0`) is separate from the captured fixture and does not establish what the client-side unlock check consumes.

The 43,251-byte fixture was decoded structurally: top-level fields 1 and 2 are present, followed by **1,773 repeated field-3 nested records**. The nested record's numeric ProtoMember tags have not yet been fully verified, so no item ID is being labelled Eve and no ownership flag is being guessed from provisional field numbers.

**Exact 1.39 method metadata:** `UIModelPVE.WeaponIsUnlock(UInt32)` is at RVA `0x01565480–0x01565614`. Related methods and the data path were added to the focused Ghidra target set, including `UIModelPVE.PrimaryWeapon` (`0x01564908`), `AvatarDefaultWeapon` (`0x01564D4C`), `CurrentAvatarDefaultWeapon` (`0x01564EDC`), `AllPVEWeapons` (`0x01564FE8`), `AvatarAssociatedWithDefaultWeapon` (`0x01565614`), `CSSharedAvatarDataManager.FindAvatarDataByPVEWeapon` (`0x01E44248`), `UIModelInventory.RequestBackpack` (`0x01105D8C`), `UIModelInventory.UpdateBackPackInfo(CSGetBackpackRes, Boolean)` (`0x011087E4`), and avatar-backpack dictionary processing.

**Analysis-only workflow:** Run **#60**, ID `52896762622`, was triggered by target-list commit `20e0069cd284c2c5a5a189bafd9a4119774ef20e`. At this checkpoint the workflow has successfully installed Ghidra/PyGhidra, built Il2CppInspector, and downloaded the exact 1.39 native library + metadata; metadata generation is still in progress. It is not an APK build. Await its decompilation output before answering whether `WeaponIsUnlock` reads `CSGetBackpackRes.items`, `selected_items`, or a different avatar ownership structure.

**Current answer status:** Which HTTP method the client actually uses for the unlock source, Eve's exact item ID, and the owned marker are still **UNRESOLVED**. The 43,251-byte checked-in fixture is a POST response, not a GET response. No build started.


## 2026-12-31 — Run #60 attempt 2 result (still unresolved)

Run #60 (ID `52896762622`, attempt 2; job `163778027114`) is **completed/failed**, not successful. Ghidra/PyGhidra setup, Il2CppInspector build, and exact 1.39 binary + metadata download all completed. The job was cancelled during the **Il2CppInspector metadata-generation** step after the runner received a shutdown signal; the disassembly step and artifact upload were skipped. There are **no artifacts** for this run. This is an infrastructure/runner interruption, not a decompilation result. Do not infer any method behavior from it.

The workflow source was audited: it invokes `tools/disassemble_139_methods.py` only after Il2CppInspector has generated `build/metadata.json`, then invokes Ghidra using `docs/ghidra/139_feature_targets.txt`. The current disassembly script's explicit target list does not include the PVE `WeaponIsUnlock` chain; the Ghidra target file does include the PVE methods and protobuf accessor/generator RVAs. Therefore even a successful pass of the existing workflow would need its artifact checked to ensure the relevant method bodies and data-flow are actually present before making claims.

A previous non-PVE artifact (`139-resource-manager-decompilation`, artifact `18261747395`) was inspected; it contains only resource-manager disassembly and cannot answer the unlock question.

**Answers requested by Claude remain unconfirmed:**
- Which GetBackpack response `WeaponIsUnlock` reads: **UNRESOLVED**. The 43,251-byte checked-in fixture is labelled `POST /GetBackpack`; there is no GET entry in `docs/server/replies.json`. This capture label alone does not prove the client's active call path.
- Eve's inventory item ID and the owned marker: **UNRESOLVED**. No verified Eve record or verified ownership-field semantics have been extracted.
- Whether Eve must be added to starter inventory or ownership is checked elsewhere: **UNRESOLVED**. The local `local_items=0, clothes=4` observation is not enough to establish the client-side gate.

Next: replace/extend the analysis workflow so metadata generation can finish and the PVE method bodies plus required protobuf generators are emitted in the artifact; then trace the client call chain and decode the captured inventory against verified DTO tags. No APK build.


## 2026-12-31 — Diagnostic captured-backpack candidate #183

Implemented the one-shot diagnostic route requested for Eve's unlock investigation. The POST `/GetBackpack` handler now returns `lookup_http_response('GET', '/GetBackpack')` byte-for-byte instead of generating the local profile backpack. Because the capture table has no explicit GET entry for this path, the GET lookup resolves through the existing path fallback to the checked-in captured POST fixture. The fixture is exactly **43,251 bytes**. The handler logs `DIAGNOSTIC GetBackpack captured-inventory route ACTIVE bytes=43251` when the route is used. No other gameplay route was changed.

Updated the existing route regression test to assert the POST body is byte-for-byte equal to the captured GET-fallback body and exactly 43,251 bytes. The first build/test attempt used the earlier commit and failed because it still had the old local-backpack assertion; this was corrected in the test file. Protocol test workflow **#571** then passed, including the revised test. Incremental candidate build **#183** (run ID `52903648227`, head SHA `76803faf390891e550df3fa151d1bac508430798`) passed its syntax/protocol regression step and is currently in progress at **Download the existing integrated Barbosa build**. No artifact or SHA-256 is available yet; do not report a completed candidate until the run finishes and artifact hash is verified.

**Pad 6 validation required after artifact is available:** install the diagnostic candidate, open Zombie PvE weapon selection, tap MP5. If the Eve message disappears / MP5 is accepted, that supports the captured inventory being the relevant unlock source. If the Eve message remains, the ownership gate is elsewhere or the captured inventory does not satisfy it. This is a diagnostic result, not a final inventory design. No final Eve item additions yet.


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


## 2027-01-01 — Captured replay observation and next weapon-analysis checkpoint

User's Build #54 device test confirms that the local character is now spawned, camera-attached and controllable, but the direct-PvE gameplay state remains replay-driven. The user reports:
- NeymarBBJr name and Hayato avatar from the capture.
- Default-looking clothes and vest; MP5, bat and USP.
- Automatic firing, kills and magazine/reload changes continue while the user stands still; local input does not make shots affect the match state.
- The match later returns to the main screen; the trigger is not yet established.

Build #55 is deliberately limited to command-101 account-profile identity (nickname, avatar ID and clothes IDs). It does not change commands 107/143 or add gameplay input logic. See docs/research/139-command101-identity-check.md for serializer evidence and LOCAL_MATCH_PROGRESS.md for build identifiers/hashes.

Do not treat the MP5/bat/USP display as proof that the local weapon selection is being honored: the captured stream still contains gameplay actions and equipment state. The next research pass, after Build #55 profile verification, must identify:
1. Which 1.39 messages carry local shot/fire, reload, magazine/ammo and kill events.
2. Which client-to-server messages are required for those actions to count, and which server replies/state updates are expected.
3. Whether direct-PvE match termination is caused by captured stream exhaustion or a separate result/end notification the client waits for.

No new gameplay logic is authorized by this checkpoint.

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


## 2027-01-01 — Build #54 device result and PvE ammo/fire message findings

Build #54 device validation confirms camera follow and touch controls after the session-bound command-101 UID fix. The match still uses the captured profile (NeymarBBJr/Hayato) and replays captured shooting, magazine changes and zombie kills; live input does not change those outcomes. Build #55 is the profile-only candidate using the saved nickname, Adam avatar fallback and saved clothes; device test pending. Build #55 keeps UID/QWi, commands 107/143 and Step 1 +3000 ms unchanged.

Weapon/gameplay message map: command 104/105 = start/stop fire; 133/134 = start/stop reload; 253 = PvE hit/damage report; 207 = server ammo-in-clip update; 432 = PvE player-damage update; 419 = AI/zombie death; 103 = explicit match end. Full field offsets, counts, ARM addresses and remaining unknowns are in `docs/research/139-pve-gameplay-message-map.md`. No gameplay logic has been added.


## 2027-01-01 — Direct PvE message-map and serializer correction

The command-level findings and full field offsets are in docs/research/139-pve-gameplay-message-map.md. Commands 104/105 are fire-state input; 133/134 are reload input; command 253 is the detailed PvE hit report from NetworkAIPawn.TakeDamage. Command 207's handler resolves the player, then PlayerNetwork.SyncWeaponAmmoInClip passes the DTO's +0x0C and +0x10 uints to _BB_wuZ_lu0080_Ek_l at 0x01609608. Captured values strongly identify those as weapon ID and clip ammo (100001 / 48; 100009 / 20); no reserve-ammo field is present in the 12-byte DTO.

Command 105 has a confirmed 14-byte capture, while BDVMLj__Serialize writes 12 bytes. The final two bytes remain unresolved; do not assume padding. Command 419 is the AI/zombie death notification; command 107 is player death. Command 432 carries player QWi plus a damage amount in the captured 8-byte payload. Command 103 is the explicit match-end message: captured payload 03 02 00 means TimeOut (enum 3) plus secondary ushort 2; the server stream continues about 12.8 seconds after it. For a deliberate result, enum 1 is PVEWin and enum 2 is PlayerDead/loss.

Build #55 rewrites nickname/avatar/skin colour/clothes only. It leaves skills and weapon-skin pairs unchanged and does not modify the separate pve_primary_weapon/loadout selection. The PvE menu selects only the main weapon; bat and USP are fixed, MP5 is the default main weapon. MP5/bat/USP appearing in the match is not proof that local main-weapon selection was used. Details and limits are in docs/research/139-pve-gameplay-message-map.md.


## 2027-01-01 — Handler registration MethodInfo mapping closed (run #233)

The registration trace now maps command 103's MethodInfo pointer 0x02E00634 to UekDT_u_dyu0080wQUb at code RVA 0x00AC7FA8. Registration callsite 0x00AD8F94; delegate creation 0x00AD8F68. Command 133 maps to UekDT_u_au0081u007FW__F at 0x00AE3644; command 134 maps to UekDT_u__q_YstJ at 0x00AE11F8. The raw runtime delegate function-pointer table remains unresolved, but MethodInfo-to-code mapping confirms the handler identities.

Run #233: workflow ID 53113414574; artifact ID 18390799982; SHA-256 5095484bc936444da1d9638a79ba9ede374323cddf1593f8420b077c812abdd9. Static analysis only; no gameplay logic changed.


## 2027-01-01 — Build #55 device result: weapon appearance versus ammo source

Build #55 now shows the saved nickname JamesTasin and Adam avatar; camera and controls remain functional. The clothing list fell back to `[0,0,0,0]`, giving default/starter clothing. The user confirms ammo, kills, timer and HP continue ticking from the recording, while local shooting/reload do not affect them.

The visible MP5/bat/USP should not be attributed to the capture solely from appearance: existing 1.39 PvE menu research identifies MP5 as the default main weapon and bat/USP as fixed weapons. The command-101 profile rewrite does not carry the separate PvE main-weapon selection. Thus weapon appearance and the source of ammo updates are separate: ammo is definitely replayed via server command 207 in the current build. The exact selected-main-weapon request path remains a separate pre-match investigation.
