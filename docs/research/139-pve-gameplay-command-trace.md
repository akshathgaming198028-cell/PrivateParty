# PrivateParty 1.39 — direct Zombie PvE gameplay command trace

Date: 2027-01-01
Scope: exact 1.39 build, direct Zombie PvE capture (mode 101), Normal.
Policy: analysis only; no gameplay logic or APK build.

## Evidence

- UDP analysis run #42, workflow run ID 53109647312, commit 8d51d73aa18e5941ff0c3b57f08bd66c5dc0ead6.
- Artifact 139-decrypted-udp-payload-structure, ID 18389901547, SHA-256 8f0bc5c3ffbf6ac265e485abb7e8bb1b21f92390ecbb29c4ca294f05dd232f73.
- Exact 1.39 method disassembly run #228, workflow run ID 53109647491.
- Artifact 139-spawn-narrow-method-bodies, ID 18388759425, SHA-256 e2457e72c118483443659f29388cbda3c0f6fd9e97da8e69bc02c457d382f939.
- Client stream extraction is a separate research-only stream. It is not part of the server runtime replay.

## Directional packet counts

The captured client→server stream contains 24,543 packets over 907,871 ms. The server→client stream contains 38,030 packets over 913,244 ms.

| Direction | Command | Protocol label | Count |
|---|---:|---|---:|
| Client→server | 104 | RUDP_START_FIRE | 263 |
| Client→server | 105 | RUDP_STOP_FIRE | 241 |
| Client→server | 133 | RUDP_START_RELOAD | 40 |
| Client→server | 134 | RUDP_STOP_RELOAD | 38 |
| Client→server | 253 | RUDP_PVE_TAKE_DAMAGE | 1,589 |
| Client→server | 248 | RUDP_FULL_AMMO | 6 |
| Client→server | 433 | RUDP_REQUESTREVIVE | 2 |
| Server→client | 207 | RUDP_WEAPON_AMMO_IN_CLIP_SYNC | 114 |
| Server→client | 106 | RUDP_TAKE_DAMAGE | 470 |
| Server→client | 107 | RUDP_DEAD | 22 |
| Server→client | 419 | RUDP_AI_DEAD | 185 |
| Server→client | 431 | RUDP_PVE_ROUND_NOTIFY | 9 |
| Server→client | 432 | RUDP_PVE_PLAYER_DAMAGE | 1,328 |
| Server→client | 435 | RUDP_NOTIFYREVIVE | 42 |
| Server→client | 103 | RUDP_MATCH_END | 1 |

These counts apply only to this one retained direct PvE capture. Protocol labels are enum labels; counts do not independently prove every field's semantics.

## Fire and reload methods — exact 1.39 disassembly

Outgoing local actions:
- PlayerNetwork.StartFiring(iM_O) at RVA 0x00951D10 calls GameFacade.Send with message ID 0x68 = command 104.
- PlayerNetwork.StopFire(iM_O) at RVA 0x00951A48 calls GameFacade.Send with message ID 0x69 = command 105.
- PlayerNetwork.OnWeaponReloadStarted(float) at RVA 0x0094E524 calls GameFacade.Send with message ID 0x85 = command 133.
- PlayerNetwork.OnWeaponReloadFinished() at RVA 0x00954158 calls GameFacade.Send with message ID 0x86 = command 134.

Receive/replication counterparts:
- PlayerNetwork.SyncStartFire(byte) at RVA 0x00952FC4.
- PlayerNetwork.SyncStopFire() at RVA 0x0094AC4C.
- PlayerNetwork.SyncStartReload(float) at RVA 0x00954A6C.
- PlayerNetwork.SyncStopReload(HhTcxLg) at RVA 0x0095012C.

This establishes the fire/reload client methods and message IDs. The command dispatch registration and exact local-vs-remote receive path still need a dedicated trace. Do not assume a one-to-one acknowledgement for every input.

## Magazine/ammo state

- PlayerNetwork.SyncWeaponAmmoInClip(YNZT) at RVA 0x0094F808.
- Exact metadata TypeDef YNZT has three uint fields:
  - QWiJtu0081D at object offset +0x08.
  - JPtvYsD at +0x0C.
  - MEU_ifX at +0x10.
