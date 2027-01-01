# 1.39 Direct Zombie PvE gameplay message map

Date: 2027-01-01  
Branch: `feature/legendary-139-aux-tcp`  
Scope: static 1.39 client analysis and one retained direct Zombie PvE capture. No gameplay logic was implemented and no new APK was built during this research pass.

## Current device status — Build #54

The user tested Build #54 on device and confirmed:
- The session UID rewrite matches the UID returned by MajorLogin.
- The local player is now created as the owned player.
- The camera follows the character.
- Touch controls respond and the player can move and shoot.

The remaining behaviour is still replay-driven:
- The match shows the captured nickname `NeymarBBJr` and captured avatar Hayato, rather than the local saved profile (main menu currently shows Adam).
- Clothing is the captured/default outfit with a vest; weapons shown include MP5, bat and USP.
- Recorded firing, magazine changes, damage and zombie kills continue even while the user stands still.
- User-triggered shooting/reload does not change the replayed gameplay outcome.
- The match eventually returns to the main screen.

This confirms the ownership/camera/control gate, not authoritative gameplay.

## Build #55 profile candidate — device test pending

Build #55 changes only command-101 profile fields:
- Nickname from the persisted local profile.
- Avatar ID from the persisted local profile, with Adam fallback ID `102000004`.
- Clothing IDs from persisted `equipment.clothes_ids`, defaulting to `[0,0,0,0]`.
- UID remains the current authenticated MajorLogin UID.
- QWi remains `16777217`.
- Commands 107 and 143 remain untouched.
- Step 1 remains exactly +3000 ms.
- Skin colour remains 5; captured skill list remains unchanged because no local skill selection is persisted.

Validation/build:
- Protocol test #592: PASS.
- Full APK Build #55: PASS.
- Profile packet dry-run #40: PASS; exactly one command 101 rewritten, 22 command 107 and 9 command 143 byte-identical, CRC7/TEA checks passed.
- Artifact: `Barbosa139-srv-55`, ID `18389055969`, ZIP SHA-256 `6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337`.
- Signed APK SHA-256: `1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c`.
- Release: `https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/build139/Barbosa139-srv.apk`.

Build #55 still needs device confirmation. It is not intended to make shooting, reload, ammo or kills authoritative.

Build #55 scope clarification: the command-101 rewrite changes nickname, avatar ID, skin colour and clothes IDs only. It leaves avatar skills and the serialized weapon-skin-pair list unchanged; it also does not read the local profile's equipment.pve_primary_weapon, equipment.loadouts or equipment.weapon_skins. The 1.39 Zombie PvE menu's main-weapon choice is a separate pre-match flow: only the main weapon is selectable, while bat and USP are fixed; MP5 is the default main weapon. Therefore MP5/bat/USP appearing in Build #55 is not by itself a profile-sync failure and does not prove the separate main-weapon selection path is honored.


## Evidence provenance

- Bidirectional direct-PvE extraction run #41, workflow ID `53108438888`, artifact ID `18388963965`, artifact SHA-256 `50028d476a7c1b196774b895e2641795323bb5a2a60adae77d5ec4700c204139`.
- Decrypted UDP analysis run #42, workflow ID `53109647312`, artifact ID `18389901547`, artifact SHA-256 `8f0bc5c3ffbf6ac265e485abb7e8bb1b21f92390ecbb29c4ca294f05dd232f73`.
- Fire/reload/ammo disassembly run #228, workflow ID `53109647491`, artifact ID `18388759425`, artifact SHA-256 `e2457e72c118483443659f29388cbda3c0f6fd9e97da8e69bc02c457d382f939`.
- PvE damage/AI-death disassembly run #230, workflow ID `53110493804`, artifact ID `18390306669`, artifact SHA-256 `546a2e19e7609fd9041d0d24a45575886584c02c16024ce77aee7ee6370a4e22`.
- Kill-counter/UI disassembly run #231, workflow ID `53110723382`, artifact ID `18388984523`, artifact SHA-256 `886bbd0bc200c6399bc2b3adb27da2eb5d2b398484fcd1aa5a8b19e7561f21f9`.
- The extracted client-to-server stream is research-only. It is not wired into the runtime server.

