# 1.39 spawn / ownership / camera static findings — Capstone run #191

Date: 2026-12-31  
Workflow run: #191, run ID `52914451625`  
Artifact ID: `18308627923`  
Artifact ZIP SHA-256: `9cea8d15d25958daaac7473906a0e07b9dfd830172986234a62f25463675f7bf`  
Disassembly text SHA-256: `94370cd5f510c20be2d78bf4f71473ffc9f1f0ddecf6b68e0ff8b87c8dd2fe72`  
Input native library SHA-256: `2c940d89b4ae6ca5e8733a3adc258fc63ececae384fdc8551cfe21508e50b011`

The corrected Capstone pass decoded 66 selected method bodies using the 0x4B XOR transform. This assembly is the stronger instruction-level evidence for the following findings; it avoids the low-quality C-like pseudocode seen in the first Ghidra run.

## 1. The PlayerNetwork DTO consumers are profile-data routines, not the spawn registration point

Confirmed from the 1.39 type declarations:

- `i_u0080u0080tuP` fields:
  - `su0080tWqNE` (`x_ya_u0080F*)` at `+0x08`
  - `Eu0081nPccr` (`uint`) at `+0x0C`
  - `svu007FpCeb` (`NaLeUvx*`) at `+0x10`
- `PlayerNetwork.EYM_bas` is a `BaseProfileInfo*` at `+0x4C8`; `_js_Pw_` is a `Dictionary<uint,uint>*` at `+0x4D0`.
- `NaLeUvx` fields begin at `+0x08): two uints, lists at `+0x10/+0x14`, uints at `+0x18/+0x1C`, string at `+0x20`, uints at `+0x24/+0x28`, list at `+0x2C`, bool at `+0x30), and uints at `+0x34/+0x38/+0x3C`.

Assembly findings:

- `PlayerNetwork_w_EKynB` @ `0x0094C728` reads the DTO's `NaLeUvx* at DTO+0x10`, copies its fields into `PlayerNetwork.EYM_bas` and other profile-related fields, and later checks `Player_IsLocalPlayer` while using the `+0x4D0` dictionary. This is profile/appearance data processing; no entity creation or MatchGame registration call appears in this body.
- `PlayerNetwork_EGHhYfA` @ `0x00953660` follows a closely related profile-copy/update path, with different flags/list indexes. It likewise does not directly create or register the local replication entity.
- **Conclusion:** these two methods should not be treated as the own-player spawn implementation. They may be called during player-join processing, but their body-level role is profile-data application.

## 2. Production UDP join message path has a concrete handler candidate

- `RUDP_PLAYER_JOIN = 101` is present in the 1.39 enum.
- `UekDT_u_u0080qUe_u0081m` @ `0x00AD35C4` accepts `i_u0080u0080tuP*`, the DTO above.
- It accesses the DTO's `x_ya_u0080F*` at `+0x08`, its uint at `+0x0C`, and `NaLeUvx*` at `+0x10`.
- It makes a direct call to `uMXDrLu_l__fu0081_J` at `0x00AD3A0C`, passing the DTO's uint field as an argument after checking the active session/game context. This is a confirmed message-handler-to-session callback link.
- **Not yet confirmed:** the constructor/registration mapping that binds numeric command 101 to `UekDT_u_u0080qUe_u0081m`. The next narrow pass includes `UekDT_u_oZhEIs_` (the large handler-registration method), `UekDT_u__ctor`, `MatchGameClient__ctor`, and the message-dispatcher registration methods. It should reveal the actual command ID/handler pairing.

## 3. Replication entity registration chain is now substantially confirmed

- `COWReplicationEntity_RegisterEntity` @ `0x017D89B8` checks runtime class metadata/type compatibility. On the matching branch, it tail-branches directly to `MatchGame_RegisterRepEntity` @ `0x01D09FD4`, passing `this` as the entity. **Confirmed direct call path.**
- `MatchGame.m_ReplicationEntitis` is a `Dictionary<uint, ReplicationEntity>` field at offset `+0x48` (from the 1.39 type declaration).
- `MatchGame_RegisterRepEntity` reads `this+0x48`, calls helper `0x01AA21EC` with the entity and zero, then tail-branches to `0x006C03CC` with the dictionary pointer, helper result, and entity. This is strongly consistent with inserting the entity into the replication dictionary, but the helper/collection routine bodies are still being extracted; do not yet label the dictionary insertion semantics fully confirmed.
- `ReplicationEntity_OnReplicationBind` @ `0x01AA2058` checks whether `this+0x20` is already populated. If not, it calls virtual methods, creates a binding object, stores the entity pointer at binding-object `+0x14`, the replication ID at `+0x18`, and the binding object at entity `+0x20`, then invokes further virtual callbacks. This establishes a real bind-object/replication-ID lifecycle.
- `COWReplicationEntity_IsLocalEntity` @ `0x017D8914` calls helper `0x015F7330`, XORs its return with 1, and returns the resulting bool. The helper's semantic meaning remains unresolved; this is not yet proof of which entity is considered the local owner.

