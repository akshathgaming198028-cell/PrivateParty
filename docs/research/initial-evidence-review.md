# Research Release: Initial Evidence Review

Date: 2026-12-28
Source release: `Research`
Scope: inventory and first-pass protocol triage only; encrypted/gameplay payloads are not yet fully decoded.

## CI asset bridge

- Workflow: `.github/workflows/import-research-assets.yml`
- Latest successful run: `52364018652`
- Artifact: `privateparty-research-assets` (`18079500759`)
- Downloaded archive: 59,664,173 bytes; 37 files; 80,723,153 bytes uncompressed.
- Workflow now triggers on Research release publish/edit events and can also be run manually. Release-event runs are filtered to tag `Research`.
- SHA-256 manifest is included in the artifact.

## Inventory observations

- `Ours.lobby.capture.pcap` and `Ours.lobby.capture.1.pcap` are byte-identical duplicates.
- `PCAPdroid.zip` contains ten PCAPs, including the waiting-island/modes capture, BR, Clash Squad, PvE zombie, character-tab, and group/invite captures.
- The 1.39 IL2CPP Studio export contains named C# stubs for `UDPSession`, `UDPMsgPacket`, `MatchmakingStartReq`, `MatchmakingSussNtf`, `RoomStateNtf`, `WaitingResponseHandler`, and `PlayerSpawnRegion`. The exported method bodies are stubs, so names/signatures are structural evidence, not implementations.
- The recovered Smokey server archive contains the Node server tree and protocol documentation for the newer client.

## 1.39 HTTP evidence

The Barbosa HARs show the 1.39 login/bootstrap path and lobby API traffic. Observed endpoint families include:

- Version check: `/live/ver.php`
- Login: `/MajorLogin`, `/GetLoginData`, `/GetPlatformProfile`
- Lobby bootstrap: `/LoginGetDesc`, `/LoginGetProfile`, `/LoginGetSplash`, `/LoginGetBroadcast`
- Player/lobby data: `/GetBackpack`, `/GetEPInfo`, `/GetMailList`, `/GetAttendance`, `/GetFriend`, `/GetGachaInfo`, `/GetPetList`, and others.

The captures include successful responses for most core endpoints. Several optional endpoints return 404 in the live capture; these should not automatically be treated as blockers.

## 1.39 TCP evidence

The waiting-island capture shows a persistent TCP connection on port 10701, with a second connection on 10702. The captured 1.39 app frames are consistent with the handoff's plain-protobuf framing description; this differs from the newer Smokey server's documented client-to-server AES framing.

The current `srv_139.py` is a sequential conversation replayer: each received TCP frame advances an index and emits the next captured response group. It does not route by decoded protocol/subcommand or maintain room/match state. This is a likely source of fragility once the client sends a different sequence of requests (for example, group actions, retries, or mode changes).

## 1.39 UDP evidence

The waiting-island capture contains substantial bidirectional UDP traffic on port 10112. The observed 1.39 packet header begins with `0x6c`; the command field is little-endian at bytes 3–4. In this capture:

- Client HELLO is a 28-byte packet with command 1.
- Client JOIN traffic includes a 780-byte packet with command 100.
- Frequent client keepalive/ACK traffic uses command 2.
- Server traffic includes recurring commands 1000 and 1001, plus command 1011 and reliable command families such as 104/105/117/135.
- The capture also contains larger command-500 packets, including 124-, 228-, and 332-byte examples.

This is evidence of an active game-session protocol, not merely a matchmaking ping. Payload interpretation and exact semantic mapping remain open.

The current `udp_match2.py` is a capture-stream responder keyed mainly on packet length (including the 780-byte join packet). It does not implement the complete session as a stateful protocol. Replaying a captured stream can make the client advance, but it is not yet proof that the client has received a coherent, session-specific match state.

## Smokey 2022 compatibility boundary

The recovered Smokey server is a valuable reference implementation for room/matchmaking/game-server architecture. Its bundled configuration/docs identify a newer 1.68/1.70-era client. Its TCP and UDP wire details must not be copied blindly into 1.39:

- 1.39 evidence points to plain-protobuf TCP app frames.
- Smokey's documented newer-client TCP path encrypts client-to-server payloads.
- UDP packet framing has common-looking elements, but 1.39 command distribution and payloads must be validated against the 1.39 captures and client export.

Therefore the useful reuse target is server-side behaviour and state-machine design, with a 1.39 protocol adapter—not a direct binary/protocol transplant.

## Runtime trace limits

Frida traces show `WaitingResponseHandler` construction/initialization and a `PlayerSpawnRegion` constructor call. The trace also reports that `WaitingGame` was not found/loaded during that observation. This does not prove why the client returns to the main screen, and it does not prove that a player spawn message was accepted. It does show that the investigation should trace the transition from match notification through UDP join and waiting-scene setup.

## Next investigation sequence

1. Decode and map 1.39 TCP messages by protocol/subcommand, especially the matchmaking success notification and its server address, secret, match ID, and prepare-token fields.
2. Reconstruct the waiting-island UDP exchange around the 780-byte command-100 join and map the server's first response sequence, reliability/ACK behaviour, and command-500 payloads.
3. Compare the 1.39 message flow with the Smokey matchmaker/room handlers, separating reusable state logic from version-specific serialization.
4. Replace sequential TCP replay and length-triggered UDP replay with stateful handlers only after the relevant 1.39 message shapes are established.
5. Trace the client-side waiting-scene transition and determine which required response/message is missing before changing spawn logic.

## Evidence discipline

Packet counts, endpoints, frame headers, request paths, and class/method names above are observations from the supplied assets. Semantic interpretations marked as likely/open are hypotheses. No claim is made that the current offline match flow is complete.