The capture contains 24,543 client-to-server packets over 907,871 ms and 38,030 server-to-client packets over 913,244 ms.

## Captured command counts

Counts below are from this one direct Zombie PvE capture.

| Direction | Command | Enum | Count |
|---|---:|---|---:|
| Client → server | 104 | RUDP_START_FIRE | 263 |
| Client → server | 105 | RUDP_STOP_FIRE | 241 |
| Client → server | 108 | RUDP_CHANGE_INVENTORY_ON_HAND | 28 |
| Client → server | 111 | RUDP_PICKUP_INVENTORY | 39 |
| Client → server | 113 | RUDP_USE_INVENTORY | 38 |
| Client → server | 133 | RUDP_START_RELOAD | 40 |
| Client → server | 134 | RUDP_STOP_RELOAD | 38 |
| Client → server | 145 | RUDP_CONFIRM_SERVERFORCE_SYNC_PLAYER_STATE | 31 |
| Client → server | 248 | RUDP_FULL_AMMO | 6 |
| Client → server | 253 | RUDP_PVE_TAKE_DAMAGE | 1,589 |
| Client → server | 433 | RUDP_REQUESTREVIVE | 2 |
| Server → client | 103 | RUDP_MATCH_END | 1 |
| Server → client | 106 | RUDP_TAKE_DAMAGE | 470 |
| Server → client | 107 | RUDP_DEAD | 22 |
| Server → client | 207 | RUDP_WEAPON_AMMO_IN_CLIP_SYNC | 114 |
| Server → client | 419 | RUDP_AI_DEAD | 185 |
| Server → client | 431 | RUDP_PVE_ROUND_NOTIFY | 9 |
| Server → client | 432 | RUDP_PVE_PLAYER_DAMAGE | 1,328 |
| Server → client | 435 | RUDP_NOTIFYREVIVE | 42 |

Command 107 is the player-death event, not the zombie-kill event. The zombie/AI death notification is command 419.

## Fire and reload input

### Command 104 — START_FIRE

Confirmed client senders:
- `PlayerNetwork.OnWeaponLift` at RVA `0x0094E280` sends command 104 with start-fire state `READY=1`.
- `PlayerNetwork.StartFiring` at RVA `0x00951D10` sends command 104 with state `FIRE=2`.

Request DTO: `_C_BTOw`
- QWi uint at object offset +0x08.
- Weapon ID uint at +0x0C.
- Tick/count uint at +0x10.
- Start-fire state enum `_zTxp_f` at +0x14.

Enum `_zTxp_f`:
- NONE = 0
- READY = 1
- FIRE = 2

The sampled 16-byte request starts with QWi `0x01000001`, weapon ID `100001`, a tick value and state. This command represents weapon-ready/firing state; it is not by itself the hit/damage event.

Client receive/replication methods also exist:
- `PlayerNetwork.SyncStartFire(byte)` at `0x00952FC4`.
- The registered receive handler for the remote-player start-fire DTO is `UekDT_u_u007F_u0080__Vr`.

### Command 105 — STOP_FIRE

Confirmed sender:
- `PlayerNetwork.StopFire` at RVA `0x00951A48`, sends command 105.

The sender constructs `BDVMLj_`, whose metadata fields are:
- QWi uint at +0x08.
- Integer state/weapon parameter at +0x0C.
- uint state/ammo parameter at +0x10.

The captured decrypted payload is 14 bytes. Follow-up run #232 disassembled BDVMLj__Serialize at 0x02165CCC: it writes exactly three 32-bit fields (12 bytes: QWi, int, uint). The sender method uses BDVMLj_, but the observed command-105 wire payload is 14 bytes. The final two bytes are therefore not explained by this DTO serializer; there may be another sender variant or an extra extension. Do not hard-code a 12-byte parser or assume the tail is padding.

Remote receive methods:
- `PlayerNetwork.SyncStopFire()` at `0x0094AC4C`.
- Receive handler `UekDT_u_qZ_u0080EPq`.

### Command 133 — START_RELOAD

