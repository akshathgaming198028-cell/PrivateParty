# Direct-PvE command-101 identity check

Date: 2027-01-01
Branch: `feature/legendary-139-aux-tcp`
Previous branch checkpoint: `8629373c4365509d50b1d41b0871f2e44795402d`

## Reconciliation: command 101 is not the always-false stub

The earlier "command-101 candidate registry function always returns false" finding referred to a separate, incorrect candidate function and was not evidence that the RUDP command-101 dispatcher/handler is a stub. The actual registration trace in `docs/research/139-rudp-join-handler-registration.md` shows:

- Registration routine: `UekDT_u_oZhEIs_` at `0x00AD886C`.
- Command-101 registration callsite: `0x00AD8D78`, passing `0x65` (101) to shared `NetworkClient_1_RegisterHandler` at `0x01BACCA8`.
- Command 101 enum: `RUDP_PLAYER_JOIN`.
- Candidate DTO: `EfBQTtW` (TypeDefIndex 4590).
- Candidate handler: `UekDT_u_Oku0081dGRK` at `0x00AEE9A0`.
- The command value and registration callsite are confirmed. The exact delegate target / DTO-handler pairing remains a strong static inference until the runtime delegate pointer is observed.

Candidate DTO layout:
- Outer `EfBQTtW`: nested `FHztu0082I*` at +0x08; uint at +0x0C.
- Nested `FHztu0082I`: `erCfu007Fm_` ulong at +0x08; `QWiJtu0081D` uint at +0x10; bool at +0x14.

So the earlier always-false stub must not be conflated with the actual registered command-101 PlayerJoin path. Also, command 100 is a separate JoinMatch message with a different DTO.

## Direct-PvE packet identity evidence

Source: retained `zbi.pcap`, extracted into the direct-PvE stream; run #29 UDP analysis artifact `udp-run29.zip`, file `udp-payload-analysis.json`. The pipeline decrypts each reliable UDP payload using the mode's MatchmakingSussNtf secret and runs `binary_identity_probe` against the captured `POST /MajorLogin` UID.

The Zombie PvE command-101 sample:
- Phase: `direct_pve`
- Time: +352 ms
- Wire packet: 580 bytes
- Decrypted application payload: 555 bytes
- Sequence ID: 3
- Payload SHA-256: `82b189b7f3a306d943eb11654acbedb0c1986f25eae87ea93e65d859641266c9`
- The captured MajorLogin UID is **10980858** (confirmed by parsing field 1, varint, from the retained `POST /MajorLogin` response).
- The analysis reports `captured_uid_offsets.captured_major_login_uid = [0]`: the exact 8-byte little-endian UID occurs at decrypted payload offset 0.
- 10980858 decimal = `0x0000000000a78dfa`; its 8-byte little-endian representation is `fa 8d a7 00 00 00 00 00`.
- Therefore decrypted payload bytes 0..7 are confirmed as `fa8da70000000000`, interpreted little-endian UInt64 = **10980858**.
- Local account UID is **897059078** = `0x0000000035780906`, little-endian bytes `06 09 78 35 00 00 00 00`. It does not match the captured identity.
- The alternative captured UID 10980827 is not the UID in this capture's MajorLogin; it is `0x0000000000a78ddb`, little-endian `db8da70000000000`.

The command-101 DTO candidate's nested `FHztu0082I.erCfu007Fm_` is the 64-bit identity field. Its serialized value is consistent with the observed payload-leading UInt64, but the exact serialization-to-offset mapping is still inferred from the DTO layout and the equality probe. The following 4 bytes correspond to the candidate QWi uint field after that identity, but the existing run #29 report retained only its SHA-256 and nonzero check, not its raw hex/value. Do not invent that QWi value.

## Verdict

**CONFIRMED:** the direct-PvE command-101 decrypted payload contains captured Barbosa account UID 10980858 at offset 0, not local UID 897059078. The hypothesis that replaying this packet preserves the captured account identity is supported by direct byte-equality evidence.

**INFERRED:** this is why the client associates the joined/moving player with the captured Barbosa account (NeymarBBJr), assuming the candidate command-101 DTO/handler pairing is correct. The static handler pairing is not yet runtime-confirmed.

## Smallest proposed change (not applied)

