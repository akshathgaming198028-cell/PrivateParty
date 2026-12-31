# 1.39 static code-recovery check — 2026-12-31

## Scope
Check whether the existing 1.39 Research artifacts contain post-decryption native method bodies or a usable static loader/decryption implementation, without using the J7. No build and no device test.

## Artifacts actually inspected

- Research release asset `il2cpp.Studio.Export.1.39.zip`: SHA-256 `71d3af75b6fb642259c85fd8e3f62ac7196edd74b32bc37a515f79573dc7462f`.
- Research release asset `libil2cpp.v7a.so`: 48,302,516 bytes; SHA-256 `2c940d89b4ae6ca5e8733a3adc258fc63ececae384fdc8551cfe21508e50b011`.
- Research release asset `global-metadata.dat`: 12,411,204 bytes; metadata version 23.
- Workflow run #187, run ID `52911882200`, job ID `163811044569`, workflow `.github/workflows/inspect-139-spawn-methods.yml`.

## What was tried

1. Downloaded and unpacked the existing `139-studio-export-key-inspection` workflow artifact (artifact ID `18262401160`). Inspected:
   - `studio-export/key-source/ResDecryption.cs`
   - `studio-export/key-source/ResDecryption.il`
   - `studio-export/key-source/Key.cs`
   - `studio-export/key-source/Key.il`
   - `studio-export/metadata/metadata-report.json`
   - `studio-export/archive-inventory.txt`
2. Downloaded and inspected the existing `139-resource-manager-decompilation` workflow artifact (artifact ID `18261747395`), including its native decompilation report.
3. Inspected the run #187 Actions logs. The workflow successfully downloaded the exact Research-release `libil2cpp.v7a.so` and `global-metadata.dat`, built Il2CppInspector, and resolved the metadata. The log reports `matches 43953`, `Extracted 158 selected type declarations`, and `Mapped 8 offsets against 179697 methods`. It then received a runner shutdown signal while still in the method-resolution/disassembly step. The job was cancelled; this is not evidence that static recovery failed.

## Findings

### Existing export is not post-decryption method source

- The Studio export metadata is valid IL2CPP metadata (version 23; 9,965 types; 73,946 methods). It contains method/type/field metadata, not native method instruction bytes.
- The exported `ResDecryption.cs/.il` are not a recovered managed implementation. The `Decryption` stub at RVA `0x01AA2B74` contains unresolved `NativeIntrinsics.Asm(...)` placeholders and a synthetic null return. The `Key.InitVectorKeys` getter likewise has an unrecovered native return; the `Key.Keys` stub returns null. These stubs do not reveal the key schedule or decrypted method bodies.
- The archive inventory describes a larger Studio export that includes `Assembly-CSharp.dll` and `Assembly-CSharp.h`, but those binaries are not present as extracted files in the downloaded key-inspection artifact. The files physically present in the artifact are the selected metadata, inventory and key-source extracts.
- The resource-manager report does contain native decompiler output labelled `ResDecryption_Decryption` at `0x01AA2B74`, plus key getter/helper regions (including `0x021F2280`, `0x021F2330`, `0x021F2154`, `0x021F21C8`, and `0x01D16D7C`). However, the decompiler output has unresolved indirect calls, suspiciously broad function boundaries and PIC/unreachable-block warnings. It is evidence that native key/decryption-related code is present in the analyzed library, but it is not a reliable, complete reconstruction of the algorithm or a proof that the target player/camera method bodies are already recovered.
- The exact native library is available from the Research release. This corrects the earlier narrower statement: it is absent from artifact #44 and the local mounted workspace, but the CI workflow can download it. Run #187 proves the static pipeline got as far as loading that library and mapping offsets; the cancellation occurred before a complete spawn-method artifact was uploaded.

## Status / decision

**Static route remains OPEN and has not been exhausted.** The existing Studio export alone does not contain post-decryption PlayerNetwork/MatchGame/FollowCamera method bodies. The resource-manager report gives partial native decompiler evidence, but not enough to establish the player join → ownership → registration → camera chain. Run #187 was cancelled during the extraction stage, not rejected by Il2CppInspector.

No J7 runtime dump was attempted. No Pad 6 spawn-message experiment was started. No candidate was built. No APK was built. No device was tested.

