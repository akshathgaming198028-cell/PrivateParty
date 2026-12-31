# 1.39 Zombie PvE command-150 direction, DTO and injection assessment

Date: 2026-12-31

## 1. Direction and send path

Command 150 is a **server-to-client** message in the retained Classic BR battle capture.

- The capture extractor `tools/extract_139_udp_stream.py` selects the server stream using `src == server_ip`, `sport == 10112`, `dst == client_ip`, and `dport == client_port`. The two command-150 packets are in that stream.
- Run #33 scanned the retained PCAPs and confirmed both command-150 samples came from `129.121.41.138:10112` to the client `10.215.173.1:59793`. Each packet is 44 bytes total; after the current TEA decode stage the reported payload is 17 bytes.
- Client registration site `0x00ADAB1C` passes command ID `0x96` (150) to `NetworkClient_1_RegisterHandler_150`. Il2CppInspector reports the generic handler type as `NetworkMessageHandler<_ChdTZA>`.
- Candidate callback `UekDT_u__gCn_UL` at `0x00AD27C8` has signature `(_ChdTZA*)` and calls the player-construction route. However, the static delegate pointer in the registration table is still unresolved by `tools/trace_139_uetdt_registrations.py`. The type/signature pairing is strong, not yet a proven delegate binding.
- Existing server send call: `docs/server/srv_139.py::_replay_udp_stream` sends each server packet with `sock.sendto(packet, addr)`. The direct-PvE stream is started by `udp_serve` after the client sends command 100. A future one-shot injection would use this same server UDP socket and destination, not a client-side send call.

## 2. Full DTO field inventory and default constructor behavior

The following are the fields in the candidate `_ChdTZA` DTO and its nested types. Field names are the obfuscated names from the exact 1.39 metadata; types and offsets are from `types.cs`.

### Outer `_ChdTZA` (TypeDefIndex 4803)

| Field | Type | Candidate source/default |
|---|---|---|
| `sQxWZq_` (+0x08) | uint32 | default 0; semantic mapping unresolved |
| `Bo_owsX` (+0x0C) | uint32 | default 0; semantic mapping unresolved |
| `Hi_sN_v` (+0x10) | `My_x_u0081o` | serializer creates default nested object if null; three ints default 0 |
| `cDYOV_z` (+0x14) | four-short `_` | serializer creates default nested object if null; four shorts default 0 |
| `v_gxeCC` (+0x18) | uint64 | default 0; do not assume this is account UID |
| `guhVD_J` (+0x20) | byte | default 0 |
| `su0080tWqNE` (+0x24) | `x_ya_u0080F` | profile/entity object; must be populated with proven identity/profile data |
| `svu007FpCeb` (+0x28) | `NaLeUvx` | serializer creates default nested object if null; its semantic fields are not yet mapped |

### Nested `x_ya_u0080F` (TypeDefIndex 4526)

