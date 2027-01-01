# 1.39 Offline Project: Handoff (PrivateParty)

Status date: 2026-12-27. Scope: 1.39 only. Personal, offline, bots, no multiplayer server, no PC, no USB.

This file is the full handoff. The same content is also available as a downloadable file in the chat.

## 1. Goal
- Personal offline 1.39 that runs on the tablet alone (Xiaomi Pad 6, v7a/v8a). No live service dependency.
- Flow: login screen (no load circle) -> Guest (offline) -> instant matchmake -> PVP_WaitingIsland -> walk with main-menu clothes -> countdown -> offline match with bots.

## 2. Base build and references
- Base: BarbosaReferenceOG.apk (merged APK+OBB, ~698,228,511 bytes). Release tag OGs.
  - https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/OGs/BarbosaReferenceOG.apk
  - Package com.dts.freefireth, versionName 1.39.0, ABIs armeabi, armeabi-v7a, x86.
- Not the base: base_kill2.apk (experiment, dex URLs changed), OG reference XAPK (unworked), Smokey 1.16/2019/2021/2022, Alpha (Smokey-Alpha.apk), Tap Build 1.7.16. Reference only.
- Reference data: nextdata bins, srv data, Python files (from Barbosa captures). Captures and HARs in section 9.

## 3. Devices
- Xiaomi Pad 6: main test device (v7a and v8a, not rooted).
- Samsung M56: ARM64 only, rarely used.
- Samsung J7 Prime: LineageOS 15 (Oreo), Magisk root, usually off.

## 4. Version check and download error
- The download error is a version check. 1.39 metadata contains remote_version, is_server_open, cdn_url, CheckVersion, versioninfo.
- Real reply (HAR, GET versionscommon.barbosasmobile.com/live/ver.php): remote_version "1.39.5", remote_option_version "1.39.5", cdn_url https://cdn.bsmobile.fun/live/ABHotUpdates/, server_url https://client.barbosasmobile.com/, is_server_open true.
- Hypothesis: APK 1.39.0 vs server 1.39.5 triggers the hot-update download, which fails offline. Not confirmed.
- Tap Build clears the same dialog with a NoVersionCheck flag (separate project).

## 5. Local config (localConfig.json)
- File: localConfig.json in Android/data/com.dts.freefireth/files/ (game reads via getExternalFilesDir).
- libanogs.so also has Android/data/com.tech.barbosa/files/localConfig.json. Open question, check only if not picked up.
- Keys 1.39 knows: skipVersionCheck, skipResourceDownload, legacyGuest, verAddr, CDNAddr, serverUrl, resetGuest, debugSkipRoomCheck, testIAPBundleAllPurchasable, BillboardDesc.
- Keys 1.39 does not know (older builds): ffaiTraining, preferExternalUnityPaymentShop.
- Proposed first test (config only, no code patch):

```json
{
  "skipVersionCheck": true,
  "skipResourceDownload": true,
  "legacyGuest": true,
  "debugSkipRoomCheck": true,
  "testIAPBundleAllPurchasable": true,
  "serverUrl": "http://127.0.0.1:8088/",
  "CDNAddr": "http://127.0.0.1:8088/sbt/ABHotUpdates/",
  "verAddr": "http://127.0.0.1:8088/live/",
  "BillboardDesc": ""
}
```

- Test focus: download screen clears; guest works with legacyGuest true. If guest fails, try legacyGuest false.

## 6. Login and lobby
- Login sequence (real HAR): connect.barbosasmobile.com/oauth/guest/token/grant (JSON uid, open_id, access_token) -> /MajorLogin (protobuf, JWT) -> /GetLoginData (protobuf, game TCP 129.121.41.138:10701) -> /GetPlatformProfile -> /LoginGetDesc (~14.8 KB) -> /LoginGetSplash -> lobby calls (/GetEPInfo, /GetBackpack, /GetMailList, /GetAttendance, /GetFriend, /GetGachaInfo, ...).
- Safe 404s offline: /pay/options/get, /pay/rebate/options/get, /GetEPSubscriptionBonusStatus, /GetInstallmentItems, /GetFreshActivityInfo, /ActivityTrigger.
- nextdata bins are valid protobuf real replies (login_desc, store, backpack, ep_info, clan_list, gift_store_details, pets, collections, collect_info).
- login_data*.bin variants point to 98.70.29.112:10890: rewrite the address before use.
- Nickname: INFERNUZZ69 (login_data) vs NeymarBBJr (_name_only, _uid). Pick one fixed name.

