# 1.39 UDP ping and reliable-ACK diagnostics

Date: 2027-01-01

## Findings

### Ping message shape

The exact 1.39 IL2CPP metadata defines:

- `C2S_UDP_Ping_Req` (TypeDefIndex 9773), field `SendTickCount` as Int32 at object offset `+0x08`; serializer/deserializer methods at `0x0205569C` and `0x020556D8`.
- `S2C_UDP_Ping_Res` (TypeDefIndex 9774), the same Int32 `SendTickCount` at `+0x08`; deserializer/serializer at `0x01AC4378` and `0x01AC43B8`.
- The client dispatch callback is `UekDT_u.jju_u007FWs(S2C_UDP_Ping_Res)` at RVA `0x00AEAFE4` (metadata type listing). Its body has not yet been included in the narrow disassembly artifact, so the exact client-side RTT calculation remains to be disassembled.

This strongly supports a command-3 ping request/response carrying the same client tick value, but the registration callsite/command constant and callback's RTT calculation still need direct instruction evidence.

### Existing server defect

Before this diagnostic patch, `srv_139.py` handled UDP command 2:
- 6-byte payload = reliable ACK bitmap.
- 4-byte payload = legacy heartbeat, echoed as the exact datagram.

It had no command-3 branch. Any command-3 ping request therefore received no live ping response from this server. That is a strong candidate explanation for the UI's 999+ ping, but the device log must confirm the client is actually sending cmd=3 in the affected match.

### Diagnostic-only server changes

Source commits:
- `05644f26a3bc896aee721a9acada6455ef65dcd3`: add cmd=3 response using the request's exact 4-byte SendTickCount; add per-heartbeat/per-ping server receive and echo timestamps; track reliable sent/ACKed/expired/pending totals; log each reliable packet dropped after three retries.
- `bbcd00585d2155ed39306d8720f5786854323a5f`: suppress captured cmd=3 response frames during timed replay, because their recorded SendTickCount belongs to the original capture and must not be sent as a live ping response.

No ammo, match-state, movement, kill, health, timer, or replay timing logic was changed. The only new network behavior is the live ping response required for the client ping callback; the rest is diagnostics. The server-side turnaround time is not the true client RTT: true RTT is computed by the client after it receives the echoed SendTickCount. The server log deliberately labels that value `client-measured` rather than inventing a number.

Expected log shapes:
- `UDP PING cmd=3 ... client_send_tick_ms=... server_rx_ms=... server_echo_ms=... server_turnaround_ms=... echoed_tick=... client_rtt_ms=client-measured`
- `UDP HEARTBEAT cmd=2 ... server_turnaround_ms=... client_rtt_ms=client-measured`
- `UDP ACK cleared=... pending_now=...`
- `UDP RELIABLE expired seq=... attempts=... pending_now=...`
- `UDP <stage> replay finished: ... reliable_sent=... reliable_acked=... reliable_pending=... reliable_expired=...`

## Replay timing assessment

The match replay is scheduled against a monotonic start time and each captured packet's relative `delta_ms`; the sender sleeps only until each recorded deadline. The UDP receive/ACK/heartbeat loop is a separate thread using a 50 ms socket timeout. This design can still create bursts or CPU contention if many frames share nearby deadlines, but it does not intentionally delay ping replies until the next replay frame. Average direct-PvE replay density is about 41.7 packets/second (38,030 packets over 913.244 seconds); average density alone does not explain 999+.

The current evidence does not include the full per-packet inter-arrival distribution or a device-side RTT trace, so it is not yet possible to rule out short replay bursts or scheduler contention. More importantly, the missing cmd=3 response is a concrete protocol gap and is a stronger initial suspect than replay spacing.

## Reliable ACK interpretation

The server tracks reliable replay datagrams by 16-bit sequence ID and removes them when the client's 6-byte ACK payload's base/mask acknowledges that sequence. The retry loop resends after 250 ms and drops after three retries. Before this patch, drops were silent and there was no end-of-replay pending/ACK/expiry summary. The new counters expose:
- reliable packets sent,
- acknowledged packets,
- packets still pending at the replay-finished snapshot,
- packets ultimately expired after retry exhaustion.

A final on-device match log is still required to report actual counts. A replay-finished snapshot may show pending packets that are later ACKed or expire; use the cumulative ACK/expiry logs to reconcile final state.

## Validation status / next step

- Run #234 exact 1.39 disassembly completed successfully; artifact `18393081056`, SHA-256 `d975c2c7ff8ed2d62a91516bff7498f9fa41081557b3a92b7b1eb61eaeb611fa`.
- Protocol tests passed on commit `05644f26a3bc896aee721a9acada6455ef65dcd3` (run `53117360131`). The follow-up test for commit `bbcd00585d2155ed39306d8720f5786854323a5f` is running as run `53117480459`.
- Candidate builds for both commits are running; do not install an older one if a newer diagnostic build completes.
- No device-side ping log has been captured yet. After the latest candidate build passes, one match must be run and `srv139.log` inspected. That is the evidence needed to report real cmd=3 send/echo observations and reliable ACK final counts before any ammo candidate.
- Next disassembly increment: include `UekDT_u.jju_u007FWs` at `0x00AEAFE4` and its registration callsite, to verify callback semantics and identify exactly where the client computes/display its RTT.


## Ping-response candidate build — 2027-01-01

The ping-response candidate is built and CI-verified:

- Workflow: **Build incremental Legendary 1.39 local match candidate**
- GitHub run number: **201** (run ID `53117480500`)
- Result: **success**
- Commit built: `bbcd00585d2155ed39306d8720f5786854323a5f`
- Artifact: `legendary-barbosa-139-match-replay-candidate` (artifact ID `18393127627`)
- APK inside: `Barbosa139-match-replay-candidate.apk`
- APK SHA-256: `b915281045f8b334d76f1d8c5ed9457fea59bcd29b8c73a694dc053ad7fdaac9`
- Artifact ZIP SHA-256: `c4c22e94d7168f8afd262f2015570dab284c6df1516856ec8d06517189a8341a` (not the APK hash)
- Direct artifact: https://github.com/akshathgaming198028-cell/PrivateParty/actions/runs/53117480500/artifacts/18393127627

The workflow log confirms the base APK SHA-256 was `1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c` (Build #55). The incremental patch reports: “Original client APK entries were copied; only app.imy was replaced.” The new server module and generated replay data are embedded in app.imy. The final signed APK is 788 MiB; package remains `com.tech.barbosa`, version `1.39.0`, min SDK 15 / target SDK 28, with armeabi, armeabi-v7a and x86 native libraries. Signature verification passed. The host redirect remains present in DEX as expected (old host count 0, localhost count 1).

Delta from the Build #55 base is the server-side UDP ping/heartbeat/ACK diagnostics and cmd=3 echo behavior plus the existing embedded server/data packaging. No client gameplay code, ammo logic, profile rewrite, command-101 fields, or Step 1 +3000 ms timing was changed. The separate build-139 workflow #57 also succeeded on the same server commit, but the incremental candidate #201 is the recommended candidate because it starts from the known-good Build #55 APK and replaces only app.imy.

## Client RTT callback chain

Run #235 (artifact `139-spawn-narrow-method-bodies`, ID `18391943737`) disassembled `UekDT_u_jju_u007FWs` at RVA `0x00AEAFE4`, the registered command-3 response callback. Registration map confirms command 3 at callsite `0x00AD8C34`, delegate creation at `0x00AD8C08`, MethodInfo `UekDT_u_jju_u007FWs`.

The callback reads `S2C_UDP_Ping_Res.SendTickCount` at DTO offset `+0x08` and passes it to `GCommon.PingCounter.PushPingPack(int)` at RVA `0x01A8C9B0`. This confirms the echoed tick is handed into the client's ping accounting path. The next narrow disassembly run #236 adds `PingCounter.PingSent`, `PushPingPack`, `PushPingValue`, and `CurrentPingValue` to inspect the exact elapsed-time calculation and aggregation.

## Device validation instructions

For one match using the candidate:
1. Client-side capture/log should show the outgoing cmd=3 request count (the previous affected match showed 87).
2. Count `UDP PING cmd=3` lines in `srv139.log`. Each line means a cmd=3 request arrived and the server sent its echo. Expected: server line count matches client cmd=3 send count, barring a packet lost before reaching the server.
3. Each line reports `client_send_tick_ms`, `server_rx_ms`, `server_echo_ms`, `server_turnaround_ms`, and the echoed tick. `server_turnaround_ms` is server processing time, **not** client RTT.
4. Read the actual displayed/client-measured ping after replies arrive. The current server log intentionally says `client_rtt_ms=client-measured`; it does not fabricate an RTT number. The exact client calculation is being traced in run #236.
5. For reliable delivery, reconcile the `reliable_sent`, `reliable_acked`, `reliable_pending`, and `reliable_expired` summary, plus individual ACK/expiry lines. A pending snapshot at replay finish is not necessarily final until subsequent ACK/expiry activity is accounted for.

No on-device post-fix match log has been captured yet. Ammo remains on hold pending ping/ACK validation. Keep the profile rewrite and Step 1 +3000 ms timing unchanged.


## Device confirmation — ping fixed (2027-01-01)

User tested the correct incremental ping candidate (#201) on device. The displayed client ping is now approximately **17–18 ms**, not 999+. Claude's device-log review reports **95 live cmd=3 server echoes** and approximately **0.1–0.2 ms server-side turnaround**. This closes the ping-fix acceptance test. The 17–18 ms value is the client-measured RTT; server turnaround is only local processing time.

### Reliable ACK counter log locations

The counters are emitted by `docs/server/srv_139.py`:
- Per acknowledged batch: `UDP ACK cleared=... pending_now=...` (currently emitted only when at least one pending packet is cleared).
- Retry exhaustion: `UDP RELIABLE expired seq=... attempts=... pending_now=...`.
- End-of-stream snapshot: `UDP <stage> replay finished: sent=... complete=... reliable_sent=... reliable_acked=... reliable_pending=... reliable_expired=...`.

They are written by `log()` to:
- `/sdcard/Android/data/com.tech.barbosa/files/srv139.log`
- `/sdcard/Download/srv139.log` (when shared Download access is available).

The end-of-stream summary is emitted only after the replay sender finishes its stream. If absent, inspect the full log for `UDP started`, `UDP replay failed`, and `UDP ... replay finished`; an incomplete stream or inaccessible/stale log copy can explain the missing summary. Existing ACK logging omits zero-clear ACKs, so absence of `UDP ACK` lines does not by itself prove no ACKs arrived. This is a diagnostics visibility gap, not evidence that ACK counters are wrong.

### Command-101 payload-length correction

The identity/profile rewrite does **not** preserve decrypted payload length. The tested profile rewrite shortened it by one byte: `payload_bytes_new=554` vs `payload_bytes_original=555`. Encrypted wire packet length remained **580 bytes**, and CRC7 changed and validated. The device accepted this packet and the ping candidate. Correct this in all prior records: the payload shrank by one byte; transport wire length stayed unchanged. Do not describe payload length as preserved.