| Field | Type | Candidate source/default |
|---|---|---|
| `erCfu007Fm_` (+0x08) | uint64 | **saved local account UID**; this is the 64-bit identity consumed by the local-owner fallback comparison |
| `QWiJtu0081D` (+0x10) | uint32 | default 0 is a candidate because the local-player predicate falls back to UID equality; must validate in runtime |
| `_RKlPPX` (+0x14) | string | likely nickname field; saved local nickname is the candidate source, but exact semantic mapping still needs cross-check |
| `Hi_sN_v` (+0x18) | `My_x_u0081o` (3 int32) | nested default object; three ints default 0 |
| `cDYOV_z` (+0x1C) | `klifV_T` (3 int16) | nested default object; three shorts default 0 |
| `StU_ePc` (+0x20) | bool | default false |
| `ZKBu0080vZD` (+0x21) | byte | default 0 |
| `I_EEhjJ` (+0x22) | byte | default 0 |
| `_MXNMmU` (+0x24) | list of `_WAg_u007F_` | default null/empty pending serializer null-list confirmation; possible equipment data, not mapped |
| `_v_Xu0080Dr` (+0x28) | byte | default 0 |
| `zWREOqX` (+0x2C) | uint32 | default 0; avatar/profile meaning not proven |
| `xY_tFu0080i` (+0x30) | uint32 | default 0 |
| `FGu0080uUda` (+0x34) | byte | default 0 |
| `SibZmu007Fp` (+0x36) | uint16 | default 0 |
| `SQpwmkH` (+0x38) | byte | default 0 |
| `EJHmDTA` (+0x3C) | uint32 | default 0 |
| `mwilY_Y` (+0x40) | byte | default 0 |
| `_O__hxL` (+0x41) | bool | default false |
| `pvnTYvQ` (+0x44) | uint32 | default 0 |
| `UbjOxf_` (+0x48) | uint16 | default 0 |
| `jVWedEG` (+0x4A) | uint16 | default 0 |
| `Zg_A_vB` (+0x4C) | uint32 | default 0 |
| `PLeHCXr` (+0x50) | uint32 | default 0 |
| `ZDlhxUU` (+0x54) | byte | default 0 |
| `DvXjUdu0081` (+0x58) | string | default null; semantic mapping not proven |

Nested `_WAg_u007F_` entries contain one byte and two uint32 values; all three default to 0. Their equipment meaning is not yet proven.

### Nested `NaLeUvx` (TypeDefIndex 4527)

| Field | Type | Candidate source/default |
|---|---|---|
| `PUMaRu0081U` (+0x08) | uint32 | 0 |
| `Iyxb_vq` (+0x0C) | uint32 | 0 |
| `BxZu0081lL_` (+0x10) | list<uint32> | null/empty; meaning not mapped |
| `kS_sX_Z` (+0x14) | list<uint32> | null/empty; meaning not mapped |
| `ScMxwUu0082` (+0x18) | uint32 | 0 |
| `DljF_fA` (+0x1C) | uint32 | 0 |
| `C_H_Evf` (+0x20) | string | null |
| `dAJu0082lXi` (+0x24) | uint32 | 0 |
| `oHu0081_fCm` (+0x28) | uint32 | 0 |
| `Wu007FasM_I` (+0x2C) | list<uint32> | null/empty; meaning not mapped |
| `_FyffmS` (+0x30) | bool | false |
| `YI_k_qs` (+0x34) | uint32 | 0 |
| `mo_hcsY` (+0x38) | uint32 | 0 |
| `FlNLu0082kE` (+0x3C) | uint32 | 0 |
| `UCBZUGn` (+0x40) | bool | false |
| `NSbonbJ` (+0x44) | list<uint32> | null/empty; meaning not mapped |
| `enMkooq` (+0x48) | string | null |
| `NBBqk_D` (+0x4C) | uint32 | 0 |
| `Mf_n_Yd` (+0x50) | list<uint32> | null/empty; meaning not mapped |
| `eHCcB_v` (+0x54) | uint32 | 0 |

The DTO constructors for `_ChdTZA`, `x_ya_u0080F`, `My_x_u0081o`, `klifV_T`, and `NaLeUvx` call their base constructor and do not assign custom field values. Thus scalar defaults are 0/false and reference defaults are null. The outer and x_ya serializers explicitly allocate several missing nested objects before serializing them. This proves the constructor defaults, **not** that an all-zero profile is sufficient for a valid Player.

### Mapping to the saved local profile

The local profile store has `nickname`, `avatar_id`, `profile.selected_profile_id`, `equipment.clothes_ids`, `equipment.weapon_skins`, and `equipment.pve_primary_weapon`. Only the nested 64-bit UID field is definitively mapped to the server-owned account UID. `_RKlPPX` is the likely nickname string, but needs a cross-check. The avatar and equipment fields have not yet been mapped to the obfuscated x_ya/NaLeUvx fields. Do not copy `avatar_id` or equipped-item IDs into guessed offsets.

## 3. Injection point and scene readiness