At replay time, for the direct-PvE command-101 packet only:
1. Decrypt the 555-byte application payload.
2. Replace only bytes [0:8] with local UID 897059078 encoded as little-endian UInt64: `0609783500000000`.
3. Preserve all remaining payload bytes, including the QWi uint and all other player/state fields.
4. Re-encrypt using the exact captured MatchmakingSussNtf-derived 16-byte TEA key and the existing Tencent TEA framing/padding.
5. Rebuild the RUDP packet length and recompute CRC7 over the same header range used by the existing packet builder.
6. Verify decrypt-after-encrypt equality for all payload bytes except [0:8], and verify CRC and declared payload length before any runtime trial.

This is a proposal only. No source patch, packet injection, APK build, or device test has been performed. Do not rewrite command 150. Zombie PvE Step 1 timing remains exactly +3000 ms.


## Full direct-PvE identity audit — 2027-01-01

Branch reconciliation before this audit:
- Branch HEAD was `35b935b6904bc37991f8b9a69c00620e45feeee8`.
- The recursive tree contained `docs/research/139-command101-identity-check.md`, `docs/research/139-rudp-join-handler-registration.md`, `CONTINUE_HERE.md`, and `LOCAL_MATCH_PROGRESS.md`.
- The identity report explicitly contained the command-101 offset-zero finding, captured UID 10980858, and local UID 897059078. The prior handoff's suspicion that the report was missing was incorrect; it was present at the reconciled head.

### Full-stream leading-eight-byte count

The analyzer was extended to decrypt every packet in the direct-PvE stream and compare payload bytes [0:8] with the captured MajorLogin UID encoded little-endian (`fa8da70000000000`). It no longer limits this check to the first three samples of selected commands.

- Mode: `zombie_pve`, game mode value 101.
- Phase: `direct_pve`.
- Total packets: **38,030**.
- Packets successfully audited: **38,030**; identity-audit decode errors: **0**.
- Leading-eight-byte matches: **1 total**.
- Per-command count: **command 101 = 1**.
- No other command had a leading-eight-byte match.

Workflow run #34:
- Run ID `53039232740`, conclusion `success`.
- Commit `bd4f20802339077423102e682db89aec5e0e13ba`.
- Artifact ID `18358954120`, ZIP SHA-256 `81771b270ecf28c090e7ff19a05cb06814130f48271a66b73d8d816e4c6363b7`.

### All-offset check for moving/state-update packets

A second pass searched every decrypted packet payload for the exact eight-byte captured UID sequence at any offset, not just offset zero.

- Packets containing the UID sequence anywhere: **1 total**.
- Per-command count: **command 101 = 1**.
- Position: command 101, offset **0**, once.
- No other packet in the direct-PvE stream contained that exact eight-byte UID sequence at any offset.
- All 38,030 packets were decrypted for this check; identity-audit decode errors: **0**.

Workflow run #35:
- Run ID `53039378036`, conclusion `success`.
- Commit `55d9125a69c6480a31105b970e298c4ec67f231a`.
- Artifact ID `18359698017`, ZIP SHA-256 `3e8e72a0bbe200ed28071ffe771f0b4ad9886d47bca97905a31c56cdbc473e35`.

### Interpretation and confidence

- **CONFIRMED:** the only packet carrying the captured account UID as an exact 8-byte sequence is the single command-101 packet, at decrypted payload offset zero.
- **CONFIRMED:** no other direct-PvE packet, including the replayed movement/state-update traffic, carries that same 64-bit UID byte sequence anywhere in its decrypted payload.
- **INFERRED:** command 101 is the PlayerJoin identity carrier, because the registration callsite registers command 101 as `RUDP_PLAYER_JOIN` and its candidate nested DTO contains a `ulong` identity field at +0x08. The exact delegate target / DTO-handler pairing is still a static inference, not runtime-confirmed.
- **NOT ESTABLISHED:** movement/state packets may refer to the joined player through a compact player/entity ID, an implicit stream association, or another field. This UID scan does not prove which of those mechanisms is used. It does establish that rewriting this 64-bit account UID in every state packet is not supported by the capture: those packets do not contain it.
- **Scope implication:** the evidence supports a one-packet identity-field candidate for command 101 only. It does not justify rewriting command 100, command 150, or movement/state-update packets with this 64-bit UID.

