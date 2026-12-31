# 1.39 command-150 RUDP header follow-up

Date: 2027-01-01
Branch: `feature/legendary-139-aux-tcp`
Base checkpoint: `4f0a3d639205391202573ed91c5061eaff597c68`
Evidence: run #33, artifact `139-decrypted-udp-payload-structure`, artifact ID `18344002263`, SHA-256 `0bb862962b8f84514642e74cdd6c15f9cb7bba5a14d3518e94dbfd2d0085377c`.

## Answer

The two captured command-150 datagrams do **not** show an RUDP fragment header. Their fixed 12-byte reliable header has a unique sequence ID and order ID per datagram; flag bit 0 is the TEA-encryption indicator used by the repository decoder, not a fragment-index/continuation field. The capture scanner found exactly two command-150 packets across its retained PCAPs, separated by 170 seconds. There is no same-sequence/order companion command-150 datagram in the exported scan.

This does not prove there is no application-layer segmentation or hidden reassembly elsewhere, because the artifact contains only command-150 packet records rather than the full raw PCAP packet timeline. It does rule out the earlier assumption that the 12-byte header visibly carries fragment index/total-length fields.

## Raw header evidence

Reliable header layout used by `tools/scan_139_cmd150.py`:
- byte 0: marker
- byte 1: CRC7
- byte 2: send option
- bytes 3-4: command (little-endian)
- bytes 5-6: sequence ID (little-endian)
- bytes 7-8: order ID (little-endian)
- byte 9: flags
- bytes 10-11: payload length (little-endian)

| Packet | Raw 12-byte header | Sequence | Order | Flags | Declared ciphertext length |
|---|---|---:|---:|---:|---:|
| A | `6c 42 02 96 00 51 0c a9 0b 01 20 00` | `51 0c` = 3153 | `a9 0b` = 2985 | `01` | `20 00` = 32 |
| B | `6c 4c 02 96 00 ea 23 27 23 01 20 00` | `ea 23` = 9194 | `27 23` = 8999 | `01` | `20 00` = 32 |

Both are server-to-client: `129.121.41.138:10112 -> 10.215.173.1:59793`.
- Packet A: timestamp 1797225966623668 us; decrypted payload 17 bytes.
- Packet B: timestamp 1797226136624095 us; decrypted payload 17 bytes.
- Time separation: 170,000,427 us.
- The decoder treats `flags & 1` as TEA encryption and decrypts the 32-byte ciphertext to the recorded 17-byte application payload. The 12-byte header exposes no fragment index or total-message-length field.

Decrypted payloads (17 bytes each):
- A: `26b5100079f601000d28faff0c00000000`
- B: `2580050012360200249efaff0c00000000`

## Important capture-scope correction

The UDP payload report places both command-150 packets in the **BR battle** phase at 119666 ms and 289666 ms. Command 150 is absent from the captured direct-PvE phase. Therefore these two short BR packets are not evidence of the direct Zombie PvE player-spawn/profile message.

The direct-PvE phase does contain a large server-to-client command-101 packet at 352 ms: 580 bytes on wire, 555 bytes after TEA decode (payload SHA-256 `82b189b7f3a306d943eb11654acbedb0c1986f25eae87ea93e65d859641266c9`). This is a stronger profile/state-message candidate than the 17-byte command-150 notification, but its schema and relation to player creation have **not** been established. Do not relabel it as the player profile without mapping its handler and fields.

## Consequence for the spawn investigation

- Do not inject a fabricated `_ChdTZA` object based on these two 17-byte payloads.
- The command-150-to-`_ChdTZA` handler binding remains unproven; the delegate resolver still reports unresolved.
- The apparent serializer-size contradiction is now best explained by a mistaken command/type association or by command 150 being a compact BR notification, rather than by an obvious RUDP fragmentation scheme.
- Next decisive check: inspect the complete raw PCAP around the two BR packets and trace the direct-PvE command-101 dispatch to its actual handler/type/serializer. The current run #33 artifact omits the raw PCAP and non-150 packet headers, so it cannot establish whether command-101 carries the full profile.

## Build status and invariants

No build, injection, APK patch, or device test was performed. Zombie PvE Step 1 timing remains exactly +3000 ms. The Build #50 login fix remains separate and device-confirmed.