Next analysis gate: complete the authorized static method-body review using the exact Research-release native library and metadata, and validate the output quality before relying on any decompiler pseudocode. Do not synthesize spawn payloads from metadata signatures alone. Keep Step 1 and Step 2 combined in one eventual candidate; weapon ownership remains paused.

## Follow-up: narrowed extraction runs #188–#191

- Run #188 failed in the Resolve step because the first narrowed script did not yet exist in the workflow checkout / target-list setup was incomplete; no artifact was uploaded.
- Run #189 failed in the Resolve step because a literal escaped newline was accidentally inserted into the Python target set, producing a SyntaxError. The logs pinpointed the exact line; no disassembly was produced.
- Run #190 checked out commit `3d44bebcb05e422fc311e0b23bc22c5fc8d678e5`, which still contained that same malformed literal newline. Its Il2CppInspector build completed and it entered Resolve; this run is expected to fail at Python parse unless the job used a later checkout (it did not).
- Fixed the source target-list syntax and committed `90a6990536a89c2498d41ae41a1d375b0b5f0489`.
- Run #191 (run ID `52914451625`) is the first run using the corrected source. At checkpoint time it had downloaded the exact library and metadata, completed setup-dotnet, and was building Il2CppInspector; Resolve and artifact upload were still pending.
- The narrowed script now targets ResDecryption and key helpers, both PlayerNetwork DTO consumers, the production UDP handler candidate, MatchGame registration, replication bind/local-entity registration, local-player authority helpers, and camera/FollowCamera methods. It emits raw ARM/Thumb disassembly with metadata-bounded ranges and call references; this is disassembly evidence, not a high-level decompiler.

**No target body is yet confirmed by this narrowed extraction.** The successful gate is run #191 producing and uploading `139-spawn-narrow-method-bodies`; inspect the artifact and validate instruction quality before drawing conclusions. No build, J7 dump, or Pad 6 test.


## Run #191 completed — artifact reviewed (2026-12-31)

**Confirmed**
- Workflow run #191, run ID `52914451625`, commit `90a6990536a89c2498d41ae41a1d375b0b5f0489`, completed successfully.
- Artifact uploaded: `139-spawn-narrow-method-bodies`, artifact ID `18308627923` (7,637,143 bytes). Contents: `spawn-narrow-disassembly.txt`, `spawn-method-report.txt`, `types.cs`, `metadata.json`, `inspector.log`.
- Il2CppInspector successfully recognized ARM32 / metadata v23, loaded its XOR decryptor (key `0x4B`), resolved the image and generated types/metadata. The narrow script then emitted Capstone ARM disassembly for 66 selected unique names. The disassembly file explicitly states it is not source-level decompilation.
- The artifact contains no Ghidra/RetDec/rizin pseudocode output. Therefore **none of the requested native method bodies is high-level decompiled in this artifact**. The bodies are recovered as instruction disassembly. This is a tooling/output limitation, not a missing binary or missing target.

### Per-target extraction status

| Target | Body present in artifact? | High-level decompiled? | Evidence |
|---|---:|---:|---|
| ResDecryption | Yes: ctor, GetFileHash, HashBlock, HashFinalBlock, Decryption, cctor | No | ARM disassembly; Decryption at `0x01AA2B74`, 334 decoded instructions |
| PlayerNetwork.w_EKynB | Yes | No | `0x0094C728`, 647 decoded instructions |
| PlayerNetwork.EGHhYfA | Yes | No | `0x00953660`, 638 decoded instructions |
| MatchGame.RegisterRepEntity | Yes | No | `0x01D09FD4`, 41 decoded instructions |
| Replication ownership/local-player | Yes: COWReplicationEntity.IsLocalEntity/RegisterEntity; ReplicationEntity.OnReplicationBind/InvokeInitialCallback; Unity HLAPI ClientScene/NetworkIdentity/NetworkBehaviour helpers; Player.IsLocalPlayer | No | All listed method headers and instruction bodies are present |
| FollowCamera | Yes: 20+ methods, including Start, getter `zn_F_NQ`, camera-change and obfuscated methods; plus CameraControllerBase.LateUpdate and CameraControllerManager methods | No | ARM disassembly bodies present |

