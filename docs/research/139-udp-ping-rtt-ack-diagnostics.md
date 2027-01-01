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
