# 1.39 spawn / ownership / camera decompilation — Ghidra run #1

Date: 2026-12-31  
Workflow run: #1, run ID `52914251005`  
Artifact ID: `18308648263` (`139-spawn-method-decompilation`)  
Artifact ZIP SHA-256: `3479a8a5ce1906d35ad4c44c93945c712c068f417af92e9a20b4b72035a82cce`  
Decompilation text SHA-256: `c853cb01882eef214ca51fd581203c1c889a7c9c5080d044839cb5331c665c01`  
Input library SHA-256: `2c940d89b4ae6ca5e8733a3adc258fc63ececae384fdc8551cfe21508e50b011`

## Execution result

- Ghidra + PyGhidra installed successfully.
- Exact Research release `libil2cpp.v7a.so` downloaded successfully.
- The workflow made a temporary copy and XOR-decoded the ELF `.text` section using key `0x4B`; the source release binary was not modified.
- Ghidra emitted a decompiled body for **71/71** requested target entries. There were no `decompile failed` or `no function at this address` messages.
- **44/71** targets reported `mode-context reset skipped` because Ghidra found conflicting existing instruction context. This is a material quality limitation. The output is C-like Ghidra pseudocode, not recovered source, and several methods have unresolved PIC globals, indirect calls, or incomplete parameter/register recovery.
- The first pass therefore proves the native code can be XOR-decoded and decompiler output can be generated without the J7, but it does **not** yet prove the complete spawn/owner/camera chain.

## Per-target findings

### Native decryption path

- `ResDecryption_GetFileHash` @ `0x01AA2210`: body emitted (1,160 addresses); no mode-context warning, but pseudocode contains unresolved PIC/global references and shared runtime exception machinery.
- `ResDecryption_HashBlock` @ `0x01AA2698`: body emitted (524 addresses); mode-context reset skipped.
- `ResDecryption_HashFinalBlock` @ `0x01AA28A4`: body emitted (720 addresses); mode-context reset skipped.
- `ResDecryption_Decryption` @ `0x01AA2B74`: body emitted (1,496 addresses); mode-context reset skipped. The pseudocode includes a call to `0x01AA3720`, then a branch through `0x01029168`, followed by extensive runtime/array/exception handling. Its decompiler signature is inconsistent with the managed signature, and it does not yet reveal a trustworthy complete key/IV/decryption sequence. **Decryption algorithm remains unresolved.**
- `ResDecryption__cctor` @ `0x01AA314C`: body emitted (160 addresses); mode-context reset skipped; indirect calls unresolved.
- `Key_get_InitVectorKeys` @ `0x021F2280`: body emitted (176 addresses), no context warning. It obtains an object at `this+0x0C`, reads a function pointer from an object at `+0x54`, and invokes it. Exact key/IV bytes are not exposed by this body.
- `Key_get_Keys` @ `0x021F2330`: body emitted (2,080 addresses); mode-context reset skipped. Pseudocode calls helper `0x021F21C8` and `0x02618BE4`; helper bodies need a clean targeted pass.

### Production custom-UDP path candidates

- `UekDT_u_u0080qUe_u0081m` @ `0x00AD35C4`: body emitted (1,096 addresses), no context warning. The visible pseudocode is a virtual call through vtable offset `0x16C`; it does **not** identify the RUDP command-101 registration mapping. Handler-dispatch mapping remains unresolved.
- `PlayerNetwork_w_EKynB` @ `0x0094C728`: body emitted (2,848 addresses), no context warning. It has unresolved PIC globals and warnings for unreachable blocks. Visible operations include branches on a value equal to 1, reads around `this+0x0C` and `this+0x20`, and calls including `0x017C3B58`, `0x01F55524`, and `0x023B6C18`. The pseudocode does not recover the DTO field names/values or prove this method creates/registers the local player.
- `PlayerNetwork_EGHhYfA` @ `0x00953660`: body emitted (2,808 addresses), no context warning. It reads/writes around an object at `+0x0C), calls `0x019B75D8`, `0x023B6158`, `0x023E091C`, and `0x02335AE8`; decompiler register/argument mapping remains incomplete. Its role in spawn/ownership is not yet confirmed.
- `PlayerNetwork_InitProperties` @ `0x0094EB08`: body emitted (2,336 addresses), no context warning. The pseudocode contains an unrecovered indirect jump table at `0x01F55040`; no reliable owner assignment is identified.
- `PlayerNetwork_RSvOx_E` @ `0x009480D0`: body emitted (604 addresses), no context warning; role not yet established.

### Replication / registration

- `MatchGame_RegisterRepEntity` @ `0x01D09FD4`: body emitted (188 addresses), no context warning. The visible pseudocode is short: calls `0x024F77CC`, `0x024F77EC`, then `0x01D0A054`. This confirms the method entry/body is present, but indirect/helper semantics are unresolved; cannot yet say it registers the local player or which collection is updated.
- `MatchGame_UnRegisterRepEntity`, `MatchGame_GetRepEntity`, and `MatchGame_OnSyncReplicationData`: bodies emitted; mode-context reset skipped for all three.
- `MatchGame_OnSceneLoaded` @ `0x01D0921C`: body emitted (716 addresses), no context warning; needs focused call/field analysis.
- `ReplicationEntity_OnReplicationBind` @ `0x01AA2058`: body emitted (232 addresses), no context warning, but decompiler output is dominated by unresolved shared runtime/PIC helper logic. Bind semantics remain unconfirmed.
- `ReplicationEntity_InvokeInitialCallback` @ `0x01AA2140`: body emitted (56 addresses), no context warning.
- `COWReplicationEntity_IsLocalEntity` @ `0x017D8914`: body emitted (164 addresses), no context warning. The pseudocode contains `unaff_r5[4] = param_1`, calls `0x021F5128), and returns a value, but arguments are not recovered reliably; this is not enough to confirm the local-owner predicate.
- `COWReplicationEntity_RegisterEntity` @ `0x017D89B8`: body emitted (272 addresses); mode-context reset skipped. Visible pseudocode writes `piVar3[5] = iVar6` and calls `0x021F5128(..., 0xFFFFFF8C, ...)`; exact registration/event semantics remain unknown.
- `COWReplicationEntity_UnRegisterEntity` @ `0x017D8AC8`: body emitted (272 addresses); mode-context reset skipped.

