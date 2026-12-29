# Laptop Reliant Old Test (confirmed working for login, lobby and match; camera and spawn still broken)

## Config that worked (localConfig.json)
```json
{
  "serverUrl": "http://127.0.0.1:8088/",
  "CDNAddr": "http://127.0.0.1:8088/sbt/ABHotUpdates/",
  "verAddr": "http://127.0.0.1:8088/live/",
  "skipVersionCheck": true,
  "skipResourceDownload": true,
  "legacyGuest": false
}
```
Temp test location: Downloads folder on the phone.

## Base
- base_kill2 (naked 2++ build, Anniversary release) with the OBB pasted in.

## Kit (kit_v3.zip, outputs folder)
- start_all.bat: finds the connected authorized device, sets adb reverse for 8088, 10701, 10702, 8012, 6674, 13006, 10112, saves the PC Wi-Fi IP to pc_ip.txt, applies the root redirect only if su works, opens three windows.
- run_srv_next.py: HTTP runner on 8088 (uses alpha_srv_offline.py and srv_data/).
- tcp_by_content.py: lobby responder on 10701/10702, answers by request content; match-found after 3 s; match address rewritten to the PC Wi-Fi IP (no root).
- udp_match2.py: match UDP responder on 10112, replays udp_stream.json.
- lobby_by_content.json, tcp_seq_b.json, nextdata/, srv_data/, alpha_srv_offline.py: replies and logic.
- udp_stream.json: recorded lobby stream (kept in the user's uploads).

## Steps that worked
1. Device connected by USB, unlocked, USB debugging allowed, same Wi-Fi as the PC.
2. Run start_all.bat.
3. Open the game, tap Guest, then Start.

## Result
- Login, lobby, match hit, modes shown: yes.
- Weird camera angle in the lobby; character does not appear; no movement; countdown does not advance.

## Rebuild checklist
1. Unzip kit_v3, add udp_stream.json, keep srv_data/ and nextdata/ next to the scripts.
2. Put the config above at Android/data/com.dts.freefireth/files/localConfig.json.
3. Run start_all.bat with the device connected.