No packet rewrite, build, injection, or device test was performed. Zombie PvE Step 1 remains exactly +3000 ms.


## Corrected handler/serializer mapping and compact player ID — 2027-01-01

### Correction to the earlier candidate mapping

The earlier attribution of command 101 to `EfBQTtW` / `UekDT_u_Oku0081dGRK` was wrong. The registration trace maps that handler to **command 182**, not command 101. The actual command-101 handler is `UekDT_u_u0080qUe_u0081m`, and its DTO is `i_u0080u0080tuP`.

### Command-101 delegate, handler and serializer

Run #225's registration trace and metadata, rechecked in run #226:
- Registration routine: `UekDT_u_oZhEIs_` at `0x00AD886C`.
- Command-101 registration callsite: `0x00AD8D78`, passing `0x65` (101).
- Delegate creation callsite: `0x00AD8D4C`.
- Delegate MethodInfo pointer from the registration trace: `0x02E005F8`, which metadata maps to `UekDT_u_u0080qUe_u0081m`.
- Handler native method: `0x00AD35C4`; signature accepts `i_u0080u0080tuP`.
- Outer DTO serializer: `i_u0080u0080tuP_UnSerialize` at `0x022537A0`.
- Nested profile serializer: `x_ya_u0080F_UnSerialize` at `0x021CEFD8`.

Instruction evidence in the handler:
- `0x00AD3628`: load the nested profile reference from outer DTO offset `+0x08`.
- `0x00AD36FC` / `0x00AD3700`: load the low/high 32-bit halves of the nested profile's 64-bit UID from offsets `+0x08` and `+0x0C`.
- `0x00AD3708`: load the compact `QWiJtu0081D` value from nested profile offset `+0x10`.
- `0x00AD3764`: call `yTXBUny_u0082nl_A_f` at `0x00E68808`, passing the UID and QWi into the player-creation path.
- `0x00AD37C8`: call `Player_IsLocalPlayer_1` at `0x008E6AAC` with the same UID/QWi pair.

Thus the command-101 packet's first eight plaintext bytes are the nested profile UID; the following four bytes are the compact player ID. The serializer and handler field accesses agree with the captured layout.

### Compact player/entity ID and movement updates

The compact ID is `QWiJtu0081D`, a 32-bit packed value. In this capture it is **16777217 = 0x01000001**.

The registration trace and handler bodies establish these message paths:
- **Command 101 — PlayerJoin:** handler `UekDT_u_u0080qUe_u0081m` at `0x00AD35C4`; its nested `x_ya_u0080F` profile carries the UID and QWi. The handler passes both into player creation.
- **Command 107 — match player registration:** handler `UekDT_u__pp_WZU` at `0x00AE4BFC`; it calls `yTXBUny_LzK__oY` at `0x00E57914`. That method reads QWi from `yqE_RGM` offset `+0x08), looks up the Player with `yTXBUny_r_zu007FmBi` at `0x00E1155C`, then calls `yTXBUny_PJJPuBJ` at `0x00E58E7C` with the same QWi and Player. The match message reuses/registers the ID; it does not mint a different one.
- **Command 143 — movement/state update:** handler `UekDT_u_XSkcG_u0080` at `0x00AEAD8C`, DTO `_xwY_h`. The DTO's QWi field is at object offset `+0x08). At `0x00AEAE38` the handler loads that field; at `0x00AEAE6C` it passes it to `yTXBUny_r_zu007FmBi` at `0x00E1155C`. It then obtains the associated player component and dispatches the state update. So movement updates resolve the player by QWi, not by repeating the 64-bit account UID.

Full-stream compact-ID counts from run #37:
- Command 101: QWi `16777217` — **1/1** packet.
- Command 107: QWi `16777217` — **22/22** packets.
- Command 143: QWi `16777217` — **9/9** packets.
- No alternate compact ID occurred in those command groups.

**Conclusion:** QWi is supplied in the PlayerJoin profile and passed into Player creation; the match command 107 then uses that same value to find/register the player, and command 143 uses it to resolve the player for movement/state updates. Keep QWi unchanged. Do not rewrite command 107 or command 143.

### Local-owner comparison