### Confirmed reconstruction: MatchGame.RegisterRepEntity

Metadata establishes `MatchGame.m_ReplicationEntitis` is a `Dictionary<uint, ReplicationEntity>` at offset `0x48`; `ReplicationEntity.GetReplicationID()` is at `0x01AA21EC`. The disassembly shows:
1. Return/throw path when `entity == null`.
2. Load `this + 0x48` (the replication-entity dictionary).
3. Call `entity.GetReplicationID()` at `0x01AA21EC`.
4. If the dictionary exists, tail-branch to `0x006C03CC` with arguments in the positions expected for dictionary Add: dictionary, replication ID, entity, method metadata.
5. If the dictionary is null, enter the null-reference exception path.

Manual pseudocode reconstruction (not tool-generated decompiler output):

```csharp
void MatchGame.RegisterRepEntity(ReplicationEntity entity)
{
    if (entity == null)
        throw new NullReferenceException(); // exception helper path

    var entities = this.m_ReplicationEntitis;   // this + 0x48
    uint id = entity.GetReplicationID();        // 0x01AA21EC

    if (entities == null)
        throw new NullReferenceException();

    entities.Add(id, entity);                    // tail call 0x006C03CC
}
```

The dictionary field/type, GetReplicationID call, and argument setup are confirmed from metadata + instructions. The generic Add interpretation is strongly supported by the target and ARM argument setup, but its exact generic callee symbol is not printed by this narrow report.

### PlayerNetwork.w_EKynB: evidence-level reconstruction

The method is present as 647 ARM instructions, but not C-like decompiled. Its signature is `void PlayerNetwork.w_EKynB(i_u0080u0080tuP msg)`. Metadata shows `msg.svu007FpCeb` (offset `0x10`) is a `NaLeUvx`; `PlayerNetwork.EYM_bas` (offset `0x4C8`) is `BaseProfileInfo`. The corresponding metadata layouts map the early loads/stores:

- `BaseProfileInfo.NickName` (`+0x18`) is assigned from the PlayerNetwork field at `this+0x58`.
- `Banner` (`+0x34`) from `NaLeUvx.ScMxwUu0082` (`+0x18`).
- `HeadPic` (`+0x38`) from `NaLeUvx.DljF_fA` (`+0x1C`).
- `Rank` (`+0x3C`) from `NaLeUvx.dAJu0082lXi` (`+0x24`).
- `ClanName` (`+0x30`) from `NaLeUvx.C_H_Evf` (`+0x20`).
- `Level` (`+0x14`) from `NaLeUvx.oHu0081_fCm` (`+0x28`).
- `skinColor` (`+0x44`) from `NaLeUvx.Iyxb_vq` (`+0x0C`).
- `AvatarID` (`+0x48`) from `NaLeUvx.PUMaRu0081U` (`+0x08`).
- `cloth` (`+0x4C`) is populated from the list at `NaLeUvx+0x10` through collection helper calls.
- Later instructions set `HasElitePass` (`+0x74`), `EPBadgeCount` (`+0x7C`), `EPBadgeId` (`+0x78`), and `ShowCallsignRank` (`+0x80`) from `NaLeUvx` fields; other collection/profile properties are handled through helper calls.

Thus the confirmed visible role is **populate/update the PlayerNetwork's BaseProfileInfo from the profile portion of the incoming UDP DTO**. This method is not, by itself, proof of player instantiation, local ownership assignment, or camera binding. The full body is 647 instructions; complete high-level pseudocode requires a real native decompiler and resolution of the indirect/helper calls.

### Interpretation limits
- The narrow output is ARM disassembly, not C/C++ pseudocode. Do not label manual reconstructions as decompiler output.
- Some code after a method's logical return can decode as data/literal pool because the extractor bounds by the next metadata method start; only reachable instructions should be interpreted.
- Direct/indirect call resolution is incomplete; vtable/indirect calls and helper addresses need separate mapping.
- `PlayerNetwork.w_EKynB` and `EGHhYfA` share the same DTO signature and similar long body size, but do not assume identical semantics without side-by-side full comparison.
- No candidate patch, build, J7 memory dump, or Pad 6 runtime test was performed.



## Follow-up caller / local identity / camera trace — Capstone run #200, #202; Ghidra run #9

