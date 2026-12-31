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