Confirmed sender:
- `PlayerNetwork.OnWeaponReloadStarted(float)` at RVA `0x0094E524`, sends command 133.

Request DTO: `Zaf_MKF`
- QWi uint at +0x08.
- Reload-duration float at +0x0C.
- Weapon ID uint at +0x10.

A sampled payload decodes as QWi `0x01000001`, duration `1.32f`, weapon ID `100001`.

Remote receive method:
- `PlayerNetwork.SyncStartReload(float)` at `0x00954A6C`.
- Receive handler `UekDT_u_au0081u007FW__F`.

### Command 134 — STOP_RELOAD

Confirmed sender:
- `PlayerNetwork.OnWeaponReloadFinished()` at RVA `0x00954158`, sends command 134.

Request DTO: `BDVMLj_`
- QWi uint at +0x08.
- Current clip/ammo integer at +0x0C.
- Weapon ID uint at +0x10.

A sampled payload decodes as QWi `0x01000001`, ammo value `48`, weapon ID `100001`.

Remote receive method:
- `PlayerNetwork.SyncStopReload(HhTcxLg)` at `0x0095012C`.
- Receive handler `UekDT_u__q_YstJ`.

These 104/105/133/134 messages communicate fire/reload state. They do not replace the PvE hit report in command 253.

## Command 253 — PVE_TAKE_DAMAGE (actual PvE hit report)

Confirmed sender:
- `NetworkAIPawn.TakeDamage` at RVA `0x01304EB4`.
- Its PvE branch sets command `253` at `0x01305618`.
- The shared send call is `GameFacade.Send` at `0x013057D4`.

DTO: `hSwTHu007FP`, serialized payload length 95 bytes in the capture.

Fields and offsets (object offsets; serialized payload starts at the first field):
| Field | Offset | Type | Evidence/sample |
|---|---:|---|---|
| `Gt_RoVW` | +0x08 | uint | Target AI/network ID; sample `0xAE000003`. |
| `Xq_ZeP_` | +0x0C | ushort | Auxiliary value; sample `23`. |
| `YJ_BOXB` | +0x10 | uint | Packed damage and damage type. Sender packs damage in low 24 bits and type in high 8 bits; sample `0x02000017` = damage 23, type 2. |
| `M__Vddr` | +0x14 | uint | Source player QWi; sample `0x01000001`. |
| `u0082C_u0081hyC` | +0x18 | int | Additional hit/weapon parameter; sample `8`, exact gameplay label not yet proven. |
| `_pIpufU` | +0x1C | byte | Damage-type byte; sample `2`. |
| `Eu0081nPccr` | +0x20 | uint | Tick/time value; sample `322`. |
| `u0080kLPXxu` | +0x24 | float | Additional hit parameter; sample `0.0`. |
| `u0081xnMTu0080r` | +0x28 | List<float> | Hit-detail list; sample contains 16 floats. Individual float meanings remain unresolved. |

The capture has 1,589 command-253 reports. This is the important client-to-server damage path: the local server must validate the target, source player, weapon/hit parameters and damage, then update its own AI health. Merely accepting START_FIRE/STOP_FIRE does not make zombies take damage.

## Magazine/ammo state — command 207

Server-to-client command 207 is `RUDP_WEAPON_AMMO_IN_CLIP_SYNC`, observed 114 times.

DTO: `YNZT`
- QWi uint at +0x08.
- `JPtvYsD` uint at +0x0C.
- `MEU_ifX` uint at +0x10.

Handler path:
- `UekDT_u_Xbp_j_R` at RVA `0x00AD3DF8` receives the DTO and resolves the player.
- It calls `PlayerNetwork.SyncWeaponAmmoInClip(YNZT)` at `0x0094F808`.
- That method reads the two uints at +0x0C and +0x10 and passes them to `lu0080_Ek_l(uint,uint)` at `0x01609608`.

Sample command-207 payloads:
- `00000000 a1860100 30000000`: first field 0, second field 100001, third field 48.
- `00000000 a9860100 14000000`: first field 0, second field 100009, third field 20.