`Player` stores the 64-bit UID at `+0x38` and QWi at `+0x40` (`types.cs`, TypeDefIndex 4214). `Player_IsLocalPlayer` at `0x008D5020` loads UID low/high from `+0x38/+0x3C` and QWi from `+0x40`, then calls `Player_IsLocalPlayer_1`.

`Player_IsLocalPlayer_1` at `0x008E6AAC`:
- Converts/compares QWi against the current match's local player ID (`0x008E6B0C` through `0x008E6B68`).
- If QWi does not match, calls `GameFacade_GetLocalPlayerUserID` at `0x015F5FD4` (`0x008E6BB4`) and compares both 32-bit halves of the supplied UID (`0x008E6BB8`–`0x008E6BC4`).
- Returns true on either match.

Therefore the UID rewrite is the relevant ownership change: changing the command-101 UID to local UID lets the local-UID branch succeed, while preserving QWi keeps the join, match-registration and movement references consistent.

### Full-stream compact-ID audit

Run #37 / ID `53076235357`, success:
- Commit: `18252b17edcfa5768324e546f36288a2f7ee6b98`.
- Artifact ID: `18376326178`.
- Artifact ZIP SHA-256: `1a34e9038a5c7e2b5f20a021fb53febddeaaa6c0b839cac46458adabab688d85`.
- Decrypted all 38,030 direct-PvE packets; compact-ID counts above cover every command-101/107/143 packet.

Run #226 / ID `53076067702`, success:
- Commit: `fdd7f6d40e3df9297eb556308a8d100b039bb2e0`.
- Artifact ID: `18376431358`.
- Artifact ZIP SHA-256: `f0192166ea1e2748e56567fe67929c8d294fc87f6de11aaa148243e56fc290f8`.
- Contains the command-101, command-107, command-143, serializer, player-owner and match-registry disassembly used above.

### One-packet rewrite candidate — offline dry run only

The candidate validator rewrote one packet in memory and verified decrypt-after-encrypt, CRC7 and length preservation. It did not change the server source, send a packet, build an APK or perform a device test.

Run #38 / ID `53076543837`, success:
- Commit: `04e9df611f29c0c3a4a03677bbc62767d85b03b6`.
- Artifact ID: `18375918249`.
- Artifact ZIP SHA-256: `0e2e82fc52203fd97e253f2853cba134d61129c653e264320b2e253868d40ebc`.

Candidate packet log:
- Rewritten packet count: **1**, command **101** only.
- Capture time: +352 ms; send option 2; flags 1; sequence 3; order 2.
- Original UID: 10980858, LE bytes `fa8da70000000000`.
- New UID: 897059078, LE bytes `0609783500000000`.
- QWi preserved: `16777217` (`0x01000001`).
- Plaintext payload: 555 bytes; TEA ciphertext: 568 bytes; wire packet: 580 bytes, unchanged.
- Original CRC7: 69; candidate CRC7: 87; candidate CRC check passed.
- Candidate TEA decrypt round-trip passed; every payload byte after offset 7 is unchanged.
- Original packet SHA-256: `b3cfe9e1b34a8a976457c77f367f6bc77d0d53104441a17cdcdaef20fe6dabaa`.
- Candidate packet SHA-256: `560eb8036dbc385f8293194d6abad07732de618193d4df52fffc8db2d5aaad98`.
- Command 107 match-registration packets: 22; command 143 movement packets: 9; **movement packets rewritten: 0**.

The existing packet builder computes CRC7 over `packet[2:]`; the dry-run used the same range. The captured match secret was taken from the mode's MatchmakingSussNtf schedule. Re-encryption preserved the original TEA ciphertext length and packet header fields.

**Candidate definition:** on the single direct-PvE command-101 packet only, replace decrypted payload bytes [0:8] from captured UID 10980858 to local UID 897059078; leave QWi and every other payload byte unchanged; re-encrypt with the match secret; rebuild the same-length ciphertext and recompute CRC7. No movement packet changes.

Step 1 remains exactly +3000 ms. No runtime build, packet injection, or device test has been performed.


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


## 2027-01-01 — Command-101 profile field map and Build #55

### Confirmed 1.39 field mapping
The actual command-101 handler receives outer DTO i_u0080u0080tuP, whose nested x_ya_u0080F is followed by the outer uint and nested NaLeUvx.