Date: 2026-12-31. No client/server build or runtime test was performed.

### UDP handler correction and caller evidence
- UekDT_u_oZhEIs_ at 0x00AD886C registers command 100 at 0x00AD8CA0, command 149 at 0x00AD8D0C, and command 101 at 0x00AD8D78. Command values and callsites are confirmed by ARM instructions.
- The registration trace script still reports the command-101 delegate method pointer as unresolved. Therefore UekDT_u_Oku0081dGRK (0x00AEE9A0) remains a plausible typed candidate from metadata/generic sequence, not a confirmed exact handler binding.
- Command 100's handler UekDT_u_u0080qUe_u0081m (0x00AD35C4) is confirmed as accepting i_u0080u0080tuP and directly calls uMXDrLu_l__fu0081_J at 0x00AD3A0C. This is the JoinMatch path, not command 101 PlayerJoin. It calls Player_IsLocalPlayer_1 at 0x008E6AAC as part of a later decision; do not mislabel this as the command-101 player-join handler.
- PlayerNetwork.w_EKynB (0x0094C728) is directly called at 0x0094F008 from PlayerNetwork_InitProperties (0x0094EB08). Its role remains profile DTO population, not a confirmed local-player assignment.
- No direct call to PlayerNetwork.EGHhYfA (0x00953660) appeared in the selected caller disassembly. Its production caller remains unresolved; do not invent one.

### Local-player predicate (instruction evidence first)
- Player_IsLocalPlayer at 0x008D5020 loads three fields from the Player object at offsets +0x38, +0x3C, and +0x40, passes them to Player_IsLocalPlayer_1 (0x008E6AAC), and returns its boolean result.
- In Player_IsLocalPlayer_1, instructions at 0x008E6B58–0x008E6B68 compare a helper-derived value (r6) with a value loaded from a global object's +0x50 then +0x04 field. If unequal, and the two 32-bit halves passed in r4/r5 are nonzero, it calls GameFacade_GetLocalPlayerUserID (0x015F5FD4) and compares both halves against that returned 64-bit value at 0x008E6BB4–0x008E6BC4.
- Interpretation: this is a local-identity predicate with a first comparison against a global/client-side identity value and a fallback 64-bit comparison against the local user ID. The precise semantic name/type of the first global field is not yet established. This predicate returns a bool; it does not itself write a local-player flag.
- COWReplicationEntity_IsLocalEntity (0x017D8914) calls helper 0x015F7330 and inverts its boolean result. That helper's identity/name mapping is still suspect; it is not evidence of a RegisterRepEntity-then-set-local-player assignment.