The samples strongly indicate weapon ID and ammo-in-clip values in the last two fields. Follow-up run #232 disassembled _BB_wuZ_lu0080_Ek_l at 0x01609608: PlayerNetwork.SyncWeaponAmmoInClip passes message +0x0C as the first argument and +0x10 as the second; the helper uses both to update the corresponding weapon/item object through a virtual method. Samples (100001, 48) and (100009, 20) identify the values as weapon ID and clip ammo with high confidence. The 12-byte DTO has no separate reserve-ammo field. The first QWi field (sample 0) is used earlier by the handler to resolve the player. This is the server-originated magazine state that is currently replayed independently of the user's reload input.

## Full-ammo command 248

- Client-to-server command 248 (`RUDP_FULL_AMMO`) appears 6 times; sampled payload length is 10 bytes.
- One sample: QWi `0x01000001`, uint `1013`, float `1.0`.
- A send call for command 248 occurs in `Player.StartSkyDiving` at RVA `0x008EADCC` (method starts `0x008EAA44`).
- The trigger/meaning of the second uint and float are not fully established. Do not treat every command-248 packet as an unconditional ammo grant.
- The client has a receive handler `UekDT_u_tgzu0080_Cl` for DTO `jIpQuzy` (QWi plus bool), but this capture contains no server-to-client command-248 packet.

## Damage feedback and zombie death

### Command 432 — PVE_PLAYER_DAMAGE

Server-to-client command 432 appears 1,328 times. Sample payload is 8 bytes:
- First uint: player QWi (sample `0x01000001`).
- Second uint: damage amount (samples `23`, `46`, `69`).

This is consistent with a per-player damage/total-damage update. `Player.OnPlayerTotalDamageChanged(uint,uint)` exists at RVA `0x00913688`; the exact command-432 registration/handler edge is not yet closed.

### Command 419 — AI_DEAD

Server-to-client command 419 appears 185 times. Payload is 13 bytes and matches this handler path:
- `yTXBUny.jsIDJHu007F` at RVA `0x00E62044`.
- Signature accepts AI QWi, killer/player QWi, int death reason, bool flag.
- It resolves the AI by the first QWi and calls `NetworkAIPawn.Dead(int,QWi,bool)` at `0x01308940`.

A sample decodes as:
- AI ID `0xAE000003`.
- Killer QWi `0x01000001`.
- Death reason `-2`.
- Bool flag `1`.

This is the zombie/AI death notification. It is distinct from command 107 (`RUDP_DEAD`), which is the player-death event.

### Kill-counter UI path

- `Player.OnPlayerPVEKillCountChanged(uint,uint)` at RVA `0x00919940` passes the new count into `UIModelMatch.UpdatePVEEmemyKillCount(int)` at `0x00F85D0C`.
- `UIModelMatch.UpdatePVEEmemyKillCount` stores the PVE enemy kill count in the match UI model.
- The exact network command that invokes `Player.OnPlayerPVEKillCountChanged` is not yet directly mapped. Do not claim a one-to-one command-419-to-counter update until that dispatch/event edge is proven.

## Match end — command 103, not stream exhaustion

The direct PvE server-to-client stream contains one command 103 at `900442 ms`. The server stream continues through `913244 ms`, around 12.8 seconds later. The client stream also continues after the match-end packet. The return-to-menu transition is therefore message-driven, not caused by the replay stream simply running out.

Actual game handler path:
- `UekDT_u_dyu0080wQUb` at RVA `0x00AC7FA8`.
- DTO `GSwbdM_`: byte `GcgApGW` at +0x08 and ushort `z_NOyuC` at +0x0A.
- The handler reads both fields and passes them to `yTXBUny.d__Ilu0080b` at `0x00E6788C`.
- First byte is enum `c__XQ_S`:
  - `None = 0`
  - `PVEWin = 1`
  - `PlayerDead = 2`
  - `TimeOut = 3`
- Captured command-103 payload `03 02 00` therefore means `TimeOut`, with secondary ushort `2`.
- The second ushort is forwarded into the PVE result model (stored at a model field offset +0x24); its semantic label remains unresolved.

