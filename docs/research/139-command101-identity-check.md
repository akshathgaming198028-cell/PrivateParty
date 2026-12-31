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