### Camera target evidence (instruction sequence first)
- CameraControllerBase_set_TargetEntity (0x017CFC6C) is a simple setter: ldr r2,[r0,#0x10]; cmp r2,r1; if different, str r1,[r0,#0x10]; then it invokes the controller's virtual callback. Thus the target pointer is stored at controller offset +0x10.
- CameraControllerManager_ChangeCamera (0x017D0384) receives its target entity in r3 (metadata signature names it _ToFu0081vU *). In its active-controller branch, instructions 0x017D044C–0x017D0468 load the selected controller, compare its current target at +0x10 with r8 (the saved incoming r3), write r8 to [controller+0x10] when different, and invoke a virtual callback. This is a second direct target-assignment site.
- FollowCamera_zn_F_NQ (0x011DE874) retrieves its current target via CameraControllerBase_get_TargetEntity (0x017CFC8C), checks the target's runtime type against Player metadata, and calls FollowCamera_TargetValidationHelper (0x023A6C18). If validation fails it clears the target through the setter and invokes fallback helper 0x017DB310.
- Interpretation: the FollowCamera target is a Player-compatible entity pointer. The exact upstream caller that passes the local Player into CameraControllerManager_ChangeCamera has not yet been recovered. Therefore we cannot yet claim the camera is assigned the local player rather than another Player entity.

### Ghidra run #9 comparison
- Ghidra headless/PyGhidra run #9 completed successfully and emitted 139-spawn-method-decompilation.txt (780,323 bytes; artifact 139-spawn-method-decompilation, artifact ID 18309911784).
- It produced C-like output for named targets, but the output does not reliably match Capstone at control-flow/semantic level. Examples include unrecovered register variables (unaff_r4/r5/r11), incorrect-looking infinite loops for small property methods, many false unreachable blocks and PIC warnings. The method boundaries/entry addresses align, but the decompiled bodies are not trustworthy enough to substitute for instruction-level reading. Use Capstone as the primary evidence and Ghidra only as a tentative cross-check.

### Status / unresolved
- Confirmed: w_EKynB caller is PlayerNetwork_InitProperties; Player_IsLocalPlayer delegates to the 64-bit identity predicate; camera target storage and manager assignment semantics above.
- Not yet confirmed: command-101 delegate pointer / exact production PlayerJoin handler; caller of EGHhYfA; post-registration owner/local-player assignment; upstream caller passing the local Player into ChangeCamera.
- Manual pseudocode, where used in notes, is a reconstruction from instructions and metadata, not compiler/decompiler output.
- No build, no J7 dump, no Pad 6 test. Weapon ownership remains paused.



### Additional correction from metadata cross-check
- Player fields are now named by metadata: Player.LlCXrEP is ulong at +0x38; Player.aCmaLAM is QWiJtu0081D at +0x40. Thus Player.IsLocalPlayer passes its 64-bit player identity and the QWiJtu0081D value into the static identity predicate.
- The helper at 0x015F7330 is not an unknown local-identity helper: metadata maps it to GameFacade.IsOnlineGame(). COWReplicationEntity.IsLocalEntity calls it with zero arguments and XORs the returned bool with 1, so this override is effectively !GameFacade.IsOnlineGame(). It is a replication-entity offline/online predicate, not the Player.IsLocalPlayer identity test and not evidence of a per-entity owner assignment.
- COWReplicationEntity.RegisterEntity at 0x017D89B8 checks a global/current game object's runtime type and then tail-branches to MatchGame.RegisterRepEntity at 0x01D09FD4 with this entity. It does not set a Player local flag in its own visible instruction body.
- ReplicationEntity.OnReplicationBind at 0x01AA2058 calls virtual methods through the entity vtable, creates/updates a replication wrapper, stores wrapper references at ReplicationEntity+0x20 and wrapper fields +0x14/+0x18, then invokes more virtual callbacks. No explicit Player local-player flag store is visible in this body.



## Confirmed local-player assignment and FollowCamera target — Capstone runs #212/#213; Ghidra #13

Date: 2026-12-31. Static-only; no candidate or APK build, no J7 dump, no Pad 6 test.

### Exact assignment function

The decisive method is `yTXBUny_u0082nl_A_f` at `0x00E68808–0x00E69518` (signature: `bool yTXBUny.u0082nl_A_f(ulong CRnDXQx, QWiJtu0081D baLUu0080Ai, bool _PSmoKe, object cd_o_d_, bool lPOKBQT)`).

Instruction sequence, with register/field roles grounded by metadata:
- At `0x00E6892C`, it calls `Player.IsLocalPlayer(ulong, QWiJtu0081D)` at `0x008E6AAC` using the incoming 64-bit account/user ID and QWi player identity.
- The returned bool is preserved in a stack local and tested at `0x00E68DC0`.
- On the true path, `0x00E68DCC` stores the newly created Player pointer (`sb`, returned from one of the `Player.CreatePlayer` calls at `0x00E68C8C` / `0x00E68D28`) to `[sl,#0x10]`. At `0x00E68D40`, `sl` is copied from the original `this` pointer.
- Metadata identifies `yTXBUny.clPeVU_` as a `Player` field at offset `0x10`. `GameFacade.CurrentLocalPlayer()` at `0x015F6198` calls the `yTXBUny` getter at `0x00E5BDB4`, which reads that same field. Therefore this store is the actual current-local-Player assignment; there is no separate bool "local flag" store here.
- Immediately afterward, it obtains `GameFacade.CurrentCameraControllerManager` at `0x015F7ABC`, calls `CameraControllerManager.GetCameraController<T>` at `0x00BBC3AC` with enum value `0` (`FbFMXjr.Follow = 0)), loads `[sl,#0x10]` at `0x00E68E4C`, and calls `CameraControllerBase.set_TargetEntity` at `0x017CFC6C` from callsite `0x00E68E54`.
- The generic controller is `FollowCamera`: `Player.get_MyFollowCamera()` at `0x008E77A0` uses the same `GetCameraController<T>` body and returns `FollowCamera`. Thus the target supplied is the newly created local Player stored in `yTXBUny.clPeVU_`.

Manual pseudocode reconstruction (not decompiler output):
```csharp
// Evidence-level reconstruction; unrelated validation and setup omitted.
bool AddPlayer(ulong userId, QWiJtu0081D playerId, /* other args */)
{
    bool isLocal = Player.IsLocalPlayer(userId, playerId);
    Player player = Player.CreatePlayer(/* mode-dependent arguments */);

    if (isLocal)
    {
        this.clPeVU_ = player; // yTXBUny + 0x10
        FollowCamera follow =
            GameFacade.CurrentCameraControllerManager()
                      .GetCameraController<FollowCamera>(Follow);
        follow.TargetEntity = this.clPeVU_;
    }
    // Remaining setup omitted.
}
```

### What the identity predicate compares

- `Player.IsLocalPlayer(Player)` at `0x008D5020` loads the Player identity fields at `+0x38` (ulong low half), `+0x3C` (ulong high half), and `+0x40` (QWiJtu0081D), then calls `Player_IsLocalPlayer_1` at `0x008E6AAC`.
- The static predicate first converts/normalizes the QWi identity via helper `0x00A7FE40`, then compares the result against a global client/game identity value loaded through a global object at `+0x50`, then `+0x04` (effective field path `+0x54`). If that comparison fails and the 64-bit ID is nonzero, it calls `GameFacade.GetLocalPlayerUserID()` at `0x015F5FD4` and compares both 32-bit halves exactly.
- So the predicate checks both a client-side QWi identity and the local account/user ID fallback. The semantic name/type of the global `+0x54` identity field is not yet decoded; don't rename it beyond "global client/game identity value."

### Production handler/caller chain

- `UekDT_u_u0080qUe_u0081m` at `0x00AD35C4` has signature `void(..., i_u0080u0080tuP msg)` and is the command-100 JoinMatch handler candidate (registration site `0x00AD8CA0`, enum `RUDP_JOIN_MATCH=100`). It directly calls `yTXBUny_u0082nl_A_f` at `0x00AD3764`.
- At that callsite it takes the nested `x_ya_u0080F` from `i_u0080u0080tuP.su0080tWqNE` (+0x08), loads `erCfu007Fm_` ulong (+0x08), `QWiJtu0081D` (+0x10), and `StU_ePc` bool (+0x20), and passes them into the local-player creation method along with `GameFacade.CurrentMatch()`. This is a confirmed direct call and the clearest initial local-player creation route.
- `UekDT_u_Oku0081dGRK` at `0x00AEE9A0` accepts `EfBQTtW` and is still the strong signature/generic-instantiation candidate for command 101 `RUDP_PLAYER_JOIN` (registration site `0x00AD8D78`). Its visible body gets CurrentMatch, calls `yTXBUny.Oc_rVNO` at `0x00E655C4` (8-byte body returns false), updates a spectator/UI model's `GroupIconEnabled`, and records match info. It does **not** call the local-player creation method in its visible body. The exact delegate method pointer at the command-101 registration site remains unresolved, so keep the pairing as strong inference, not confirmed.
- Separate UekDT method `_gCn_UL` at `0x00AD27C8` accepts `_ChdTZA` and also calls `yTXBUny_u0082nl_A_f` at `0x00AD2A44`. Its command ID is not resolved; do not label it command 101 or 149. Command 149 is `RUDP_NOTIFY_AI_INFO`, and the generic registration sequence points to `xSu007FX_Sq` / `UekDT_u_F_jaWu0080K`, not this `_ChdTZA` handler.
- Scene/mode callers also invoke the same add-player method: `pGrcqix.yRquIYz(int)` at `0x008E5160` calls it at `0x008E5264`, and `pGrcqix.BBYZPMl()` at `0x008E5CC0` calls it at `0x008E5F44`. Their exact mode/lifecycle role needs another pass.

### Caller scan and Ghidra

- Capstone run #212 fixed the call-reference scanner's address/name-map inversion. The new call graph confirms `PlayerNetwork.w_EKynB` has direct caller `PlayerNetwork_InitProperties` at `0x0094F008`; no direct caller to `PlayerNetwork.EGHhYfA` was found in the scanned production ranges.
- It also confirms direct callers of `yTXBUny_u0082nl_A_f`: command-100 handler at `0x00AD3764`, separate `_gCn_UL` handler at `0x00AD2A44`, and the two `pGrcqix` lifecycle methods above.
- Ghidra run #13 completed and emitted C-like text for `yTXBUny_u0082nl_A_f`, but it contains unresolved registers/parameters and does not faithfully reconstruct the local-field store and camera setter sequence. It does not independently validate the semantics. Capstone instructions + metadata remain authoritative.
- Capstone run #212 artifact: `139-spawn-narrow-method-bodies`, ID `18311047407`. Run #213 artifact: same name, ID `18312246552`. Ghidra #13 artifact: `139-spawn-method-decompilation`, ID `18310559198`.

### Next static targets
1. Inspect `pGrcqix.BBYZPMl` and its subclass/callers to establish whether it is the mode-101 waiting-island spawn path.
2. Resolve exact command-101 delegate pointer, while preserving the current strong-inference label.
3. Trace why `PlayerNetwork.EGHhYfA` has no direct caller and whether it is invoked through a delegate/virtual path.
4. Continue from the confirmed `yTXBUny.clPeVU_` assignment into the replication bind and player entity setup path.


### 2026-12-31 follow-up — Capstone #214 (HEAD `980e53c82f74343bfed77f66932ab33018cfa702`)

- Run #214 completed successfully; artifact ID `18312870227` (`139-spawn-narrow-method-bodies`). It adds `pGrcqix.GetGameType` and `pGrcqix.OnSceneLoaded` bodies. These are lifecycle context only; no command-101 delegate resolution was added.
- Reconfirmed command-101 registration at `UekDT_u_oZhEIs_` `0x00AD886C`: ID `101` is registered at `0x00AD8D78`; delegate construction is `0x00AD8D4C`. The handler method pointer remains unresolved because the metadata/GOT chain at table address `0x02D567FC` does not resolve to an exact metadata method name in the current static map. Do not label a handler or message DTO yet; no instruction storing the 64-bit player ID has been tied to command 101.
- Reconfirmed the local-player decision route is `yTXBUny_u0082nl_A_f` at `0x00E68808`, using `Player_IsLocalPlayer_1` at callsite `0x00E6892C`. Earlier checkpoint evidence records that the matching branch stores the created Player at `yTXBUny.clPeVU_ + 0x10` (`str sb,[sl,#0x10]` at `0x00E68DCC`) and sets its FollowCamera target via `CameraControllerBase_set_TargetEntity` at `0x00E68E54`. The identity predicate uses the client/game identity helper first and a 64-bit `GameFacade.GetLocalPlayerUserID()` fallback; this is an identity comparison, not a standalone local bool. The exact store/comparison should remain distinguished from a command-101 handler until that handler is resolved.
- New camera-manager caller evidence: `yTXBUny_LzK__oY` at `0x00E57914` calls `CameraControllerManager_ChangeCamera` at `0x017D0384` from `0x00E58424` and `0x00E586FC`. At the latter callsite, `r3` is loaded from `[sl,#0x0C]` at `0x00E586E8`; current output does not yet prove that this exact value is the local Player. Earlier in this method, `GameFacade_CurrentLocalPlayer()` is called at `0x00E57A50`, but the result is later overwritten/reused, so do not claim it flows to the ChangeCamera argument without a register/data-flow proof. Mark the manager-caller identity as inferred/unresolved.
- `Player_CreatePlayer_1` at `0x01002B6C` is called by `yTXBUny_u0082nl_A_f` at `0x00E68C8C` and `0x00E68D28`; its body calls `Player_IsLocalPlayer` at `0x010031FC` as a post-creation predicate. This does not make it the confirmed local-owner assignment method; that remains `yTXBUny_u0082nl_A_f`.
- No build, patch, J7 dump, or Pad 6 test. Next: resolve command-101 pointer chain and trace the `[sl,#0x0C]` value in `yTXBUny_LzK__oY` back to its source.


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