## 7. TCP lobby protocol (1.39)
- Plain protobuf (not 1.70 AES). Server to client: f1 user id (10980858), f2 protocol (3 = matchmaking), f4 subcommand, f5 body. Client to server: f1 subcommand, f2 body.
- GameOpeningInfo: request cmd 3 subcmd 7; reply cmd 3 subcmd 7 (~601 byte body). Decoded: 6 mode entries; f2 = -10800 (UTC-3). Field meanings inferred.
- 2022 handler does NOT send game_mode_name_list. Real server sends names for IDs 1, 15, 101. Candidate cause of the stuck island (unconfirmed).

## 8. Match (UDP 10112) and single-player
- Handshake: client hello 28 bytes (6c 0f 01 01, token 4c23ce920ec46551a4fe97d13bfdb6ba); server ack 14 bytes; server key string "mk-..." (40 bytes); client ping 12 bytes ~every 0.66 s, echoed once; join 780 bytes (cmd 100); battle packets 76 to 604 bytes.
- Header: byte 0 = 0x6c; byte 1 = CRC-7 of bytes 2 onward (verified 100%); byte 3 = message type (1 hello, 2 ack, 3 ping, 100 join); body after header looks random (likely encrypted/hashed). Not decoded.
- Alpha 11-byte header parser does NOT match 1.39.
- PC replay responder udp_match_once.py caused the ~520 packets/s storm (reference 60 to 140/s). Not an echo bug; udp_stream.json missing from zip.
- Matchmaking success: MatchmakingSussNtf (server_addr, secret, prepare_token); OnMsgJoinMatchRes stores server addr/port/token/match ID.
- Single-player: SinglePlayerGame, SingleplayerContext; errors JOINSINGLEPOOLFAIL, NOGAMESERVERAVAILABLE suggest single-player goes through matchmaking (strong lead).
- Bots: AddRobot, BotSpawnPoints exist.
- Scenes: PVP_WaitingIsland, pvp_waitingisland, billboard_waitingisland, uimatchmakingwaiting, bgm_ingame_island.

## 9. Captures, HARs and files
- PCAPdroid.zip: Barbosa 1.39 pcaps (SENT 1.39 waitin island and modes fix = island reference; zbi = PvE zombie; br phuss; clash squad; cs phuss; myeh booyah cs; invite and group join sqd; THE CHARACTER TAB; old 1.pcap; 2.pcap; PCAPdroid_15_Dec).
- HARs: HTTPToolkit_2026-12-12_19-01 and 2026-12-13_18-10 (real logins); 2026-12-13_18-12 (noise). Barbosa_Lobby.har. Ours_lobby_capture.pcap (same file as PCAPdroid_15_Dec).
- old_bs.zip: Alpha offline server, udp_match_once.py, patch tools.
- privateparty-139-embedded-backup.zip: recovered 2022 server (Node) and 1.39 progress notes.
- nextdata.zip: nextdata bins. sigma_test_server_v37_minimum_profile_response.zip: Sigma 1.0.113 Termux server. PROGRESS.md: duplicate of the backup progress note.

## 10. Anti-cheat and native notes
- 1.39 native libs: libtersafe2.so (Tencent TERSAFE), libtprt.so, libtpnsSecurity.so, libfuck.so, libyoume_voice_engine.so, libAudioPluginDtsXUltra.so, libil2cpp.so, libmain.so, libunity.so, libBugly.so.
- Alpha: none. Smokey 2022: libanogs, libanort, libff22guard, libmatchserver.
- Earlier notes: native patches and dex changes caused grey screens on 1.39. Not confirmed whether TERSAFE is the cause.
- TERSAFE test specs (tersafe-ab-test branch): og139_tersafe_stub_control.json (clean test: identity OBB, stub only), og139_no_tersafe_control.json, og139_tersafe_stub_test.json (mixes dex: avoid), og139_nospin_control.json. Results not recorded.

## 11. Method map and dump attempts (blocked)
- Method names readable; addresses not. Metadata version 23.
- Cpp2IL supports only 24 to 29: fails.
- Upstream Il2CppDumper: "may be protected", wrong registration.
- Free Fire fork (net7.0) with manual addresses 2d0c050 / 2d0c088: crashes at Init (IndexOutOfRange).
- libil2cpp .text entropy 5.4 (normal, not packed).
- Options: runtime dump on the rooted J7 Prime, or Ghidra headless cross-references on strings (not started).
- Workflows on claude-139-plan: dump-139.yml (push-triggered, log to docs/dump-logs/last-run.txt). recover-og.yml on main. dump-il2cpp.yml only on og139 branch.

## 12. Tap Build (separate, reference only)
- 1.7.16: Chaquopy server inside the APK, server URL redirect, NoVersionCheck flag, fixed-key signing. Boots to main menu; login via in-app server. Group, Play and full match not working.
- Pattern for embedding the server later. Don't mix code.