### Player / camera

- `Player_get_MyFollowCamera` @ `0x008E77A0`: body emitted (320 addresses), no context warning. Pseudocode appears to use cached object references around offsets `this+0x5C`, `this+0x58`, and `object+0xAC`, including virtual calls at vtable offsets `0x324` and `0x31C`. This is consistent with a lazy/cached component getter, but it does not directly prove assignment of the local player's FollowCamera target.
- `Player_IsLocalPlayer` @ `0x008D5020`: body emitted (144 addresses), no context warning; pseudocode is a short unresolved virtual/runtime path, not enough to establish the custom-UDP ownership rule.
- `Player_CreatePlayer_1` @ `0x008D4D90`: body emitted (656 addresses); mode-context reset skipped.
- `CameraControllerManager_ChangeCamera` @ `0x017D0384`: body emitted (300 addresses), no context warning. It reads manager fields around `+0x50` and `+0x90), changes state through several calls, and writes manager fields around `+0x20`, `+0x24`, `+0x28`, and `+0x30`. It is a camera-switch path, but the target player assignment is not directly identified.
- `CameraControllerManager_GetCameraController` and `CameraControllerManager_Awake`: bodies emitted; mode-context reset skipped.
- `CameraControllerBase_LateUpdate` @ `0x017CFEDC`: body emitted (452 addresses), no context warning.
- All **27** metadata-listed `FollowCamera_*` methods were included and emitted bodies. However, **24** of those 27 had mode-context reset skipped. `FollowCamera_zn_F_NQ` @ `0x011DE874` emitted a body but context reset was skipped; its pseudocode includes calls at `0x024ECAA4`, `0x01ACA538), `0x008EAE68), and a virtual call at vtable offset `0x214`. The decompiler output does not yet establish the target Player assignment.

### Separate Unity HLAPI ownership candidates

These are **not evidence of the production custom-UDP mode-101 path**; they are kept as a separate comparison route.

- `NetworkIdentity_SetLocalPlayer` @ `0x00EEC710`: body emitted (208 addresses), no context warning. It visibly sets a byte flag at an identity-related object offset `+0x0C) and stores a controller/owner pointer through another object field at `+0x04). This is evidence that the Unity HLAPI local-player setup path exists in the binary.
- `NetworkIdentity_SetClientOwner` @ `0x00F067F4`: body emitted (84 addresses), no context warning. It creates a message-like object, writes a type value `2`, copies connection-related values, and calls `0x01C74ACC` / `0x01D26488`; this is an HLAPI owner-message path.
- `NetworkIdentity_AssignClientAuthority`, `NetworkIdentity_RemoveClientAuthority`, `NetworkIdentity_HandleClientAuthority`, `NetworkIdentity_SetNotLocalPlayer`, `NetworkIdentity_OnStartAuthority`, `NetworkIdentity_OnStopAuthority`, `ClientScene_CheckForOwner`, `ClientScene_OnOwnerMessage`, `ClientScene_OnClientAuthority`, `LocalClient_AddLocalPlayer`, and `NetworkBehaviour_OnStartLocalPlayer/OnStartAuthority`: bodies emitted. Several have mode-context warnings and unresolved PIC/indirect calls. They must not be conflated with the custom UDP dispatcher.

## Confirmed vs inferred

**Confirmed**
- Exact Research native library identity/hash above.
- The 0x4B XOR storage transform can be reversed on a temporary working copy without a J7.
- Ghidra emitted 71/71 target method bodies from the de-XORed binary.
- The custom-UDP dispatcher candidate at `UekDT_u_u0080qUe_u0081m`, PlayerNetwork DTO consumers, MatchGame registration, COW replication methods, and camera methods all have addressable native regions.
- The Unity HLAPI local-player/owner handlers exist as a separate code path.

**Inferred / not yet proven**
- Which `UekDT` vtable callback handles RUDP command 101.
- Whether `w_EKynB` or `EGHhYfA` creates the local player, binds owner state, or registers a ReplicationEntity.
- Whether `COWReplicationEntity_IsLocalEntity` determines local ownership for mode 101.
- Which method assigns the Player as the FollowCamera target and how CameraControllerManager selects it.
- Whether the Ghidra pseudocode for methods with PIC/context warnings faithfully represents the original method logic.

## Next static pass

Ghidra run #2 (ID `52914763487`) was mistakenly wired to the original `run_map.py` despite the new `run_map_narrow.py` file being present; it repeated the same 44 context warnings and did not test the preclear change. The workflow command was corrected in commit `c6882a8fa979e70bfc4344150cc236c611a55185`. Ghidra run #4 (ID `52915400279`) is the first actual `run_map_narrow.py` execution; it also includes the join dispatcher, session callback, camera TargetEntity setter/getter, and key helper targets. Capstone run #191 subsequently provided cleaner instruction-level evidence for the PlayerNetwork profile handlers, COW→MatchGame registration chain, and camera target assignment mechanism. See `docs/research/139-spawn-static-findings-run191.md`.

No J7 dump, no Pad 6 test, no APK/candidate build. Keep Step 1 and Step 2 combined in one future candidate; weapon ownership remains paused.