For a deliberate terminal result, the server must send command 103 with `PVEWin=1` for a win or `PlayerDead=2` for a loss. `TimeOut=3` is the captured ending. The required second ushort must also be supplied; do not invent its semantic meaning or assume the captured `2` is universal.

Correction to the earlier run-#229 note: `RobotClient.GameBase.OnMsgMatchEnd` at `0x024027F8` is a stress-test client path and does not inspect the DTO fields. The actual game UekDT handler above does read the fields and forwards the first byte as the match-end enum. Run #233 maps the command-103 registration MethodInfo pointer 0x02E00634 to UekDT_u_dyu0080wQUb__MethodInfo and code RVA 0x00AC7FA8. The command-103 registration callsite is 0x00AD8F94 and delegate creation is 0x00AD8F68. The raw delegate function pointer itself remains unresolved, but the MethodInfo-to-code mapping closes the production handler identity.

## What the local server must do

To make the player's input count, the local server must stop treating the captured server-to-client stream as the game state. It needs its own per-session PvE state and must:

1. Accept command 104/105 and track the player's weapon/fire state.
2. Accept command 133/134 and validate reload timing, weapon ID and magazine/reserve changes.
3. Accept command 253, validate the hit report against the current AI/weapon state, and apply damage to the target AI.
4. Process command 248 only according to its verified full-ammo semantics.
5. Generate command 207 magazine updates from its own ammo state.
6. Generate command 432 damage updates from the damage actually applied.
7. Generate command 419 AI_DEAD when an AI reaches zero health, with the correct AI ID, killer QWi, reason and flag.
8. Maintain the PVE kill counter, round notifications (431), player damage/death/revive (106/107/435), and terminal result (103).
9. Send a win/loss result through command 103 rather than relying on captured-stream exhaustion.

The captured 104/105/133/134/253 client packets are evidence of inputs; the captured 207/419/432/431/103 server packets are examples of state/results. Do not replay those recorded outcomes once live state is implemented.

## Current next action

Test Build #55 and provide the new `srv139.log`. Verify local nickname, Adam avatar and saved clothes while confirming camera/controls still work. Expected replayed movement, fire, magazine and kills are not a Build-55 regression; this candidate changes profile identity only.

After the Build-55 profile check, the message map is sufficient to plan the local authoritative PvE state engine. No gameplay logic has been added in this research pass. Preserve Step 1 at +3000 ms and the command-101 ownership/QWi invariants.


## Serializer follow-up — run #232

- Workflow run #232 / ID 53112907446, artifact 139-spawn-narrow-method-bodies, ID 18390953055, SHA-256 da378721c0874268a8632bcbb6e54597cc15f2335f3dfc566ea54b65650175fb.
- _C_BTOw_Serialize at 0x01742C4C writes four 32-bit fields: QWi, weapon ID, tick and fire-state enum. This confirms the 16-byte command-104 request layout.
- Zaf_MKF_Serialize at 0x01EBB37C writes QWi, float reload duration and weapon ID (12 bytes), confirming command 133.
- BDVMLj__Serialize at 0x02165CCC writes QWi, int and uint (12 bytes), matching command 134 but not the 14-byte command-105 capture.
- hSwTHu007FP_Serialize at 0x02251C4C confirms the command-253 field order and list serialization.
- _BB_wuZ_lu0080_Ek_l at 0x01609608 is the ammo-state update helper used by command 207.
- Registration-trace follow-up run #233 is pending to map the handler MethodInfo pointer to the production handler RVA; no gameplay logic changed.


## Handler-registration follow-up — run #233

- Workflow run #233 / ID 53113414574, artifact 139-spawn-narrow-method-bodies, ID 18390799982, SHA-256 5095484bc936444da1d9638a79ba9ede374323cddf1593f8420b077c812abdd9.
- Command 103 registration callsite 0x00AD8F94 creates the delegate at 0x00AD8F68. Its MethodInfo pointer 0x02E00634 resolves to UekDT_u_dyu0080wQUb__MethodInfo and production handler RVA 0x00AC7FA8.
- Command 133 registration maps to UekDT_u_au0081u007FW__F at 0x00AE3644 (callsite 0x00ADA5A0); command 134 maps to UekDT_u__q_YstJ at 0x00AE11F8 (callsite 0x00ADA60C).
- The raw runtime delegate function-pointer table values remain unresolved, but the MethodInfo pointer map now ties the registrations to exact code RVAs.
- This was static analysis only; no APK or gameplay logic changed.