- x_ya_u0080F._RKlPPX at +0x14 is the nickname string. PlayerNetwork_InitProperties copies it into the Player name field, which is then used by PlayerNetwork_w_EKynB to populate BaseProfileInfo.NickName.
- NaLeUvx.PUMaRu0081U at +0x08 is AvatarID; Iyxb_vq at +0x0C is skin color; BxZu0081lL_ at +0x10 is the clothing-ID list; kS_sX_Z at +0x14 is the avatar-skill-ID list.
- The AvatarID and clothes fields feed the avatar/profile property construction. The serializer helpers use a 4-byte little-endian length for strings and a 4-byte count followed by uint32 elements for the lists.
- The captured direct-PvE command-101 payload parses to nickname NeymarBBJr, AvatarID 102000012, skin color 5, clothes [203000000,204000000,200000000,200000000], skill IDs [1506].

### Rewrite scope
Build #55 rewrites only:
1. 64-bit UID -> authenticated MajorLogin session UID.
2. Nickname -> saved local profile nickname.
3. AvatarID -> saved local profile avatar ID (fallback 102000004).
4. Clothes list -> saved equipment.clothes_ids (default [0,0,0,0]).

QWi 16777217 is unchanged. Skin color remains 5. Skill IDs [1506], all other NaLeUvx fields, and the entire captured commands 107/143 are unchanged. This is intentional: local profile storage currently has no persisted skill-selection field, and no weapon/reload/gameplay state logic was changed. Missing saved nickname fails closed.

### Validation and build
- Disassembly run #227, artifact ID 18387419401, ZIP SHA-256 a9bc6c33e7d2c2f5ff12e8bce9abc783cbbdfa4653d6c118f008fa5e58c2e0a0.
- Dry-run #40, artifact ID 18388606854, ZIP SHA-256 47c4e801968159c76def6c3e3ae2ccf681547a6c4915f1e71976cbba202507f0; one command-101 packet rewritten, 22 command-107 and 9 command-143 packets unchanged, QWi/sequence/order preserved, CRC7 and TEA round-trip valid, Step 1 remains +3000 ms.
- Protocol test run #592 / ID 53107378342: PASS.
- Full APK Build #55 / ID 53107378356: PASS.
- Artifact Barbosa139-srv-55, ID 18389055969, ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337.
- Signed APK Barbosa139-srv.apk, size 825499443, SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c.
- Release: https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/build139/Barbosa139-srv.apk.

Device confirmation is still pending for Build #55. The Build #54 test proved local ownership/camera/input, but the replayed movement/actions remain. After Build #55's profile test, continue with static identification of local shot/reload/ammo/kill messages and the match-end path. Do not add gameplay logic until that evidence is recorded.


## 2027-01-01 — Build #54 device validation and Build #55 profile-only candidate

Build #54 has now been tested on device. The authenticated session UID matches the rewritten command-101 UID; the player is locally owned, the camera follows, and touch controls respond. The match still shows the captured NeymarBBJr/Hayato profile and captured clothing/vest, and recorded firing/ammo/damage/kills continue independently of live input. This is the expected remaining replay behaviour, not an ownership regression.

Build #55 changes only command-101 profile fields to the persisted local nickname, avatar ID (Adam fallback 102000004) and clothing IDs. It preserves the current MajorLogin UID, QWi 16777217, commands 107/143 and Step 1 +3000 ms. Test #592, profile dry-run #40 and full APK Build #55 passed. Artifact ID 18389055969; ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337; signed APK SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c. Await Build #55 device test and srv139.log.

The subsequent PvE gameplay message map is documented separately in `docs/research/139-pve-gameplay-message-map.md`; it does not change the command-101 ownership conclusion.


## Build #55 scope clarification — 2027-01-01

The candidate rewrites nickname, avatar ID, skin colour and clothing IDs in command 101. It leaves avatar skills and the weapon-skin-pair list unchanged, and does not alter the separate Zombie PvE main-weapon selection state (equipment.pve_primary_weapon / loadouts). The main-weapon selection flow is pre-match and separate from command 101; bat and USP are fixed slots and MP5 is the default main weapon. Build #55 device validation should focus on nickname/avatar/clothes; weapon selection is a separate investigation.