## 4. Camera target and camera-controller lifecycle

The native and managed metadata now align on the actual target field:

- `CameraControllerBase._iX_jG_` is an object field at offset `+0x10`.
- `CameraControllerBase_set_TargetEntity` is at `0x017CFC6C`; getter `CameraControllerBase_Z__jf_X` is at `0x017CFC8C).
- `FollowCamera_zn_F_NQ` @ `0x011DE874` is the `FollowCamera` property getter returning `Player*`. Its assembly calls the base TargetEntity getter, validates that the target is a Player-compatible object, and returns the Player target or null. **Confirmed target getter.**
- `CameraControllerManager_ChangeCamera` @ `0x017D0384` receives a target object in `r3`. When changing the selected controller, it stores that object into the selected controller's `+0x10` field (the same `CameraControllerBase.TargetEntity` field), invokes virtual callbacks, deactivates/activates controller state, and updates the current controller enum. **Confirmed target assignment mechanism.**
- `Player_get_MyFollowCamera` @ `0x008E77A0` calls `CameraControllerManager_GetCameraController` @ `0x00BBC3AC` with enum value `0` (the `Follow` camera type), then caches the returned controller at `Player+0xD8`. This matches the Player's private FollowCamera field at `+0xD8`. **Confirmed camera-controller lookup/cache.**
- `FollowCamera_Start` initializes offsets/zoom-related state; `FollowCamera_Hru0080_VmH` updates camera transforms/position fields. Neither is the missing own-player target assignment callsite.
- **Still missing:** the caller that invokes `CameraControllerManager_ChangeCamera` with the local Player object as the target. The next pass includes the session callbacks and dispatcher path to trace this caller.

## 5. Separate Unity HLAPI route

`NetworkIdentity_SetLocalPlayer`, `NetworkIdentity_SetClientOwner`, and `ClientScene_OnOwnerMessage` are present in the binary and show a conventional Unity HLAPI owner/local-player route. They remain a separate path and are not evidence that mode 101 uses HLAPI. The production custom-UDP chain above must be traced independently.

## Current confirmed / inferred split

**Confirmed**
- The 0x4B storage XOR can be reversed from the Research library without a J7.
- The `i_u0080u0080tuP` DTO layout and its three top-level fields.
- `UekDT_u_u0080qUe_u0081m` consumes that DTO and calls `uMXDrLu_l__fu0081_J`.
- `COWReplicationEntity.RegisterEntity` calls `MatchGame.RegisterRepEntity`.
- `ReplicationEntity.OnReplicationBind` creates/stores a binding object with the replication ID.
- `CameraControllerManager.ChangeCamera` writes the target entity into the selected CameraControllerBase `+0x10` field.
- `FollowCamera` reads that TargetEntity and returns it as a Player when type-compatible.
- Player obtains/caches the Follow camera controller from manager enum 0.

**Inferred / outstanding**
- Which registration entry maps RUDP command 101 to `UekDT_u_u0080qUe_u0081m`.
- What `uMXDrLu_l__fu0081_J` does with the join ID.
- Whether `COWReplicationEntity_IsLocalEntity`'s helper returns an ownership/locality predicate.
- Which method calls `ChangeCamera` with the local Player target.
- The exact semantics of helper `0x01AA21EC`, collection helper `0x006C03CC), and local predicate helper `0x015F7330`.
- Complete decryption/key helper algorithm.

## Next pass

Capstone run #192/#193 is extracting the new dispatch/session/helper targets. Ghidra run #4 is the first run wired to `run_map_narrow.py`; it also includes the corrected `CameraControllerManager_GetCameraController` address, TargetEntity setter/getter, join handler registration, session callback, and key helpers.

No J7 dump, no Pad 6 test, no candidate/APK build. Static route remains open; keep Step 1 and Step 2 together in one future candidate; weapon ownership remains paused.


## Later registration-map correction (Capstone run #193)

The DTO handler `UekDT_u_u0080qUe_u0081m` described above maps to command 100 (`RUDP_JOIN_MATCH`), not command 101. The registration method `UekDT_u_oZhEIs_` contains a command-100 registration at `0x00AD8CA0` and a separate command-101 registration at `0x00AD8D78`. Metadata generic instantiation #7 for the latter has DTO `EfBQTtW`, matching `UekDT_u_Oku0081dGRK` at `0x00AEE9A0`; this pairing is strongly inferred but the exact delegate method pointer still needs direct static resolution. See `docs/research/139-rudp-join-handler-registration.md`.