## 2027-01-01 — Build #55 device confirmation and first authoritative-ammo trace

### Build #55 device result (user-confirmed)

- Match name now displays the saved local nickname **JamesTasin**, replacing captured NeymarBBJr.
- Avatar is **Adam**, matching the main-screen selection.
- Clothing resolves to default/starter appearance; runtime log reports the saved clothes fallback as `[0,0,0,0]`.
- Camera follow and touch controls remain functional.
- User can trigger shooting and reload animations/actions, but they do not affect the replayed outcome.
- Kills, magazine/ammo display, match timer, HP and other match state continue ticking from the captured server stream.
- The command-101 rewrite log for this test reports `session_uid=611577350`, `qwi=16777217`; the UID is the active MajorLogin session value.
- This closes Build #55's profile/ownership regression check. It does not establish live ammo or gameplay authority.

### Weapon appearance versus replayed ammo

The command-101 profile rewrite does not serialize the local PvE primary-weapon selection. The PvE menu's main-weapon selection is a separate pre-match flow. Existing 1.39 menu research identifies MP5 as the default main weapon, with bat and USP fixed; therefore seeing MP5/bat/USP is consistent with the game's default/fixed PvE loadout and does not prove those weapon IDs came from the captured replay. **The ammunition values and kill events are a separate matter: the device test confirms those continue to come from the captured server stream.** The exact command path that applies the pre-match selected main weapon remains separate research.

### Command 207 — server magazine sync (confirmed)

- DTO: `YNZT`, three uints: QWi at object +0x08, weapon ID at +0x0C, clip count at +0x10.
- Receive path: `UekDT_u_Xbp_j_R` at RVA `0x00AD3DF8` receives `YNZT`, resolves the player, and calls `PlayerNetwork.SyncWeaponAmmoInClip` at `0x0094F808`.
- `PlayerNetwork.SyncWeaponAmmoInClip` reads +0x0C and +0x10 and passes them as the two arguments to inventory manager `_BB_wuZ.lu0080_Ek_l` at `0x01609608`.
- The helper looks up the weapon item by weapon ID and invokes its virtual ammo-update method with the second argument. Captured examples (weapon 100001, clip 48) and (weapon 100009, clip 20) confirm the pair as weapon ID and magazine count. There is no separate reserve-ammo field in this 12-byte DTO.
- `YNZT` deserializer and the production command-207 registration edge are still to be checked in the focused follow-up; the receiver method/dataflow is confirmed.

### Commands 104, 133 and 134 — client request fields (confirmed)

- Command 104 DTO `_C_BTOw`: QWi uint, weapon ID uint, tick uint, fire-state enum. `READY=1`, `FIRE=2`. `PlayerNetwork.StartFiring` at `0x00951D10` sends command 104 with state FIRE; weapon-lift path sends READY.
- Command 133 DTO `Zaf_MKF`: QWi uint, reload-duration float, weapon ID uint. `PlayerNetwork.OnWeaponReloadStarted(float)` at `0x0094E524` sends it.
- Command 134 DTO `BDVMLj_`: QWi uint, current clip/ammo int, weapon ID uint. `PlayerNetwork.OnWeaponReloadFinished` at `0x00954158` obtains the current clip value from the weapon object and sends it.
- These send methods emit action messages; no blocking server acknowledgement/wait is visible in the sender bodies. Command 134 carrying the client's current clip value is evidence the client has a local clip value at reload completion. The exact per-shot local decrement path is not yet closed.

### Capture counts (one direct Zombie PvE recording)

| Command | Direction | Count |
|---:|---|---:|
| 104 START_FIRE | Client → server | 263 |
| 207 WEAPON_AMMO_IN_CLIP_SYNC | Server → client | 114 |
| 133 START_RELOAD | Client → server | 40 |