- The receiver reads the latter two fields and passes them to 0x01609608, metadata method lu0080_Ek_l(uint,uint), which spans 0x01609608–0x016096DC.
- Captured server→client command 207 occurs 114 times and has 12-byte decrypted samples, consistent with QWi plus two uint values.
- The two uints feed weapon ammo state. Their exact individual labels (clip count, reserve count, or another pair) have not yet been proved from the receiving helper's dataflow.

## Damage, death and kill state

- Client→server command 253 occurs 1,589 times; its protocol label is RUDP_PVE_TAKE_DAMAGE. Sampled decrypted payloads are 95 bytes. The exact field offsets, validation rules, and whether each packet is a hit report versus another PvE damage event remain unresolved.
- Server→client command 419 occurs 185 times and is labelled RUDP_AI_DEAD. This is the strongest captured zombie/AI-death event candidate.
- Server→client command 107 occurs 22 times and is labelled RUDP_DEAD; treat this as player-death state, not the zombie kill event.
- Player.OnPlayerPVEKillCountChanged(uint32,uint32) exists at RVA 0x00919940. Its invocation source is not yet linked to command 419.
- Server→client command 106 (RUDP_TAKE_DAMAGE) occurs 470 times and command 432 (RUDP_PVE_PLAYER_DAMAGE) occurs 1,328 times. The exact relation between these event families and player health updates remains to be traced.
- Client→server command 433 (RUDP_REQUESTREVIVE) occurs twice; server→client command 435 (RUDP_NOTIFYREVIVE) occurs 42 times.

## Match termination

The server→client stream contains one command 103 (RUDP_MATCH_END) at 900,442 ms. Packets continue in that same stream through 913,244 ms. Therefore the match-end transition is not simply caused by the captured stream running out: an explicit match-end packet appears about 12.8 seconds before the final packet.

The decrypted command-103 payload is three bytes: 03 02 00. Exact 1.39 metadata identifies DTO GSwbdM_ (TypeDefIndex 4616) with fields:
- GcgApGW: byte at object offset +0x08.
- z_NOyuC: ushort at object offset +0x0A.

The handler RobotClient.GameBase.OnMsgMatchEnd(GSwbdM_) is at RVA 0x024027F8. The exact meaning of the byte and ushort, and whether they encode win/loss/result or other match metadata, must be confirmed from the handler body. Do not label this capture as a win or loss yet.

## Server-side requirements implied by observed traffic

A genuine playable server must maintain session-local state rather than replay captured actions. At minimum, it needs:
- Validate fire and reload inputs (104/105/133/134) against the player's state.
- Maintain weapon clip/reserve ammo and emit command 207 when ammo state changes.
- Process PvE damage reports (253), maintain AI health/death and emit AI death events (419) from authoritative state.
- Maintain player health/death/revive and emit relevant damage/death/revive state (106/107/432/435).
- Maintain PvE round progression (431).
- Send a correctly formed match result/end message (103) when the server's own match state reaches a terminal condition.

This is a responsibility outline, not an implemented protocol contract. Exact DTO fields, dispatch handlers, validation rules, and packet order must be recovered before implementation. No guessed replies or payloads.

## Next research tasks

1. Complete run #229, which adds RobotClient.GameBase.OnMsgMatchEnd, OnMsgPlayerDead, OnMsgJoinMatchRes and OnMsgBattleStart to the focused disassembly set.
2. Map UDP command registrations 103/104/105/106/107/133/134/207/248/253/419/431/432/433/435 to exact DTO types and handler functions. The current registration-map trace still reports some delegate targets unresolved.
3. Disassemble DTO serializers and receiver helper lu0080_Ek_l to name ammo fields and determine command-253 field semantics.
4. Link command 419 to the AI death handler and Player.OnPlayerPVEKillCountChanged.
5. Confirm the two command-103 result fields from OnMsgMatchEnd before implementing win/loss.
6. Keep Build #55 device-profile verification separate; no Build #55 test result has been reported in this checkpoint.