## 13. Sigma test server (reference)
- Termux: HTTP 3000, notification TCP 10300 (Cmd 1 and Cmd 2 answered with 0x02). Routes: majorlogin, getlogindata, logingetdesc, logingetprofile, logingetsplash, logingetbroadcast, getbackpack, getprofiles, getplayerpersonalshow, getplayerstats, getplayertcstats, getbattletag, getmatchstatshistory, getmaillist, getfriend, versioninfo, fileinfo. items.json ~6.9 MB. Target 1.0.113 (fields may differ).

## 14. Repo and tooling
- Repo akshathgaming198028-cell/PrivateParty. Branch claude-139-plan: docs/139-plan.md, docs/HANDOFF-1.39.md, .github/workflows/dump-139.yml, docs/dump-logs/last-run.txt.
- GitHub writes work (fine-grained token: Contents, Workflows, Actions). Revoke the token pasted in chat and make a new one. Never paste tokens in chat.
- Sandbox GitHub API often rate-limited: use direct release URLs with curl, or GitHub MCP tools.
- Release tags: 2021 (4th Anni), TapGame (The Soft Launch), Smokey (2022 Offline + LAN Reference), Anniversary (kill APK), work (Private Party Zip), TheAbsolutOG (1.39 OG reference), OGs (Barbosa 1.39 Reference), FriendMod (Spooky Night 1.39 friend APK), Example (Smokey 1.16 2018), Alpha (Smokey-Alpha.apk, v1.0.4.xapk).

## 15. Mistakes not to repeat
- Guessing patches or config values without static checks.
- Repeated install and test loops; logs and copy-paste for the user. Do static work on my side; ask only for one test or one file.
- runner.temp is not allowed in job-level env.
- Cpp2IL binary is not a zip.
- Claiming "can't push" without loading the deferred GitHub tools.
- Register-clobbering patch stubs (Tap Build SelectServer r0).
- Don't mix Alpha, Tap Build, 2018/2019/2021/2022, and 1.39 facts.

## 16. Open items (in order)
1. Test the proposed localConfig.json on the tablet (section 5).
2. If guest fails: legacyGuest false. If still failing: local server on device, or code change.
3. Version check 1.39.0 vs 1.39.5, only if the config test doesn't clear the download screen.
4. Offline entry: Play to SingleplayerGame. Needs method addresses (runtime dump or Ghidra on string cross-references; Alpha names OnBtnEnterGameSGClick and OnBtnLoginOfflineClick, find the 1.39 equivalents by name).
5. TERSAFE: run the clean control test before any native patch.
6. Camera and character spawn on the waiting island: after the offline entry point works.
7. Bots and full match: AddRobot, BotSpawnPoints; needs match state.
8. Final: embed the local server and version reply in the APK (Tap Build pattern), build on CI, install on the tablet.

## 17. Working rules
- 1.39 only. Other versions are references.
- Offline only, personal use, no redistribution.
- Phone-only final build. No PC steps.
- Static analysis first; tests only when a result matters.
- One change set per build; keep everything reversible.


## 2027-01-01 latest handoff checkpoint

Build #54 device validation confirms local ownership, camera follow and responsive controls. Build #55 is a profile-only candidate and still needs device validation. It uses saved nickname/avatar/clothes in command 101 while preserving session UID, QWi, commands 107/143 and Step 1 +3000 ms. The direct PvE fire/reload/damage/ammo/AI-death/match-end map is recorded in `docs/research/139-pve-gameplay-message-map.md`. No authoritative gameplay logic has been implemented; next action is Build #55 device test and log review.


## 2027-01-01 serializer follow-up

Command 207 magazine sync is now traced through PlayerNetwork.SyncWeaponAmmoInClip to _BB_wuZ_lu0080_Ek_l; its last two uints are high-confidence weapon-ID and clip-ammo fields. Command 105 still has a 14-byte capture versus the 12-byte BDVMLj_ serializer and needs a final extension/variant trace. Build #55 changes identity/avatar/clothes only; main PvE weapon selection is a separate pre-match path. Details: docs/research/139-pve-gameplay-message-map.md.


## 2027-01-01 — Handler registration MethodInfo mapping closed (run #233)

The registration trace now maps command 103's MethodInfo pointer 0x02E00634 to UekDT_u_dyu0080wQUb at code RVA 0x00AC7FA8. Registration callsite 0x00AD8F94; delegate creation 0x00AD8F68. Command 133 maps to UekDT_u_au0081u007FW__F at 0x00AE3644; command 134 maps to UekDT_u__q_YstJ at 0x00AE11F8. The raw runtime delegate function-pointer table remains unresolved, but MethodInfo-to-code mapping confirms the handler identities.

Run #233: workflow ID 53113414574; artifact ID 18390799982; SHA-256 5095484bc936444da1d9638a79ba9ede374323cddf1593f8420b077c812abdd9. Static analysis only; no gameplay logic changed.