The command-104 count includes both READY and FIRE states; it must not be interpreted as 263 individual bullets. The command-207 count is 114 separate server ammo updates. A direct one-decrement-per-104 implementation is therefore **not yet justified**.

### Smallest candidate and validation logs (proposal only; no build)

1. First establish the client's local per-shot consumption cadence and whether one FIRE-state 104 corresponds to a trigger-down/burst rather than an individual bullet. Run #234 adds the weapon fire/update methods and command-207 handler registration to the narrow disassembly.
2. For the first isolated single-shot test only, initialize a server-owned clip count from a known weapon state, accept a validated FIRE input, decrement exactly once only if the method/cadence trace proves it represents one shot, then emit command 207 with QWi, weapon ID and new clip count.
3. Suppress recorded command-207 packets for that session/weapon while the live ammo test is active; otherwise the recorded value will overwrite the candidate state. Do not suppress unrelated replay events yet.
4. Do not decrement for READY=1, duplicate/retransmitted input, STOP_FIRE, or reload-start. Reload completion (134) supplies the client's reported current clip, but server validation/reload rules still need mapping.

Proposed stage logs:
- `PVE ammo input: cmd=104 qwi=%u weapon_id=%u tick=%u state=%u accepted=%s reason=%s`
- `PVE ammo state: source=local_fire qwi=%u weapon_id=%u before=%u delta=-1 after=%u`
- `PVE ammo send: cmd=207 qwi=%u weapon_id=%u clip=%u seq=%u`
- `PVE ammo replay suppressed: cmd=207 weapon_id=%u recorded_clip=%u live_clip=%u seq=%u`
- `PVE ammo conflict: weapon_id=%u recorded_clip=%u live_clip=%u winner=live|recorded`

Expected single-shot evidence: one accepted shot, one decrement, one live command 207, and a replay-suppression log showing the captured clip update was not allowed to win. If the recorded value still reaches the client, the log must identify that conflict rather than silently overwrite state.

### Focused follow-up

Run #234 (workflow ID `53116527547`) is inspecting `iM_O` weapon fire/update methods, inherited `PwddaVy` ammo-update methods, the command-207 handler, and callers of `PlayerNetwork.StartFiring`. This is static research only; no gameplay logic or APK build has been made.


## 2027-01-01 — Command-207 wire layout clarified; per-shot event remains open

The 1.39 YNZT DTO is three uint32 fields (12 bytes):
- Wire/decrypted payload offset +0x00: QWi (QWiJtu0081D, DTO object offset +0x08).
- Wire offset +0x04: weapon/item ID (JPtvYsD, DTO object offset +0x0C).
- Wire offset +0x08: clip count (MEU_ifX, DTO object offset +0x10).

The receiving path PlayerNetwork.SyncWeaponAmmoInClip(YNZT) at RVA 0x0094F808 loads DTO object offsets +0x0C and +0x10, then branches to _BB_wuZ.lu0080_Ek_l(uint,uint) at 0x01609608. That helper uses the first value to locate the weapon item and calls the weapon object's virtual ammo-update method with the second value. Captured decrypted payloads:
- 00 00 00 00 A1 86 01 00 30 00 00 00 = QWi 0, weapon ID 100001, clip 48.
- 00 00 00 00 A9 86 01 00 14 00 00 00 = QWi 0, weapon ID 100009, clip 20.
There is no reserve-ammo field in this DTO. The sample QWi is zero; do not substitute the PvE player's QWi 0x01000001 into command 207 without proving the server's player-routing/serialization requirement.

Exact per-projectile local shot event is not yet confirmed. PlayerNetwork.StartFiring at 0x00951D10 sends command 104, but that method writes a fire-state packet (QWi, weapon ID, tick, state) and is not evidence of one bullet. PlayerNetwork.UpdateBehavior at 0x00951E9C is a per-frame behavior update and must not itself be equated with a shot. Static type metadata shows the active weapon class iM_O and candidate update/fire methods; the next narrow disassembly targets those methods and the inventory ammo helper. No ammo candidate/build is authorized until a specific validated per-bullet method, its input/validation reads, and its exact cadence are proven.