- Client scene callback: `pGrcqix_OnSceneLoaded` at `0x008E4568`.
- Match setup routine: `pGrcqix_BBYZPMl` at `0x008E5CC0`. It calls `yTXBUny_u0082nl_A_f` at `0x00E68808` at `0x008E5F44`, but the supplied identity/profile arguments on this path are zero/null placeholders. The method then checks CurrentLocalPlayer/CurrentMatch.
- Candidate command handler: `UekDT_u__gCn_UL` at `0x00AD27C8`, signature `(_ChdTZA*)`; it calls the same local-player creation method at `0x00AD2A44`.
- On the server, the earliest observable match-ready signal is the client command-100 packet. `udp_serve` receives it and starts `_replay_udp_stream`. The server cannot observe the exact return from the client scene callback, so a one-shot send should be scheduled only after the initial scene-establishing part of the captured direct-PvE stream, using the existing `sock.sendto(packet, addr)` send path. The precise safe offset still needs to be established from the stream timeline or a client-side ready acknowledgement.

## 4. Hard blocker: command-150 wire-size contradiction

- Run #33 artifact `139-decrypted-udp-payload-structure` (artifact ID `18344002263`, ZIP SHA-256 `0bb862962b8f84514642e74cdd6c15f9cb7bba5a14d3518e94dbfd2d0085377c`) captured two server-to-client command-150 packets. Both have 17 bytes after the current TEA-decode step.
- The candidate `_ChdTZA` serializer writes two uint32 values, a three-int nested object, a four-short nested object, a uint64, a byte, and nested profile objects. Its uncompressed minimum is already larger than 17 bytes.
- Therefore one of these is still unresolved: a further packet decode/decompression step is missing from our capture analysis, or the command-150 delegate is not actually bound to `UekDT_u__gCn_UL`. The registration pointer resolver currently reports the command-150 callback as unresolved. We must resolve this before generating bytes.
- Run #223 / ID `52999955291` succeeded; artifact `139-spawn-narrow-method-bodies`, ID `18343842993`, SHA-256 `f3de09b958dc9aae391749c90c02ce8f4287ef1a678d111c4c2efd7acbedaa63`.
- No candidate packet, server patch, APK build, or device spawn test has been made. No candidate run/artifact/APK SHA exists yet.

## 5. Runtime-stage observability

The server can truthfully log `command150_injected` after its `sock.sendto` call. It cannot independently log client-internal `player_created`, `local_player_assigned`, or `follow_camera_target_assigned` without a client-side probe or explicit acknowledgement from the client. Do not emit those as successful server logs merely because the packet was sent.


## Receive-path follow-up — runs #224 and #225

- Run #224 artifact ID `18345165862`, ZIP SHA-256 `c17992173975a2ddab819ac3a7c695829a371bde64bf1bdaf014cb710d2eaa63`: `MatchGameClient_HandleRecvPacket` calls `0x0082DBCC` before `UDPClientMessageBase_UnSerializeMessage` at `0x01ACB318`. The helper manipulates receive-buffer/segment queues and appears to handle packet assembly.
- Run #225 artifact ID `18345161824`, ZIP SHA-256 `1e591e817f09a7deac49dcec395621ade42ee2053f155e0426100221941199e7`: `0x008DAE68`, called from `UnSerializeMessage`, performs object/type validation and reference-count handling; it is not an obvious decompressor.
- No confirmed decompression step has been found in the traced receive path. The 17-byte payload may still be a fragment/partial message whose full reassembled payload is larger, or the command-150 delegate binding may not be `_gCn_UL`. Exact delegate target and post-reassembly payload length remain mandatory before generating bytes.
- Next: instrument registration at `0x00ADAB1C` and post-reassembly dispatch before `0x01ACB318` to capture the actual delegate target, reassembled byte count, and DTO UnSerialize method. Avoid logging credentials/tokens.
- No injection, APK build, or device spawn test has occurred. Step 1 +3000 ms remains unchanged.
