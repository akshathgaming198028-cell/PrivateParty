# Legendary Barbosa 1.39 — local match progress

## Foundation and build method

- The incremental candidate starts from the existing Barbosa139-srv.apk release asset.
- It replaces only assets/chaquopy/app.imy with the updated embedded server module and generated UDP capture data, preserves the rest of the APK entries, removes stale JAR signatures, then zipaligns and re-signs.
- It does not rebuild the client from the naked BarbosaReferenceOG.apk.
- The candidate passes the Python regression tests and APK signature verification. The latest match-replay candidate is awaiting device validation.

## Native architecture coverage

The integrated Barbosa base contains armeabi-v7a and x86 IL2CPP libraries, plus metadata version 23. No arm64-v8a IL2CPP library is present in this base. The Xiaomi Pad 6 can run the 32-bit ARM build; the 64-bit-only Galaxy M56 cannot run this APK as currently packaged. M56 support therefore needs a separate compatible 64-bit Barbosa client/native port or another verified Barbosa 1.39 build with arm64 support. This is a device-compatibility gate, separate from restoring match gameplay.

## Captured 1.39 endpoints routed locally

| Service | Local endpoint | Evidence / behavior |
| --- | --- | --- |
| HTTP API | 127.0.0.1:8088 | Existing embedded HTTP responder |
| Lobby TCP | 127.0.0.1:10701 | Captured lobby conversation |
| Auxiliary TCP | 127.0.0.1:10702 | Captured initial hello ACK and short keepalive ACK |
| Match UDP | 127.0.0.1:10112 | Local HELLO/WELCOME, encrypted match traffic and replay |

The login reply's second TCP endpoint is rewritten from 129.121.41.138:10702 to 127.0.0.1:10702.

The matchmaking-success TCP reply contains 129.121.41.138:10112 inside a nested protobuf message. The responder rewrites that exact string to 127.0.0.1:10112, adjusts nested protobuf lengths and the captured frame length, then replays the corrected response.

## Verified 1.39 UDP protocol

The protocol primitives are now checked against the actual 1.39 captures:

- CRC7 uses polynomial 0x09, MSB-first, over packet bytes beginning at offset 2. The implementation matches the observed CRC byte across the captured UDP packets.
- Encrypted payloads use the modified Tencent/QQ TEA construction: 16 rounds, little-endian key/block words, CBC chaining, the low-three-bit padding count, two salt bytes and seven trailing zero bytes.
- The 16-byte TEA key is extracted from MatchmakingSussNtf.secret.
- A captured 780-byte client cmd=100 request decrypts to 755 bytes. The captured 868-byte request decrypts to 844 bytes.
- The captured 108-byte server cmd=100 response decrypts to an 81-byte payload whose first four bytes are the successful zero result.
- Send options 1, 2 and 5 use the 12-byte header; send options 0 and 4 use the 8-byte header.
- The six-byte ACK payload is a little-endian 16-bit sequence base plus a 32-bit acknowledgement bitmap. The interpretation was checked against the captured reliable-packet sequence and client ACK progression.

These are observed 1.39 behaviors, not assumptions copied blindly from the 1.70 reference.

## Waiting-island and battle connection lifecycle

The 1.39 capture named SENT 1.39 waitin island and modes fix.pcap records two distinct UDP sessions:

1. Waiting-island session: HELLO/WELCOME, then a 780-byte encrypted cmd=100 request.
2. The server sends the local player join record (cmd=101), join-finished (cmd=130), entity binding (cmd=118), PRI/GRI replication (cmd=500/501) and movement/state traffic. The local player's PRI record has current and maximum HP set to 200.
3. The server sends cmd=110 BattleStart at approximately 44.4 seconds.
4. The client opens a second UDP connection and performs another HELLO/WELCOME.
5. The second connection sends an 868-byte encrypted cmd=100 request and receives the battle-stage stream.

The captured waiting stream contains 4,584 server packets over approximately 44.4 seconds. The battle stream contains 5,058 server packets over approximately 53.4 seconds.

This explains a major limitation in the old Python responder: it only triggered on the 780-byte request and did not handle the second 868-byte battle connection. It also lacked reliable sequence/ACK retransmission handling. The capture contains the player-spawn and replication messages, so the old missing-character symptom cannot be explained by an absence of captured player data alone. Correct delivery and client-side entity/camera processing still require device validation.

## Current embedded match implementation

The embedded UDP server now:

- validates 1.39 CRC7 and decrypts incoming TEA-protected packets;
- extracts the match secret from the captured MatchmakingSussNtf;
- sends the captured first-connection and second-connection WELCOME packets;
- loads a generated, compressed capture module from app.imy;
- replays the captured waiting-island stream for the 780-byte request and battle stream for the 868-byte request;
- tracks reliable sequence IDs from client ACK bitmaps and retransmits unacknowledged reliable packets.

The CI workflow downloads PCAPdroid.zip from the Research release, extracts the two streams, embeds the generated udp_capture_data.py module into the existing Barbosa APK, then signs the candidate. The capture data is generated during CI rather than committed as a large source file.

This is a first captured BR match-replay implementation, not yet a dynamic multi-mode match server. It still needs on-device verification for local player creation, camera attachment, movement controls, countdown and full-match transition. Other players' movement and match events are currently replayed from the captured session.

## Additional mode evidence

The Research PCAPs contain mode-specific MatchmakingSussNtf values:

| Capture | Map ID | Game mode | Match mode | Coverage |
| --- | ---: | ---: | ---: | --- |
| SENT 1.39 waitin island and modes fix.pcap | 1 | 1 | 1 | Waiting + battle sessions |
| br phuss.pcap | 1 | 1 | 1 | Waiting + battle sessions |
| clash squad.pcap | 1 | 15 | 1 | Waiting + battle sessions |
| cs phuss.pcap / myeh booyah cs.pcap | 1 | 15 | 15 | Ongoing match traffic |
| zbi.pcap | 6 | 101 | 1 | Battle-stage session |

The same 16-byte TEA secret was observed across these captures. This gives us usable mode metadata and further stream references. The UDP listener assigns successive new client ports alternating waiting and battle stages, so a second connection can enter battle and a later fresh match can return to waiting. Existing ports retain their session state. This is a basic single-client lifecycle heuristic; simultaneous independent clients sharing one source IP still need explicit match/session identifiers.\n\nThe current generated module still embeds only the SENT BR waiting/battle pair; CS and Zombie stream selection and mode-specific TCP matchmaking responses are the next implementation phase. Ranked BR and the second BR map still need their own verified mode/map captures or a validated dynamic implementation.

## Remaining implementation gates

1. Device-test the current BR match-replay APK on the Xiaomi Pad 6.
2. Confirm the local player entity is created, the camera attaches, movement controls work, and the waiting countdown reaches BattleStart.
3. Confirm the second 868-byte session loads the full match rather than stalling.
4. Add mode-aware TCP MatchmakingSussNtf selection and embed the captured Clash Squad and Zombie streams.
5. Add/verify Ranked and the Azores/Purgatory map path.
6. Replace captured movement/event replay with dynamic offline match simulation where needed.

The old waiting-island failure remains a regression test, not the project scope. The overall target remains the full offline game restoration on the Barbosa build: preserve working systems, modify what is necessary, integrate local services, and restore playable modes/maps without rebuilding the original client from scratch.


## Mode flow clarification — 2026-12-29

The user confirmed the intended gameplay flow and this distinction governs all further capture analysis:

### Full-match PvP modes
Classic, Ranked, Clash Squad, and any other full-match PvP modes use the Waiting Island PvP scene:
1. Select/start the mode from the main screen.
2. Matchmaking succeeds.
3. Enter the Waiting Island PvP scene; players can move around while waiting.
4. Countdown completes and the plane transition begins.
5. Play the full match.
6. Win/lose/Booyah result screen, then return to the main screen.

The scene name is believed to be "Waiting Island PvP"; verify the exact internal scene identifier from client assets/logs if needed.

### Zombie PvE / Death Uprising
Zombie mode is a separate wave-based PvE experience:
1. Start from the main screen directly into PvE gameplay.
2. Fight successive enemy waves.
3. Fight the final boss (Butcher or Mr V).
4. Finish the PvE session and return through its own result/exit flow.

Zombie PvE does **not** enter Waiting Island PvP and must not be required to provide the 780-byte waiting-stage request. The 868-byte cmd=100 request in `zbi.pcap` is therefore evidence for a direct PvE stage, not an incomplete PvP pair. Its precise session-start/exit semantics and mode metadata still need validation before runtime integration.

## Additional capture extraction results — 2026-12-29

The PCAP inventory and multi-capture extractor now validate the following:

| Capture | Map / game / match | Waiting packets | Battle packets | Waiting duration | Battle duration |
| --- | --- | ---: | ---: | ---: | ---: |
| br phuss.pcap | 1 / 1 / 1 | 4,681 | 47,798 | 32.7 s | 414.8 s |
| clash squad.pcap | 1 / 15 / 1 | 2,349 | 33,553 | 32.4 s | 455.8 s |
| SENT 1.39 waitin island and modes fix.pcap | 1 / 1 / 1 | 4,584 | 5,058 | 44.4 s | 53.4 s |

- All three captures pass the extractor's HELLO/WELCOME CRC checks and required waiting/battle command checks.
- A generated `MODE_STREAMS` module now contains separate Classic BR and Clash Squad waiting/battle streams. It is currently a CI artifact, not yet embedded in the APK or selected by the running server.
- `zbi.pcap` has an 868-byte direct PvE-stage request and no 780-byte Waiting Island PvP request. This is expected: Zombie PvE skips Waiting Island PvP entirely. Treat it as a separate direct-start PvE flow, not an incomplete PvP pair.
- `cs phuss.pcap` and `myeh booyah cs.pcap` contain ongoing Clash Squad traffic but no 780/868 cmd100 pair.
- The encrypted cmd100 payload decrypts successfully with the known 1.39 TEA key, but its outer envelope is not a plain protobuf message. It contains opaque token material, so the inventory intentionally reports only bounded structural diagnostics and does not print token contents.
- The bundled TCP replay contains a BR matchmaking request and a MatchmakingSussNtf response. The response's nested fields 6, 7 and 8 carry the captured map/game/match values. A corresponding CS matchmaking request/reply pair has not yet been isolated, so mode selection must not be guessed from the BR-only conversation.

The next implementation gate is to identify the actual mode-selection request path and its field mapping, then connect verified PvP mode choices to their Waiting Island PvP + battle streams. Zombie PvE must be modeled as a separate direct-start flow with no Waiting Island PvP stage. Until runtime selection is integrated, the embedded APK remains the single-capture BR implementation.


## Next work queue — clarified 2026-12-29

1. Preserve the current BR runtime behavior while building a mode-aware session model.
2. Identify how the client selects Classic/Ranked/Clash Squad before the PvP matchmaking-success response; only use observed request fields and captured response variants.
3. Extend the generated data schema so PvP modes have `waiting` + `battle` streams, while Zombie PvE has its own direct-start stream and no waiting-island slot.
4. Inspect `zbi.pcap` for its complete direct-start handshake, 868-byte cmd=100 context, server WELCOME, battle stream start/end, and boss/result transition evidence. Do not assume the stream is interchangeable with a PvP battle stream.
5. Validate exact Zombie mode/map metadata from capture or client protocol evidence; do not infer it solely from the filename.
6. Add automated tests for mode schema validation: PvP requires waiting+battle; Zombie PvE requires direct-start+battle and explicitly forbids a PvP waiting stage.
7. Only after these checks, wire mode routing into `srv_139.py`, rebuild/sign the existing integrated APK, and then request a Pad 6 test.

## Status labels

- **Implemented**: code is present in the repository.
- **CI-verified**: the relevant GitHub Actions workflow completed successfully.
- **Device-verified**: the behavior was observed working on the Xiaomi Pad 6. No new multi-mode behavior is device-verified yet.


## Direct-start Zombie PvE extraction — CI-verified 2026-12-29

The mode builder now has two distinct flow types:

- `pvp_waiting_island`: requires the validated 780-byte Waiting Island PvP session plus the 868-byte battle session. Used by Classic BR and Clash Squad.
- `direct_pve`: requires a single 868-byte direct-start session and its own HELLO/WELCOME. It does not require or synthesize a Waiting Island PvP stream. Used by Zombie PvE.

The Zombie extractor selects the first matching 868-byte cmd=100 request, validates its same-client-port HELLO/WELCOME and CRC7, then captures the server-to-client stream from that request onward. It validates the expected entity/gameplay command set before generating a direct-PvE module.

Successful workflow:
- Run: `52459662111`
- Job: `162285222917`
- Result: success
- Artifact: `139-mode-capture-data`

Validated mode inventory:
| Mode | Map / game / match | Flow | Packets | Duration |
| --- | --- | --- | ---: | ---: |
| Classic BR | 1 / 1 / 1 | Waiting Island PvP + battle | 4,681 waiting + 47,798 battle | 32.7 s + 414.8 s |
| Clash Squad | 1 / 15 / 1 | Waiting Island PvP + battle | 2,349 waiting + 33,553 battle | 32.4 s + 455.8 s |
| Zombie PvE | 6 / 101 / 1 | Direct PvE, no Waiting Island PvP | 38,030 direct-stage packets | 913.2 s |

Zombie direct-stage WELCOME CRC7 is 121 and validates. The captured server stream contains 38,030 packets across 913,244 ms and includes the core match/entity commands plus additional PvE/gameplay command IDs. The generated module is approximately 2.69 MB. This is capture extraction evidence, not yet proof that the full PvE waves, Butcher/Mr V boss encounter, win/result flow, or return-to-main-screen sequence works in the embedded runtime. Those gameplay phases still need protocol correlation and on-device validation.

The generated mode artifact is still separate from the runtime APK. Current embedded `srv_139.py` still loads the original two-stage BR module and uses HELLO-count alternation. Do not describe Zombie or Clash Squad as integrated into the APK yet.


## Expanded validation and matchmaking capture limits — 2026-12-29

Latest mode-data workflow:
- Run: `52459810677`
- Job: `162285716871`
- Result: success
- Four flow-schema regression tests passed.
- Generated artifact: `139-mode-capture-data`, containing Classic BR, Clash Squad, and direct-start Zombie PvE entries.
- The schema validator enforces that PvP modes carry waiting + battle data and direct PvE carries only its direct-start stream; it rejects mixed/incomplete flow definitions.

The raw TCP inventory was expanded across all remaining Research PCAPs (run `52459980812`, job `162286270527`, success). Those PCAPs show the initial 10701/10702 hello/ACK exchanges and some separate 13006 traffic, but they do not contain a complete later 10701 matchmaking request/MatchmakingSussNtf exchange for each mode. The bundled TCP replay still provides one BR-style match-success conversation, but no captured CS or Zombie matchmaking-success variant has been identified in the Research PCAP set.

Important boundary:
- The request/reply shape in the bundled replay confirms that the server notification carries map/game/match metadata, but the actual selected-mode field in the client's matchmaking request has not yet been mapped.
- Do not assume request field numbers or invent a CS/Zombie response by changing 1/1/1 values without a validated mode-selection trigger.
- The current TCP handler still advances through a fixed replay list and does not inspect the matchmaking request body. Runtime mode-aware routing remains unimplemented.
- The generated three-mode UDP artifact is CI-verified only; it has not been embedded in the runtime APK.

The direct Zombie stream contains 38,030 server packets over 913.244 seconds. Command IDs and counts are now included in the generated inventory to support later wave/boss/result correlation. These numeric command IDs are not yet semantically mapped to wave transitions or the Butcher/Mr V boss event.


### Zombie PvE command inventory — CI-verified 2026-12-29

The direct-stage stream now records command frequency and bounded start/end command sequences. In `zbi.pcap`, notable high-volume command IDs include:
- cmd 1000: 3,652 packets
- cmd 1001: 5,786 packets
- cmd 1009: 9,744 packets
- cmd 1010: 470 packets
- cmd 1011: 3,548 packets
- cmd 500: 5,243 packets
- cmd 501: 179 packets

These are protocol command IDs only; semantic mapping is still pending. Their presence and volume provide a concrete trail for locating wave progression, enemy replication, boss spawn/health, and results in the encrypted capture. Do not label any one of these IDs as the Butcher/Mr V boss event until decoded or correlated with known gameplay timestamps.

The latest direct-PvE extraction workflow (run `52460019684`) completed successfully after adding the command inventory. The APK candidate workflow triggered from the same commit is still based on the existing BR-only build pipeline; it does not yet embed or route the new three-mode data.


## User-confirmed gameplay flow clarification — 2026-12-29

This is the authoritative intended flow model; do not regress to treating every mode as a Waiting Island match.

### Full-match PvP (Classic / Ranked / Clash Squad and other full-match modes)
1. Player presses Start from the main screen.
2. Client enters the Waiting Island PvP scene (user recalls the scene name as “Waiting Island PvP”; exact internal scene identifier remains to be confirmed).
3. Player can move around freely while the lobby countdown runs.
4. Countdown completes and the match transitions to the plane.
5. Full match gameplay proceeds.
6. Match ends in defeat or Booyah.
7. Results screen appears.
8. Client returns to the main screen.

The Waiting Island PvP stage is part of the full-match PvP flow, not a universal prerequisite for every game mode.

### Zombie PvE (Death Uprising / wave-based PvE)
1. Player starts Zombie PvE from the main screen.
2. The mode starts directly in its PvE match; there is no Waiting Island PvP lobby.
3. Players progress through waves of zombies.
4. The run culminates in a boss encounter (Butcher or Mr V, depending on the mode/session).
5. Results are shown, then the client returns to the main screen.

Therefore:
- Zombie's lack of a 780-byte Waiting Island cmd=100 request is expected and is not a missing capture stage.
- Keep Zombie represented as direct_pve; do not fabricate a Waiting Island stream or require PvP waiting/battle pairing.
- The captured zbi.pcap direct-stage stream is evidence for the direct PvE path, but wave progression, boss identity/health, result transition, and return-to-main-screen still require semantic correlation and eventual device verification.
- Ranked is part of the full-match PvP flow; do not infer a separate Waiting Island implementation solely from the label.
- The generated three-mode data remains CI-verified and separate from the currently embedded runtime APK until the mode-aware runtime integration is completed.


The Zombie PvE extractor now also emits a per-minute histogram of server command IDs >= 1000, alongside the overall command counts and bounded first/last command sequences. This is intended to help correlate capture phases with wave progression and the final boss/result segment. The histogram is evidence for correlation only; no command ID is yet assigned a wave or boss meaning.


## Durable continuation checkpoint — 2026-12-29

This section supersedes earlier statements in this file where the mode-data workflow was described as containing only BR/CS or where Zombie was described as an incomplete PvP pair.

### User-confirmed game flow (authoritative)
- **Classic / MODO CLASSICO / Ranked / Clash Squad / other full-match PvP:** main screen → Start → Waiting Island PvP (free movement during countdown) → plane transition → full match → defeat/Booyah → results → main screen.
- **Zombie PvE / Death Uprising:** main screen → direct wave-based PvE gameplay → zombie waves → final boss (Butcher or Mr V, depending on the session) → results/exit → main screen. There is no Waiting Island PvP stage.
- The remembered scene label is “Waiting Island PvP”; treat that as a user-reported name until the exact Unity scene identifier is confirmed from assets or runtime logs.
- Do not use the 780-byte Waiting Island request as a universal prerequisite. The direct Zombie capture is valid without it.

### Captured flow data currently validated
| Mode | Metadata (map/game/match) | Flow type | Capture | Captured stream data |
| --- | --- | --- | --- | --- |
| Classic BR | 1 / 1 / 1 | `pvp_waiting_island` | `br phuss.pcap` | 4,681 waiting + 47,798 battle packets |
| Clash Squad | 1 / 15 / 1 | `pvp_waiting_island` | `clash squad.pcap` | 2,349 waiting + 33,553 battle packets |
| Zombie PvE | 6 / 101 / 1 | `direct_pve` | `zbi.pcap` | 38,030 direct-stage packets |

The three-mode extractor validates the different schemas:
- PvP entries require separate Waiting Island and battle WELCOME/stream data.
- Direct PvE entries require a direct WELCOME/stream and reject PvP waiting/battle fields.
- Four schema regression tests passed in the mode-data validation workflow.
- Zombie command counts and per-minute command histograms are available for later wave/boss/result correlation. No command ID has yet been semantically assigned to a wave, boss, result, or return-to-main-screen transition.

### Runtime integration checkpoint
- `tools/update_embedded_server.py` supports embedding both `udp_capture_data.py` and `mode_streams_data.py` into the existing `assets/chaquopy/app.imy` without replacing the client/native/game assets.
- `tools/test_update_embedded_server.py` verifies that the mode module is preserved/added inside the embedded app archive.
- The incremental APK workflow now generates `build/mode_streams_data.py` and passes it to the APK updater using `--mode-streams-data`.
- This makes the mode data available inside the candidate APK, but **does not yet make the runtime select or replay those modes**. `srv_139.py` still imports/uses the original BR-only `udp_capture_data.py` constants, and the TCP 10701 handler still replays a fixed conversation by sequence index.
- No new multi-mode behavior is device-verified. The existing BR baseline is still the only known runtime path; do not tell the user that CS or Zombie works in the APK merely because its capture data is embedded.

### Matchmaking protocol evidence and limits
- The bundled TCP conversation includes a client cmd=5 request with a 105-byte protobuf payload, followed by captured cmd=5 responses. The request contains nested fields, but the field semantics and relation to selected mode have not been proven.
- Other captured cmd=5 requests include 20-byte and 9-byte payloads; cmd=15 requests include 8-, 16-, and 60-byte payloads. These appear in the same captured conversation but must not be assigned mode semantics from their sizes alone.
- The TCP replay inventory shows the BR MatchmakingSussNtf response carries map/game/match metadata in nested fields. That proves the response contains the selected match's metadata; it does **not** yet prove which request field controls selection.
- The Research PCAP collection still lacks an independently captured CS or Zombie 10701 matchmaking-success exchange. Avoid synthesizing alternate success responses until the mode-selection request is mapped or a matching capture is obtained.
- Port 13006 / auxiliary TCP messages remain separately inventoried. Do not inject speculative ACKs or treat every observed request as requiring a response.

### Current work queue
1. Preserve the known BR path while replacing the fragile per-IP HELLO alternation with a session model driven by observed client flow evidence.
2. Map the cmd=5 matchmaking request's nested protobuf fields and identify the selected-mode value from client-side code, a second mode capture, or another independent source.
3. Make TCP matchmaking response selection depend on a validated request/mode key rather than conversation index.
4. Make UDP session routing mode-aware: PvP gets Waiting Island then battle; Zombie gets its direct PvE WELCOME/stream and never receives a synthetic Waiting Island stage.
5. Add tests for repeated HELLO, reconnects, a new match after a prior match, and mode-specific WELCOME/stream selection; avoid assigning sessions solely by source IP.
6. Correlate Zombie command/time histograms with wave changes, Butcher/Mr V boss spawn/health, result, and exit-to-main-screen events.
7. Rebuild/sign from the integrated Barbosa base only after tests pass; then request a Pad 6 validation run.

### Latest candidate CI
The candidate workflow has been triggered after the mode-stream embedding change. At the time this checkpoint was written, the relevant runs were still in progress:
- `52460530543`
- `52460508395`

Their final outcomes and artifact IDs must be recorded here after completion. A successful build/sign is not a gameplay test.


## Multi-mode data embedding milestone — 2026-12-29

The incremental APK updater now accepts an optional generated mode-stream module and verifies that the exact bytes are present inside Chaquopy app.imy as mode_streams_data.py. The existing single-mode udp_capture_data.py remains intact for current runtime behavior.

- Updated updater: tools/update_embedded_server.py
- Added regression coverage: tools/test_update_embedded_server.py
- Candidate workflow now extracts all three validated mode streams, validates the mode schema, and embeds mode_streams_data.py alongside the existing server and BR UDP module.
- The candidate artifact includes the generated mode_streams_data.py separately for inspection.
- The server does **not yet import or route using MODE_STREAMS**. This is a packaging milestone, not functional multi-mode runtime integration. Current gameplay behavior remains the pre-existing BR replay path.

Latest candidate build:
- Workflow run: 52460530543
- Commit: 8c0e2e2865b363bbde6cfef39402d3e50a614a50
- Result: CI success; syntax and regression suites passed; mode extraction passed; APK patch, alignment, signing and signature verification passed.
- Artifact ID: 18117514941
- APK SHA-256: 57dd779352ef94d79283b1991e82d756b4c8620ad34d2168edfa3e46b97fa91f
- APK size: approximately 788 MB.
- Package/version: com.tech.barbosa, 1.39.0; min SDK 15, target SDK 28; native ABIs armeabi, armeabi-v7a, x86.
- Signature schemes v1, v2 and v3 verified.
- Artifact contains APK, mode capture inventory JSON, and generated three-mode Python module.

The first attempt at this pipeline failed because a generated shell command had doubled continuation backslashes. That was corrected; the successful run above used the corrected command. The earlier failed artifacts should not be used.

Do not install this candidate yet solely to test mode switching: the new mode module is embedded but not wired into the server, and the existing server still uses the BR-only replay/HELLO-count stage logic. Continue with protocol-aware matchmaking selection and per-mode UDP session routing before asking for device validation.


### Candidate build result — CI-verified 2026-12-29

The mode-data embedding candidate completed successfully:
- Workflow run: `52460530543`
- Commit tested: `8c0e2e2865b363bbde6cfef39402d3e50a614a50`
- Job: `162288084000`
- Result: success
- Artifact ID: `18117514941`
- Artifact name: `legendary-barbosa-139-match-replay-candidate`
- APK SHA-256: `57dd779352ef94d79283b1991e82d756b4c8620ad34d2168edfa3e46b97fa91f`
- Package: `com.tech.barbosa`, version `1.39.0`
- min SDK 15, target SDK 28
- Native ABIs: `armeabi`, `armeabi-v7a`, `x86`
- APK v1/v2/v3 signatures verified.
- Python syntax and protocol regression tests passed; the build extracted all three mode datasets and the updater was invoked with `--mode-streams-data build/mode_streams_data.py`.

Artifact page: https://github.com/akshathgaming198028-cell/PrivateParty/actions/runs/52460530543/artifacts

This confirms the generated three-mode module is packaged into the candidate APK alongside the original BR replay module. It does **not** confirm runtime mode selection: `srv_139.py` has not yet been changed to import/use `MODE_STREAMS`, and the fixed TCP replay still does not map the selected mode. Keep this APK as a CI-verified packaging checkpoint, not a new gameplay test candidate. Do not install it yet.


## Mode schema hardening — 2026-12-29

The generated mode-data validator was tightened before runtime integration:
- Rejects booleans masquerading as integer map/game/match metadata.
- Requires positive packet counts and positive stream durations for each required stage.
- Requires non-empty WELCOME and stream payload fields.
- Checks WELCOME values are valid hexadecimal with a minimum packet-header length.
- Keeps the flow split strict: PvP must carry waiting + battle data; direct Zombie PvE must carry only its direct-start data.

The schema test suite now includes regression cases for zero durations, boolean metadata, malformed WELCOME hex, missing PvP waiting data, and accidental PvP-stage fields in direct PvE. The branch push should run the mode extraction workflow; record its CI result before treating this hardening as CI-verified. This does not change runtime routing or make CS/Zombie playable in the APK.


## Encoded-stream integrity validation — 2026-12-29

The mode schema validator now validates the actual compressed stream contents, not just their presence:
- Base64 decoding and zlib decompression must succeed.
- Every decoded record must contain a complete 6-byte timing/length header.
- Each record must declare a non-zero packet length and contain the full packet bytes.
- The decoded record count must exactly match the mode metadata count.
- PvP now explicitly requires both stage durations as well as both packet counts; direct PvE requires its direct-stage duration/count.

Regression fixtures now construct valid compressed records and exercise the schema against those bytes rather than placeholder strings.

CI verification:
- Workflow: Build 1.39 BR and Clash Squad capture data
- Run: 52462568012
- Job: 162294737517 (extract)
- Result: success; extraction, schema tests, generated-module compilation, and artifact upload all completed.
- Artifact: 139-mode-capture-data (18120032063)
- Artifact size: 4,769,155 bytes.

This confirms the three-mode capture artifact passes structural and compressed-record integrity checks. It does not change the server runtime: docs/server/srv_139.py still imports the BR-only udp_capture_data.py, uses per-IP HELLO alternation, and the TCP 10701 handler still advances through a fixed conversation index. Do not claim mode-aware matchmaking or CS/Zombie runtime support yet.


## Additional compressed-stream regression coverage — 2026-12-29

Added explicit negative tests for missing PvP stage durations, a declared packet count that differs from the decoded record count, and malformed compressed stream data.

Second CI verification:
- Workflow run: 52462736995
- Job: 162295306526 (`extract`)
- Result: success; all schema tests, three-mode PCAP extraction, generated module compilation, and artifact upload passed.
- Artifact ID: 18118914050 (`139-mode-capture-data`, 4,769,155 bytes).

The schema/data pipeline is now CI-green with compressed-record integrity and count checks. Runtime mode selection remains blocked on validated matchmaking-to-UDP session association; do not route Zombie based on the 868-byte packet size because that size is also used by the PvP battle join.


## Explicit mode-scoped UDP routing rules — 2026-12-29

Added a small pure-Python routing layer and regression tests:
- `docs/server/mode_routing.py` maps only the three verified metadata tuples to Classic BR, Clash Squad, and Zombie PvE.
- It rejects booleans, unknown tuples, unknown modes, and unexpected PvP command-100 packet sizes rather than guessing.
- For PvP modes, the observed 780-byte command-100 frame identifies the Waiting Island stage and 868-byte frame identifies battle.
- For Zombie PvE, both observed frame sizes resolve to the direct-PvE flow; it never returns a PvP Waiting Island or battle stage. This explicitly prevents the shared 868-byte size from being mistaken for PvP battle when the selected mode is Zombie.

Tests: `docs/server/test_mode_routing.py` covers all three verified metadata tuples, invalid metadata, unknown tuples, PvP stage sizing, Zombie's direct flow, and fail-closed handling.

Important integration boundary: these helpers are not yet imported by `srv_139.py`. The runtime still lacks a proven parser that extracts the selected metadata from the actual MatchmakingSussNtf and associates it with the UDP session. Do not install a candidate on the strength of this helper alone. Next: derive and test the notification metadata decoder from the captured protobuf bytes, then bind the decoded mode to the correct match session before switching WELCOME/stream data.


## Runtime routing investigation — capture-artifact audit — 2026-12-29

Inspected the actual 139-mode-capture-data artifact from workflow 52462736995 (artifact 18118914050, 4,769,155 bytes). It contains only the generated mode_capture_data.py; it does not contain the source PCAPs or the raw TCP matchmaking notification. Therefore it is sufficient to inspect the extracted UDP datasets and their summaries, but it cannot establish protobuf field numbers for selected-mode metadata or a match/session correlation key.

Verified directly from the generated artifact:
- Classic BR: metadata (map_id=1, game_mode=1, match_mode=1), PvP waiting-island flow; 4,681 waiting packets / 32,734 ms and 47,798 battle packets / 414,767 ms.
- Clash Squad: metadata (1,15,1), PvP waiting-island flow; 2,349 waiting packets / 32,386 ms and 33,553 battle packets / 455,778 ms.
- Zombie PvE: metadata (6,101,1), direct-PvE flow; 38,030 packets / 913,244 ms. The extracted command histogram includes one cmd=100 plus subsequent PvE command families and boss/wave-related activity; no Waiting Island stream is defined for this flow.

This confirms that the mode datasets are substantial and distinct, and reinforces that Zombie must enter the direct PvE replay path rather than receive PvP waiting/battle stages. It does not prove the server can identify the selected mode at runtime.

Runtime source audit reconfirmed the blocker:
- srv_139.py still imports only the legacy udp_capture_data BR stream module.
- UDP HELLO sessions still alternate waiting/battle using a per-client-IP counter.
- A cmd=100 arriving without a HELLO-created session is still guessed from packet length.
- TCP 10701 still sends CONV[idx] and increments a fixed per-connection conversation index, without matching request content or decoding the matchmaking-success notification.

No speculative protobuf field mapping was added. The next required evidence is the raw TCP MatchmakingSussNtf frame (or the PC kit's lobby_by_content.json plus captured request/reply bytes) together with the corresponding UDP session tuple/port from the same run. Once available, write a fixture-driven notification decoder and session-correlation tests first; only then wire mode selection into srv_139.py. The existing Barbosa base and the offline/no-PC final architecture remain unchanged.


## Raw matchmaking protobuf samples — 2026-12-29

The user supplied real 1.39 TCP 10701 samples from `SENT 1.39 waitin island and modes fix.pcap`, including the 105-byte Classic request, its Clash Squad counterpart, and the 777-byte MatchmakingSussNtf. These samples close the previous raw-notification evidence gap and permit fixture-driven decoding without guessing.

### Client request framing and decoded structure

The 105-byte client request begins:
- `03 01`: client command/region bytes.
- `00 00 00 63`: four-byte big-endian body length = 99.
- Therefore this client request uses a **6-byte envelope**, not the 5-byte envelope previously assumed in a generic description. The full frame is 6 + 99 = 105 bytes.

Parsing the 99-byte body as protobuf gives:
- top-level field 1, varint = 1;
- top-level field 2, length-delimited nested message.

The nested message parses as:
- field 1, length-delimited one-byte value `01`;
- field 2, varint = `1` in Classic and `15` in Clash Squad;
- field 4, varint = 1;
- field 6, length-delimited opaque/ASCII-like identifier bytes (not semantically assigned);
- field 7, nested message containing field 1 = `IDC1` and field 2 = a large varint;
- field 8, varint = 1.

The Classic and Clash Squad request bodies differ at the nested field 2 varint only (`1` versus `15`) in the supplied pair. This is strong, direct evidence that nested request field 2 carries the selected game-mode value for these two captured requests. The surrounding field semantics remain unconfirmed. The field-6 identifier and nested field-7 values must not be assigned meaning without further captures/client evidence.

### Matchmaking-success notification

The supplied server notification is 777 bytes and begins `03 00 00 03 04`: a **5-byte server envelope** with a 24-bit big-endian body length of 772. This is distinct from the client's 6-byte request envelope. Do not force both directions through one framing assumption.

The body protobuf has top-level fields 1=10980858, 2=3, 4=5, and field 5 as a nested message. The nested field 5 contains:
- field 1 = 93199;
- field 2 = ASCII `129.121.41.138:10112` (captured match UDP endpoint);
- field 3 = ASCII hex secret `8f9a2b3c4d5e6f7a8b9c0d1e2f3a4b5c` (16 bytes when hex-decoded);
- field 4 = a JWT-shaped opaque session token (do not log or reproduce token contents);
- field 5 = 16;
- fields 6, 7, 8 = 1, 1, 1;
- field 11 = 2.

The endpoint and secret locations are now directly evidenced by the sample and align with the current server's nested rewrite/secret extraction logic. The three adjacent integer values (fields 6-8) are confirmed wire values, but their individual map/game/match semantics are **not** proven by this sample alone. Cross-capture comparison against the known mode inventory (Classic 1/1/1, Clash Squad 1/15/1, Zombie 6/101/1) or client-side field references is still required before naming them.

### Implementation implications / next checks

1. Add these exact request and notification frames as sanitized test fixtures; redact the opaque JWT token while preserving valid protobuf lengths for tests, or keep the raw fixture out of logs and ensure tests never print it.
2. Implement separate strict parsers for the observed 6-byte client request envelope and 5-byte server notification envelope.
3. Decode and expose the nested request field-2 mode value; test Classic=1 and Clash Squad=15 using the supplied one-byte-difference pair.
4. Decode notification endpoint and 16-byte secret from nested field 5, validating exact wire types and lengths. Do not log token field 4.
5. Keep fields 6-8 as unnamed integer metadata until a second mode notification or client-side schema evidence confirms which is map, game mode, and match mode.
6. Correlate the notification's endpoint/secret with the UDP session using the actual client UDP source port and timing from the same capture. The sample gives the server endpoint but not, by itself, the client's source-port/session identity.
7. Use the verified request mode value as a TCP response-selection key only after the complete request/reply relationship is fixture-tested. Preserve the current BR replay as fallback; do not fabricate Zombie or other success responses from unverified field substitutions.

This evidence advances the decoder work substantially, but does not yet prove full mode-aware runtime routing or device behavior. The existing Barbosa base, offline target, and no-PC final architecture remain unchanged.


## Matchmaking decoder implementation checkpoint — 2026-12-29

Using the user's real Classic/Clash Squad request pair and the 777-byte server notification structure, added a strict standalone decoder module and regression tests:

- `docs/server/matchmaking_protocol.py`
  - Parses the observed 6-byte client request envelope separately from the 5-byte server notification envelope.
  - Decodes the nested client request field-2 mode varint.
  - Extracts the notification's nested UDP endpoint and validates/decodes its 16-byte hex secret.
  - Returns notification fields 6-8 as unnamed metadata values; it does not assign map/game/match semantics prematurely.
  - Reports only the opaque token length and never returns or logs token contents.
  - Rejects malformed lengths, unsupported wire types, duplicate/missing required fields, and invalid secret lengths.
- `docs/server/test_matchmaking_protocol.py`
  - Includes the supplied real 105-byte Classic and Clash Squad request samples.
  - Verifies the observed mode values 1 and 15.
  - Uses a sanitized synthetic notification fixture to test endpoint/secret extraction without committing the captured opaque JWT token.
  - Tests strict envelope-length rejection.

Commits:
- Progress/evidence record: `4042fb8ef64ead423bbf7bc46c0a78f7abd46fbc`
- Decoder module: `61e7919b35e4e4f613b3c8e6b57762ac035d7957`
- Decoder regression tests: `2039936f740803bbcbb39fea3cbd7058c814ea29`

Status boundary:
- The decoder is standalone and not yet wired into `srv_139.py`.
- The supplied request pair confirms nested request field 2 = Classic 1 / Clash Squad 15 for these captures.
- Notification nested fields 6-8 are still unnamed integer metadata until cross-mode notification evidence confirms their semantics.
- The notification's server endpoint and secret are parseable, but the client's UDP source port/session association is not contained in the pasted notification alone.
- No CI result is claimed for these new files yet, and no new APK has been built or device-tested.

Next: run the decoder tests in the repository's actual test workflow, then inspect client mode-selection and notification-to-UDP correlation. Only after the complete TCP/UDP association is fixture-backed should the runtime replace fixed conversation-index replay with request-aware response selection.


## TCP matchmaking to UDP session correlation — confirmed from raw PCAPs — 2026-12-29

A new timestamped capture-analysis tool, `tools/correlate_139_matchmaking.py`, now reassembles the TCP 10701 stream, extracts the actual client cmd=3 request and server cmd=3 MatchmakingSussNtf, then correlates the notification's UDP endpoint with client UDP source ports, HELLO packets and first cmd=100 packets. It does not print opaque token or secret contents.

### Exact fixture check

The 105-byte Classic request fixture in `docs/server/test_matchmaking_protocol.py` matches the actual client frame in `SENT 1.39 waitin island and modes fix.pcap` byte-for-byte (`fixture_exact=true`). This directly satisfies the capture-vs-fixture check; it is not merely a matching length or decoded mode value.

### Notification metadata semantics confirmed across modes

The server notification's nested fields 6, 7 and 8 are now cross-validated against the selected request and the known mode inventory:

| Capture | Client request nested field 2 | Notification fields 6 / 7 / 8 | Confirmed tuple |
| --- | ---: | --- | --- |
| SENT 1.39 waitin island and modes fix.pcap | 1 | 1 / 1 / 1 | map 1 / game 1 / match 1 (Classic BR) |
| br phuss.pcap | 1 | 1 / 1 / 1 | map 1 / game 1 / match 1 (Classic BR) |
| clash squad.pcap | 15 | 1 / 15 / 1 | map 1 / game 15 / match 1 (Clash Squad) |
| zbi.pcap | 101 | 6 / 101 / 1 | map 6 / game 101 / match 1 (Zombie PvE) |

The notification frame sizes observed in these captures are 777, 774, 772 and 775 bytes respectively. The mode request field-2 values are 1 (Classic), 15 (Clash Squad), and 101 (Zombie). This resolves the previous ambiguity: notification field 6 = map ID, field 7 = game-mode ID, field 8 = match-mode ID for these verified captures.

The standalone decoder now returns both the raw unnamed metadata values and a named `mode_metadata` object. Regression tests cover the three observed metadata tuples and request mode 101.

### Which UDP session follows MatchmakingSussNtf?

The capture correlation is now explicit. The notification advertises UDP server `129.121.41.138:10112`; the first client HELLO to that endpoint follows within roughly 0.9–3.1 seconds. The exact client source port and first cmd=100 size are:

| Capture | First UDP source port | HELLO after notification | First cmd=100 | Second UDP source port | Second cmd=100 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SENT waiting-island capture | 39289 | +0.884 s | 780 bytes | 40019 | 868 bytes |
| br phuss.pcap | 36428 | +2.516 s | 780 bytes | 59793 | 868 bytes |
| clash squad.pcap | 38468 | +1.215 s | 780 bytes | 39745 | 868 bytes |
| zbi.pcap | 52940 | +3.069 s | 868 bytes | none observed | none observed |

For the SENT capture, the first session sends its 780-byte cmd=100 about 16.13 seconds after HELLO. The second HELLO arrives about 62.30 seconds after MatchmakingSussNtf, and its 868-byte cmd=100 follows about 29.51 seconds after that HELLO. BR and Clash Squad show the same two-stage pattern. The Zombie capture instead has one direct session: its 868-byte cmd=100 follows about 6.78 seconds after HELLO, with no 780-byte Waiting Island request and no second UDP session.

**Conclusion:** the first UDP session after the match-found notification is the Waiting Island PvP session for Classic BR and Clash Squad (780-byte cmd=100). The later second UDP session is the PvP battle session (868-byte cmd=100). Zombie's first and only session is direct PvE (868-byte cmd=100); it does not use Waiting Island PvP. This is backed by source-port tuples and timestamps from the same PCAPs, not by packet size alone.

### Guest OAuth lifetime and login boundary

Inspection of the captured `POST /oauth/guest/token/grant` JSON response (without exposing token strings) shows:
- `expires_in = 1,296,000` seconds = 15 days for the access-token response.
- `refresh_expiry_time - create_time = 2,592,000` seconds = 30 days for the captured refresh window.
- The embedded `refresh_oauth_response()` updates `create_time` and `expiry_time` on each handled `/oauth/` response, using the captured `expires_in` or captured expiry delta. This makes the returned expiry timestamps roll forward when the endpoint is called.

This does **not** prove an indefinitely renewable Guest account: the responder replays captured token strings and changes timestamp fields; it does not mint a fresh access/refresh token pair. Actual long-term token acceptance and end-to-end Guest login on the standalone in-app server remain unverified. HTTP 200 alone is not proof that the client accepted the whole OAuth → MajorLogin → GetLoginData sequence.

The current HTTP responder still dispatches by URL path and returns captured bodies without validating request bodies. The next login investigation must compare the device's actual request path/method/order and response acceptance against the captured HAR/logs, rather than assuming that the recorded OAuth responses alone solve login.

### Waiting-Island character issue — current evidence boundary

The captured PvP waiting stream does contain the local player's join/replication sequence (cmd 101, cmd 130, cmd 118, and cmd 500/501 state replication); the local player's PRI record includes current/max HP 200. Therefore the missing-character symptom is not explained by a total absence of player replication data in the capture.

Still unproven on-device:
- whether the client accepts the local player's join record and binds the entity to the correct runtime player object;
- whether the expected spawn-point / revive initialization path runs;
- whether camera ownership/attachment completes;
- whether input/movement state becomes active before the countdown;
- whether the server replay's timing/order/ACK behavior matches the client's expected state machine.

Previously identified 1.39 client-side names remain investigation leads, not confirmed root causes: `PlayerNetwork.SetIsInWaitingRoom`, `SyncStateWithServer`, `UpdateKinematics`, `ReviveInitMotionState`, `WaitingResponseHandler`, and `PlayerRoundSpawnPoints`. The next useful step is to correlate the retained Frida spawn traces and exported 1.39 native/metadata artifacts with the join/replication timeline, then add targeted diagnostics. No root cause or fix is claimed yet.

### Current implementation boundary

- The matchmaking decoder and mode metadata are still standalone research helpers; `srv_139.py` has not yet been converted to request-aware mode routing.
- Runtime TCP still replays `CONV[idx]` by per-connection index. Runtime UDP still assigns stage using per-IP HELLO alternation and guesses missing sessions from packet length. These heuristics must be replaced by a session state keyed to the decoded matchmaking result before claiming correct multi-mode behavior.
- The current embedded APK remains the earlier BR capture-replay candidate. No new APK was built from this correlation work.
- The mode-routing helper now rejects a 780-byte PvP waiting packet for Zombie; only the observed 868-byte direct-PvE start is accepted.


## TCP replay inventory and client-side spawn trace evidence — 2026-12-29

### Existing TCP replay is confirmed BR-only at the match-start slot

The CI inventory of `docs/server/tcp_conv.b64` confirms conversation entry `CONV[16]` contains the exact 105-byte cmd=3 Classic request (nested mode value 1). Its recorded replies include:
- a short cmd=3 acknowledgement;
- captured keepalive/heartbeat reply frames;
- one 777-byte `MatchmakingSussNtf` with mode metadata 1 / 1 / 1;
- subsequent repeated heartbeat acknowledgements.

The current `srv_139.py::tcp_conn` does not inspect the request body or selected mode. It sends every reply in `CONV[idx]` immediately and increments the fixed conversation index. Therefore a Clash Squad or Zombie request reaching this same slot still receives the BR-only notification replay. It also does not preserve the captured spacing between notification and later heartbeat replies. This is a concrete runtime blocker, not a hypothesis.

The next TCP implementation must select a notification from the decoded request mode (1, 15, or 101), preserve the required reply sequence/timing, and then register the selected mode for the following UDP session. The UDP stage must not be selected by packet size or a global per-IP HELLO toggle.

### Retained Frida traces — what is actually observed

The prior feedback file records that the app reached the main screen after login, showed a match-found response, then returned to the main screen when the waiting lobby was expected. A later attempt showed the matchmaking countdown/cancel UI but no match arrival. The same report records the local TCP responder sending `match-found sent`; the UDP responder output was unchanged. This narrows that historical failure to the post-match-found transition; it does not establish a Guest-login failure.

The retained original-client and Barbosa traces show:
- `WaitingResponseHandler` constructor and `Init` each execute twice;
- `PlayerSpawnRegion` constructor executes once;
- `PlayerSpawnPoint` was hooked but no constructor call was recorded in those traces;
- the Barbosa trace then records thousands of 1,420-byte decrypted-state sequence updates, including state buffers after `PlayerSpawnRegion` construction.

This suggests the client receives and processes repeated decrypted state data, but the trace does not prove that a local player entity was created, that a spawn point was selected, or that the camera attached. The absence of a `PlayerSpawnPoint` constructor call is a lead only: it could be data-driven or the hook may not cover the actual construction path.

### 1.39 native method addresses resolved

Il2CppInspector successfully processed the Research release's `libil2cpp.v7a.so` and `global-metadata.dat`. It resolves the relevant methods, including:
- `WaitingResponseHandler::.ctor` — 0x01D875E4; `Init` — 0x01D87690
- `PlayerSpawnRegion::.ctor` — 0x01EE2014; `OnDrawGizmos` — 0x01EE2070
- `PlayerSpawnPoint::.ctor` — 0x01EE200C
- `PlayerRoundSpawnPoints::.ctor` — 0x01EE1F60
- `PlayerNetwork.SetIsInWaitingRoom` — 0x0094D248
- `PlayerNetwork.SyncStateWithServer` — 0x0094B954
- `PlayerNetwork.UpdateKinematics` — 0x00948490
- `PlayerNetwork.ReviveInitMotionState` — 0x0094AA68
- `Player.ReviveInitMotionState` — 0x0092B290
- `Player.CreatePlayer[PlayerNetwork]` — 0x01002B6C
- `RoomStateNtf::.ctor` — 0x0232DAEC; `RoomPlayerInfo::.ctor` — 0x0232D6F4
- `TCPClientMessageUtil.UnSerialize[RoomStateNtf]` — 0x00BBEAB0

These are resolved method addresses from the 1.39 metadata, not yet proof that each method ran in the Barbosa session. A follow-up CI mapper is comparing the original Frida stack offsets against all resolved IL2CPP method starts. After that, the next useful runtime trace should hook the methods above in the Barbosa process and record call counts/order plus safe scalar arguments, without dumping account or token data.

### Guest/login interpretation from retained feedback

The old feedback confirms at least one prior run successfully reached the main screen after login. The current capture-based Guest OAuth response advertises 15 days for the access-token expiry and a 30-day refresh window; the embedded responder rolls the returned expiry timestamps forward but replays static token material. This does not yet prove that the current standalone build completes login or that Guest remains valid indefinitely. Login should be judged from the full OAuth → MajorLogin → GetLoginData sequence and the actual UI state, not a single HTTP status.

### Verification status

- Matchmaking decoder + mode-routing regression suite: CI passed on commit `b5ab6864a559823e2b955a281036622cd98331de`.
- TCP-to-UDP correlation workflow: CI passed on commit `b5ab6864a559823e2b955a281036622cd98331de`; the next run is adding token fingerprints only (no token contents).
- Spawn trace indexing: CI passed on commit `e347a24256247fd9ad8a09b05035f4ee10274aaf`.
- IL2CPP method-address inspection: first run completed successfully; the stack-offset mapping extension is still running.
- No runtime routing change or new APK has been made from these research findings.


### Opaque match-token comparison across captures

The correlation report now records only SHA-256 fingerprints and lengths for the nested notification token; no token bytes or decoded identity claims are emitted. All four captured notification tokens differ:
- SENT Classic: 687 bytes
- br phuss Classic: 684 bytes
- Clash Squad: 684 bytes
- Zombie: 687 bytes

Their SHA-256 fingerprints are distinct. The token is opaque/non-standard-JWT in these captures. Therefore the BR notification in `tcp_conv.b64` cannot be assumed to be a valid CS or Zombie session token just because its metadata fields can be rewritten. Before runtime reusing that token across modes, we must either preserve a captured mode-specific token/notification or prove from client handling that this token is not validated/consumed in a way that matters. The local UDP responder currently focuses on the TEA secret and packet stream; the client-side use of this token remains an open question.


### Stack-offset mapping result

The first Frida stack-offset mapping pass did **not** identify the `PlayerSpawnRegion` caller chain as ordinary IL2CPP methods. Of the eight retained offsets, 0x00961DCC falls inside a generic IL2CPP runtime invoker and 0x025D4CB0 is near a generic delegate iterator; the remaining offsets (0x05A...–0x05E...) lie beyond the IL2CPP method-address range and are likely from other loaded native modules. Do not treat these nearest-address matches as the real caller chain.

The resolved IL2CPP method addresses are still useful for direct instrumentation. The next trace should hook `Player.CreatePlayer`, `PlayerNetwork.SetIsInWaitingRoom`, `PlayerNetwork.SyncStateWithServer`, `PlayerNetwork.ReviveInitMotionState`, `PlayerNetwork.UpdateKinematics`, `PlayerSpawnRegion::.ctor`, `PlayerSpawnPoint::.ctor`, and `PlayerRoundSpawnPoints::.ctor` in the Barbosa process, recording which ones actually execute and in what order. The IL2CPP report is being expanded to include the matchmaking-notification and battle-start handlers so we can also see how the client consumes the opaque match token.


### Match-found timing is another confirmed replay mismatch

The same PCAPs provide request-to-notification delays:
- Classic BR in the SENT capture: 15.256 seconds.
- Classic BR in br phuss.pcap: 13.859 seconds.
- Clash Squad mode-15 request to notification: 72.995 seconds.
- Zombie mode-101 request to notification: 73.045 seconds.

By contrast, `srv_139.py::tcp_conn` sends every frame in `CONV[idx]['replies']` in a tight loop immediately after receiving the request. That means the current replay can deliver the match-found notification and all recorded heartbeat replies far earlier than the captured client timeline. This is a strong candidate explanation for the earlier feedback where matchmaking appeared to hit instantly and the app then returned to the main screen, but it is not yet a proven sole root cause. Correct runtime replay needs per-mode selection **and** realistic response timing; simply rewriting the metadata fields will not fix the timing mismatch or the distinct opaque match token.


### MatchmakingSussNtf protobuf field names confirmed from client metadata

The 1.39 IL2CPP metadata contains concrete getters on `MatchmakingSussNtf`, confirming the notification's nested protobuf layout:
- field 1: `match_id` (`get_match_id` at 0x0232BB18)
- field 2: `server_addr` (`get_server_addr` at 0x0232BB30)
- field 3: `secret` (`get_secret` at 0x0232BB38)
- field 4: `prepare_token` (`get_prepare_token` at 0x0232BB40)
- field 5: `sleep_ms` (`get_sleep_ms` at 0x0232BB48)
- field 6: `map_id` (`get_map_id` at 0x0232BB58)
- field 7: `game_mode` (`get_game_mode` at 0x0232BB68)
- field 8: `match_mode` (`get_match_mode` at 0x0232BB78)

The notification handler is `LobbyServiceConnectionHandler.OnMsgMatchMakingSussNtf` at 0x01CF86EC; `OnMsgMatchMakingStartNtf` is at 0x01CF8FCC; `MatchmakingSussNtf::.ctor` is at 0x0232BA0C. The user-provided sample's field 5 value 16 is therefore `sleep_ms`, not a match countdown duration. The observed ~14–73 second request-to-notification delay is a separate matchmaking wait before this notification arrives.

The Frida probe now hooks the notification handler and the scalar getters (including `sleep_ms`, map/game/match IDs), plus pointer-only observations of `server_addr`, `secret`, and `prepare_token`. It does not dump token or secret contents. This will establish whether the client actually invokes the prepare-token getter and whether the decoded mode values reach the client handler in the Barbosa process.


## Main lobby TCP keepalive ACK fix — 2026-12-29

The raw PCAPs confirm the main 10701 connection uses a periodic control exchange: client sends the exact two-byte `02 01` keepalive and server answers with a one-byte `02`. The captures show 27/27 pairs in the SENT Classic trace, 63/63 in br phuss, 83/83 in Clash Squad, and 134/134 in Zombie. Client keepalives are spaced about 8 seconds apart; captured server ACK arrival is roughly 335–604 ms later in the remote capture.

The previous `srv_139.py::tcp_conn` silently discarded any buffer beginning with `02` and never sent the matching one-byte ACK. It also replayed the captured one-byte `02` replies in the bulk `CONV[idx]` response list, detached from the individual keepalive requests.

Implemented on the research branch:
- Added `parse_main_tcp_buffer()` to preserve partial control prefixes and framed messages, recognize only `02 01`, and emit an ordered keepalive/frame event stream.
- `tcp_conn` now answers each received `02 01` with one `02` immediately.
- One-byte `02` entries are skipped when replaying the fixed conversation list, preventing the captured keepalive ACKs from being sent as a burst.
- Added tests for keepalive/frame ordering, partial keepalive buffering, and unknown control-prefix rejection.

**CI passed** for protocol, mode routing, embedded server, and Frida probe syntax on commit `4514cd6ee1c6ed85d6b234cddfd101ee060deeb0` (run 52471422049).

Remaining main-TCP issues: the 21-byte cmd=8 server matchmaking-status frames in the fixed replay are still sent immediately as a burst rather than at the observed ~8-second cadence; the conversation is still selected by fixed index and remains BR-only; mode-specific notification/token and request-to-notification delays are not yet integrated. The automatically triggered incremental build from this small keepalive fix is not a test-ready candidate and must not be installed as the multi-mode build.


### Request-mode routing helper added

`docs/server/mode_routing.py` now maps the client cmd=3 nested field-2 values directly: 1 → Classic BR, 15 → Clash Squad, and 101 → Zombie PvE. It also validates that the later `MatchmakingSussNtf` tuple agrees with the original request before accepting the mode. Unknown values and request/notification mismatches fail closed. This remains a standalone helper; it has not yet been wired into `srv_139.py`.

The combined protocol regression suite passed on commit `3b39a4c4252a2b9e3b3f66e98269ad5e7e30afa7` (run 52471798716), including the new request-mode consistency checks and main TCP keepalive tests.


### Static disassembly limitation

A first ARM/Thumb disassembly pass indexed 179,697 metadata method entries and emitted the selected method regions, but the decoded instructions at the reported virtual addresses are not coherent enough to establish a trustworthy body-level call graph; no direct BL/BLX callers were resolved for the target list. Treat the metadata addresses as hook candidates only, not as independently verified function bodies. The Frida probe's attach results and actual call order in the Barbosa process are the required validation before drawing conclusions about which spawn methods execute.


### Captured server TCP frame cadence

The timestamped TCP stream scan found that cmd=8 matchmaking-status frames are not isolated noise: they recur at roughly 8-second intervals throughout the lobby/matchmaking connection. Observed frame sizes are 21 bytes in the SENT/Clash Squad captures and 22 bytes in br phuss/Zombie. The payload fingerprint remains stable for long runs but changes at later phases, so it is not safe to replace the whole sequence with one arbitrary repeated frame.

The stream also contains short 14-byte cmd=3 replies before the final MatchmakingSussNtf (777/774/772/775 bytes). In the SENT capture, the final notification occurs around 74.16 seconds after the server TCP stream's first frame; the mode-1 request and notification timestamps remain 15.256 seconds apart. The CS and Zombie captures show the final notification around 80.17 and 112.86 seconds after their stream starts, with their mode-specific requests occurring earlier in the same connection. A new report now attaches request-relative and notification-relative timestamps plus protobuf field shapes to each server frame, without emitting raw token or secret bytes.

This reinforces the need to replace the bulk `CONV[idx]` send with a timed response scheduler. The client keepalive ACK path is now fixed, but cmd=8 frames still need their captured cadence and phase-specific payloads.


### cmd=8 is handled as matchmaking status, not merely a keepalive

The 1.39 metadata identifies `LobbyServiceConnectionHandler.OnMsgMatchMaking` at 0x01CF7B68, with a `MessageNotify *` parameter. The captured 21/22-byte cmd=8 frames have top-level protobuf field 2 = 8 and field 4 = 2, matching this matchmaking-status handler path. The separate two-byte client `02 01` control packet and one-byte server `02` reply are the actual keepalive exchange.

Therefore the repeated cmd=8 frames should be treated as matchmaking-status updates, not generic TCP pings. The client probe now hooks `OnMsgMatchMaking` as well as the success/start notification handlers and waiting-UI lifecycle. The exact nested `MessageNotify` payload schema is still being decoded; small field-5 payloads are now recursively summarized in the capture report without exposing raw bytes.


### CONV[16] reply list reconciled against the real TCP timeline

The bundled `CONV[16]` reply inventory contains exactly 42 entries: one 14-byte cmd=3 acknowledgement, twenty 21-byte cmd=8 matchmaking-status frames, twenty one-byte `02` keepalive ACKs, and one 777-byte MatchmakingSussNtf. The raw SENT PCAP timeline aligns the non-keepalive replies in order: the 14-byte acknowledgement arrives about 353 ms after the mode-1 request; status frames arrive at about +1.241 s and +9.235 s; MatchmakingSussNtf arrives at +15.256 s; then the remaining status frames continue at roughly 8-second intervals. The twenty one-byte ACKs correspond to the client's individual `02 01` keepalives and are now generated dynamically by `tcp_conn`.

This gives a concrete schedule target for replacing the bulk replay: preserve the 14-byte ACK, the twenty status frames and the mode-specific success notification at their captured relative times, while generating keepalive ACKs only when each control packet arrives. The exact CS and Zombie timelines can be generated from their own PCAPs; they must not reuse the BR notification/token.


## Mode-specific timed TCP response schedules extracted — 2026-12-29

A new CI-only extractor now generates private `MODE_TCP_SCHEDULES` from the retained PCAPs. The generated Python module contains captured prepare-token bytes, so it is kept only in the ephemeral build workspace and is **not** uploaded as an artifact or committed. The uploaded summary contains frame lengths, hashes, mode metadata and timings only.

Validated schedules:

| Client mode | Notification metadata | Match-found delay from request | Notification size | cmd=3 ACKs | cmd=8 status frames | Schedule entries |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 1 — Classic BR | 1 / 1 / 1 | 15.256 s | 777 B | 1 | 20 | 22 |
| 15 — Clash Squad | 1 / 15 / 1 | 72.995 s | 772 B | 1 | 30 | 32 |
| 101 — Zombie PvE | 6 / 101 / 1 | 73.045 s | 775 B | 1 | 30 | 32 |

Each schedule is ordered by capture timestamp relative to its matching client request. The Classic schedule starts with the 14-byte cmd=3 ACK at +353 ms, then cmd=8 status frames at +1.241 s and +9.235 s, then the 777-byte success notification at +15.256 s, followed by status frames roughly every 8 seconds. Clash Squad and Zombie have their own captured status-frame payloads and success notifications; they are not synthesized from the BR response. The client `02 01` keepalive ACKs are deliberately excluded because `tcp_conn` now generates them individually.

CI extraction and schedule validation passed on commit `5b286156d1ab4d557414b1a3f653ce1ceaf51461` (run 52473378133). The schedule is **not yet wired into runtime**. Next step is to add a per-connection timed sender in `tcp_conn`, select the schedule from the decoded request mode, protect concurrent sends with a connection send lock, and preserve the current dynamic keepalive ACK path. Only after that integration and tests will we consider a new candidate APK.


## Runtime mode-aware TCP/UDP routing wired — 2026-12-29

`docs/server/srv_139.py` now imports the generated `MODE_TCP_SCHEDULES` and embedded `matchmaking_protocol.py`. A 105-byte client match-start request is decoded by its nested field-2 mode value; a per-connection sender replays the selected captured schedule against absolute monotonic deadlines. A later mode request cancels the earlier schedule (needed for the observed default-mode-1 request followed by mode-15 Clash Squad). All socket writes share a per-connection lock, and dynamic `02 01` keepalive ACKs remain independent of the schedule. Unsupported modes fail closed rather than receiving a BR response.

The UDP server now loads `MODE_STREAMS` and selects the session using the pending TCP mode, not the 780/868-byte packet size:
- Classic BR and Clash Squad: first UDP session = Waiting Island; second session = battle.
- Zombie PvE: first session = direct PvE; no Waiting Island stage.
- Packet length is checked against the selected stage but never decides which stream to replay.

The pending mode is keyed by the loopback client IP and the PvP session counter resets whenever a new TCP match-start request arrives. Added tests cover timed TCP sender deadlines/cancellation and mode-aware UDP waiting/battle/direct-PvE selection. Protocol regression CI passed on commit `6217516205a8156de9e286b623564015f147afb6` (run 52474950487).

The schedule extractor is now restricted to the actual matchmaking TCP port 10701. Its corrected summary confirms the CS first ACK at +340 ms and Zombie first ACK at +347 ms; all three notification delays and lengths remain as above. The current incremental APK build is still an intermediate candidate: runtime routing is code-integrated and CI-tested, but not yet validated on-device, and the character-spawn/UI path still needs runtime traces. Do not install this build as a finished candidate yet.


### Cross-capture UDP secret compatibility verified

Compared the 16-byte match secret fingerprints from all four captures used by the pipeline: SENT Classic, br phuss Classic UDP, Clash Squad, and Zombie PvE. All four produce the same SHA-256 fingerprint (`77462eb7…b8ec0ea`). This confirms the Classic UDP stream sourced from br phuss is cryptographically compatible with the SENT Classic TCP notification. The opaque prepare-token fingerprints differ per capture, so each mode must continue using its own captured MatchmakingSussNtf rather than reusing the BR token.


### Incremental candidate build with TCP schedules embedded

The updated `update-139-aux-tcp` workflow completed successfully on commit `6217516205a8156de9e286b623564015f147afb6` (run 52474950422). It passed syntax/protocol tests, extracted the mode UDP streams and private timed TCP schedules, embedded `mode_tcp_schedule_data.py` plus `matchmaking_protocol.py` into the existing Barbosa app.imy, patched the APK, and signed the candidate. Artifact ID: `18126020421` (719,229,318 bytes). This is an intermediate integration build only; do not install yet because the Waiting Island character-spawn path and on-device behavior remain unverified.


### Client-side matchmaking status instrumentation expanded

The IL2CPP report confirms `MessageNotify` exposes `protocol`, `ret`, `cmd`, and `content` getters. The Frida probe now samples those values (for byte-array content, length plus only the first eight bytes), hooks `LobbyServiceConnectionHandler.OnMsgMatchMaking` and its asynchronous callback, and traces `UIModelMatch.RequestStartMatchMaking`, cancel, waiting-controller init/update/cancel, `UIFrontEndScene.OnStartMatchMaking`/`OnEndMatchMaking`, and `IsMatchMakingLoading`. Per-frame hooks are throttled to avoid flooding logs. This should distinguish a TCP status-delivery problem from a UI state transition once a device trace is available.


### Decrypted UDP game-message samples

Added a CI analyzer that extracts each mode's matching 16-byte TEA key from its own TCP notification, decrypts selected UDP payloads, checks CRC/length/padding, and emits only command counts, payload lengths, hashes and safe protobuf-shape summaries. It confirms the waiting/battle/direct-PvE streams are decryptable with the shared secret. The first waiting-island packets include large encrypted cmd=101 payloads, cmd=170 and cmd=278 setup messages, cmd=118/cmd=130, and repeated cmd=500/cmd=1000/cmd=1001/cmd=1011 traffic. Classic waiting cmd=110 appears at the end of its 32.734-second waiting stream; cmd=111 appears at about 7.25 and 12.97 seconds. Zombie direct PvE has cmd=1009/1010/1011 traffic and cmd=111 events around 73, 162 and 197 seconds. Most decrypted payloads are custom binary rather than directly parseable protobuf; a few small embedded structures are found at nonzero offsets, but no command semantics are assigned yet.

The method report now searches for generic `NetworkMessageDispatcher`/`NetworkClient` handlers as well as Zombie, wave, boss, and spawn classes. The Frida probe now hooks `Player.CreatePlayer`, spawn-region/point constructors, `PVEAISpawnPoint`, `ZombieWanderingSpawnPoint`, `UIMapContentController.OnZombieSync`, boss UI events, and `NetworkAIZombieTank` boss/shield state. This is the next evidence needed to tell whether the missing Waiting Island avatar is caused by packet dispatch, missing spawn data, or the client-side create-player path.


### Guest OAuth lifetime notes

The captured guest OAuth response advertises an access-token TTL of 1,296,000 seconds (15 days) and a refresh expiry roughly 30 days from creation. `refresh_oauth_response()` recalculates `create_time`, `expiry_time`, and `refresh_expiry_time` on each local `/oauth/` response while preserving the captured TTL. This keeps the response's timestamp fields fresh, but it does not rewrite any expiry claim embedded inside an opaque/JWT token; therefore indefinite guest validity is not yet proven. A successful `/oauth/token/inspect` HTTP 200 is only one checkpoint, not proof that the complete login/main-screen sequence is accepted.


### UDP command-to-handler mapping path identified

The expanded IL2CPP method report surfaced the custom dispatcher entry points: `NetworkClient_1.RegisterHandler` at `0x01BACCA8`, `NetworkMessageDispatcher.RegisterHandler` at `0x01BACD10`, `NetworkMessageDispatcher.GetCmdType` at `0x021FA254`, and `NetworkMessageDispatcher.Invoke` at `0x021FA324`. Generic registration instantiations include `MessageNotify`, `S2C_UDP_Ping_Res`, and many obfuscated `message.*` types. The Frida probe now records registration command IDs, handler and MethodInfo pointers, type lookups, and actual dispatcher invocations for the captured UDP command set. This should map cmd=101/104/118/130/500/1000-series packets to their concrete runtime message types without guessing from packet size.

The redacted HTTP analyzer found no TCP flows on port 8088 in the retained PCAPdroid capture (`http-login-analysis.json` is empty). Therefore the guest-login/main-screen path cannot be reconstructed from that PCAP alone; next static source is the `replies_data.py` embedded inside the Barbosa base APK, or the original HTTP `srv_data/nextdata` kit if the embedded mapping proves incomplete.


### Embedded HTTP table audit found method collisions

A read-only inventory of `replies_data.py` inside the existing Barbosa base APK found 41 method/path entries across 39 unique paths. `/GetAttendance` and `/GetFriend` each have distinct GET and POST response bodies. The previous `BY_PATH.setdefault(path, body)` flattening silently served whichever method appeared first, discarding the HTTP verb. `srv_139.py` now retains `BY_METHOD_PATH[(method, path)]` and prefers an exact method/path response, with the old path-only fallback retained for unknown method variants. A regression test covers both collisions and fallback behavior.

The embedded login endpoints are present: `GET /live/ver.php`, `POST /oauth/guest/token/grant`, `GET /oauth/token/inspect`, `POST /MajorLogin`, and `POST /GetLoginData`, followed by profile/lobby initialization calls. The guest grant response advertises `expires_in=1296000` (15 days). The two method collisions are post-login endpoints, so this fixes a real server correctness defect but is not yet established as the cause of the guest login/main-screen failure.


### Match-found notification to UDP session correlation — 2026-12-29

The original retained PCAPs have now been correlated by TCP flow, decoded match-found notification, UDP endpoint, client IP/port tuple, HELLO timestamp, and first cmd=100 request. The 105-byte Classic BR fixture was compared against the actual SENT 1.39 waiting-island capture request and is an exact byte-for-byte match (fixture_exact: true). Other captures contain equivalent decoded mode values but different opaque request bytes, so they are not incorrectly asserted to be byte-identical.

The IL2CPP method metadata independently names MatchmakingSussNtf_get_map_id, MatchmakingSussNtf_get_game_mode, and MatchmakingSussNtf_get_match_mode; notification nested fields 6, 7, and 8 are therefore mapped to those properties. Captured values:
- Classic BR: (map_id=1, game_mode=1, match_mode=1).
- Clash Squad: (1, 15, 1).
- Zombie PvE: (6, 101, 1).

Observed UDP correlation:
- Classic BR island capture: notification endpoint 129.121.41.138:10112; first client UDP tuple 10.215.173.1:39289 → 129.121.41.138:10112. Its 28-byte HELLO follows the 777-byte notification by 884.37 ms. Its first cmd=100 is 780 bytes, 16.128 s after HELLO. A second tuple 10.215.173.1:40019 → 129.121.41.138:10112 begins 62.297 s after the notification and sends an 868-byte cmd=100 29.506 s after its HELLO.
- Clash Squad capture: first tuple 10.215.173.1:38468 → 129.121.41.138:10112; HELLO is 1.215 s after the 772-byte notification; first cmd=100 is 780 bytes. A later tuple uses client port 39745; HELLO is 49.733 s after notification and its first cmd=100 is 868 bytes.
- Zombie direct-PvE capture: notification metadata (6,101,1); tuple 10.215.173.1:52940 → 129.121.41.138:10112; HELLO is 3.069 s after the 775-byte notification and first cmd=100 is 868 bytes, 6.783 s after HELLO. No preceding 780-byte waiting-island cmd=100 appears in this capture.

This is strong capture-level evidence that the match-found notification leads first to the 780-byte PvP waiting-island session for BR/CS, then a later 868-byte PvP battle session; Zombie goes directly to the 868-byte direct-PvE session. The 868-byte size alone is not a mode discriminator; the TCP notification's decoded mode tuple and UDP session timing/order are required. The correlation tool now labels these observed session roles accordingly.

Protocol regression CI passed on commit b89d92b925177f83941f2036bb9504667f6f73b4, including Classic/CS request parsing, strict envelope checks, notification metadata mapping, and a mode-101 parser case. The decrypted UDP analysis workflow also passed on that commit and produced artifact 18165325455. The login-network analyzer's mixed TCP/UDP row-shape bug was corrected in the same commit; its new output has no flows to the old hard-coded 93.127.212.2:8080 target, so that IP is not confirmed as an active login endpoint by these captures.

Remaining limits: the correlation report does not prove that the first UDP packet alone creates the player; it establishes the network sequence. The character-not-spawning investigation still needs runtime dispatcher registration/invocation traces and a useful, correctly mapped disassembly of the client player-creation path. Current disassembly at several candidate addresses is not trustworthy enough to infer function behavior. No runtime mode routing has been integrated into srv_139.py, and no APK has been rebuilt from these findings.


### Runtime routing and retained spawn-trace review — 2026-12-29

A fresh source audit confirms that mode routing is now wired into docs/server/srv_139.py (this supersedes the older checkpoint saying mode streams were only embedded and not wired):
- The 105-byte TCP match-start frame is parsed and its nested mode value selects a captured mode-specific TCP response schedule.
- The selected mode is stored for the client address; the scheduled match-found notification is replayed with the UDP endpoint rewritten to 127.0.0.1:10112.
- UDP HELLO/cmd=100 sessions select the matching embedded mode stream. BR and Clash Squad route first to waiting-island data and then to the later battle stream; Zombie uses direct_pve and never selects a waiting-island stream.
- Unknown mode values are not given a cross-mode replay.
- Runtime helpers and embedded-server regression tests cover PvP waiting→battle, direct Zombie PvE, unsupported modes, timed TCP schedule ordering/cancellation, endpoint rewriting, and the 780/868-byte cmd=100 sizes.

CI evidence:
- Protocol and embedded-server tests passed on commit 0b3d9cae80e2d6cd8ea62785b1a4214d3afa9275.
- Mode-stream extraction/build validation passed on the same commit.
- Mode-specific TCP schedule extraction and the TCP→UDP correlation workflow passed on commit b1f21972ccc02d7b6456bf42a45d2c68f9f5096f.
- The incremental Barbosa 1.39 candidate build completed successfully on that commit; artifact 18164538575 is approximately 719 MB. It has not been installed or device-validated, and it is not being treated as a finished/tested game.

### Character spawn and main-screen evidence review

The retained Feedback.txt describes an earlier PC-kit test in which the guest reached the main screen, then pressing Start produced a match-found response and completed a loading bar but returned to the main screen just before the lobby appeared. A later attempt displayed the matchmaking animation/countdown/cancel UI but did not reach a match even after minutes. This means the main-screen guest-login path did work at least once in that older test; the observed failure was downstream in match join/scene transition, not proof of a guest-login failure.

The older Frida traces show two WaitingResponseHandler constructor/Init pairs, then PlayerSpawnRegion construction. In the Barbosa trace, the decrypted-state getter was read 163 times in roughly 3.15 seconds; every recorded buffer was 1,420 bytes, with only one sample marked name=1. The trace did not hook Player.CreatePlayer, did not show PlayerSpawnPoint construction, and did not establish that the local avatar was instantiated. These 1,420-byte reads are evidence that the client consumed a structured state/config buffer after PlayerSpawnRegion construction, not evidence that player spawning succeeded.

The current 1.39 Frida probe now includes hooks for NetworkMessageDispatcher.RegisterHandler/GetCmdType/Invoke, LobbyServiceConnectionHandler.OnMsgMatchMakingSussNtf, MatchmakingSussNtf mode getters, Player.CreatePlayer entry/return, PlayerNetwork.InitProperties/SetIsInWaitingRoom/SyncStateWithServer/UpdateKinematics, WaitingResponseHandler, and PvE spawn/boss lifecycle methods. Its JavaScript syntax is checked in CI. A fresh trace from the current Barbosa build is still needed to determine whether the failure is: missing/incorrect UDP message dispatch, absent player/spawn data, a Player.CreatePlayer failure/null return, waiting-room state not being set, or a scene/UI transition problem.

### Guest validity and main-screen status

The captured guest grant advertises expires_in=1,296,000 seconds (15 days) and a refresh window of 2,592,000 seconds (30 days). The embedded server refreshes create_time, expiry_time, and refresh_expiry_time in the JSON response but deliberately leaves the opaque access/refresh token strings unchanged. Therefore the JSON timestamps stay fresh, but indefinite token validity is not proven. The earlier main-screen success shows that the captured guest path can work in at least one prior run; it does not prove that the token will remain valid forever or that all post-login services are complete.

### Current gate

Matchmaking request parsing, mode selection, mode-specific TCP schedule replay, UDP mode selection, and mode-specific capture streams are now integrated in source and have CI coverage. The remaining critical gate is runtime validation on the actual client: guest/main-screen stability, waiting-island scene entry, local player creation/appearance, second PvP battle session, direct Zombie wave progression/boss/results, and clean return to the main screen. No claim is made that those runtime paths are solved yet.


### Spawn-probe argument audit — 2026-12-29

The retained Il2CppInspector method report gives the exact generic `Player.CreatePlayer[PlayerNetwork]` signature: `(this, Transform*, UInt64, QWiJtu0081D playerType, bool, Object*, MethodInfo*)`. The prior Frida probe labelled `args[3]` as `player_type`, but on ARM32 that slot is the high word of the preceding 64-bit argument; the enum and bool follow it on the stack. The probe has been corrected to record the enum from `args[4]`, bool from `args[5]`, extra object pointer from `args[6]`, and whether the returned Player pointer is null. It also records `PlayerNetwork.InitProperties` inputs, RoomJoinNtf player-list pointer, RoomStateNtf state, RoomPlayerInfo ready/role getters, and the generic TCP UnSerialize byte-array length/MethodInfo pointer without logging player IDs or nicknames.

This is a probe-quality correction, not a gameplay fix. The previous retained trace predates these hooks and therefore cannot establish whether `Player.CreatePlayer` ran or succeeded. Current CI is running against the updated probe; a fresh runtime trace is still needed before assigning the exact character-spawn failure point.


### Correlation harness hardening — 2026-12-29

The TCP→UDP correlation script now reuses docs/server/mode_routing.py for metadata-to-mode and cmd=100-length-to-stage classification, rather than maintaining a second independent mapping. UDP candidates are restricted to the exact server host and port from MatchmakingSussNtf, and the first cmd=100 must occur after that tuple's HELLO. The refreshed correlation workflow passed on commit 8811f1d8b415484af5dfc98f6f7356f6c16cca0e and produced artifact 18164962597. The protocol regression workflow also passed on commit 5ecf3dca1efb2948d5b29cddfb1a0ffe9cc11aa2.

The incremental candidate workflow at commit 8811f1d8b415484af5dfc98f6f7356f6c16cca0e passed syntax, embedded-server, inventory, update, and mode-schema tests; it also successfully extracted the mode-specific streams and TCP schedules and patched the existing Barbosa base. APK alignment/signing and artifact publication were still running at this checkpoint; device testing has not occurred.


### Latest candidate build completed — 2026-12-29

The incremental candidate at commit 8811f1d8b415484af5dfc98f6f7356f6c16cca0e completed successfully (workflow run 52571221091). The candidate patch step preserved the existing Barbosa client entries and replaced only app.imy with the embedded server/data runtime. APK signature verification passed for v1, v2, and v3. Manifest reports package com.tech.barbosa, version 1.39.0, min SDK 15, target SDK 28, and native ABIs armeabi, armeabi-v7a, and x86. Artifact ID 18164962741, approximately 719 MB; uploaded artifact SHA-256 77d840ae9e20b1ddb30883ebb2e9ad9a42db11dc162e167a69563473c1dee640.

This is a build-complete, CI-verified candidate, not a runtime-verified release. No installation or gameplay test has been performed. The waiting-island avatar, full battle progression, direct Zombie waves/boss/results, guest persistence, and return-to-main-screen remain device-validation gates.


### Spawn/room type-layout findings — exact 1.39 metadata

The refreshed Il2CppInspector run now exports selected generated type layouts (artifact 18166926460). Confirmed facts:
- `PlayerRoundSpawnPoints` contains `RoundId` (0x0C), `TeamIndex` (0x10), `RoundSpawnPoints` list (0x14), and `PlayerSpawnType` (0x18). Its enum values are `SpawnTypePVE=0`, `SpawnTypeCS=1`, `SpawnTypeNone=2`.
- `PlayerSpawnPoint` has no declared instance fields in this build; `PlayerSpawnRegion` has only `m_Transform` (0x0C), `m_Radius` (0x10), `m_Theta` (0x14), and `m_Color` (0x18), plus `OnDrawGizmos`. Therefore seeing `PlayerSpawnRegion` construction in an old trace is not proof that a player was spawned; it is a scene/config component, not the local avatar constructor.
- `RoomJoinNtf` contains a `join_player_list` and `room_info`; `RoomStateNtf` contains `room_id` and `state`; `RoomPlayerInfo` contains group/account identifiers, nickname, ready, role, and cosmetic fields. The new runtime probe reads only list count, room state, ready, and role—never account IDs or nicknames.
- `PlayerNetwork` derives from `Player`; its `InitProperties(Object,bool)`, `SetIsInWaitingRoom(bool)`, `SyncStateWithServer`, `UpdateKinematics`, and revive methods are present in the exact metadata. `Player` has a `MainCameraTransform` field and a `CharacterController`, among other avatar components.
- `GameFacade.IsNoWaitingRoomGame()` and `GameModeSettingManager.GetModeSetting(map_id, mode_id, isWaitingRoom)` are confirmed methods. The probe now logs their return/input values so we can verify whether the client itself classifies BR/CS as waiting-room modes and whether the correct mode settings are selected.

This narrows the next runtime diagnosis: after match-found, check whether the client enters a no-waiting-room branch, whether `RoomJoinNtf`/`RoomStateNtf` data is deserialized, whether `Player.CreatePlayer` is called and returns non-null, whether a `PlayerNetwork` object initializes, and whether `SetIsInWaitingRoom(true)` fires. The old `PlayerSpawnRegion` constructor hit alone does not answer any of those. The new Frida probe includes these hooks and is syntax-checked in CI; a fresh on-device trace is still required.


### Guest token payload inspection — 2026-12-29

The redacted guest-grant audit confirms `expires_in=1,296,000` (15 days) and a 30-day refresh window in the captured JSON. The embedded `access_token` and `refresh_token` values are opaque strings, not three-part JWTs, so there are no locally decodable `iat`/`exp` claims to verify. The HTTP handler refreshes `create_time`, `expiry_time`, `refresh_expiry_time`, and `expires_in` in JSON responses, while leaving both opaque token strings unchanged. `/oauth/token/inspect` is also a fixed captured response keyed only by method/path; the current handler discards the request body and does not validate the supplied token. This explains why a static local guest identity can reach the main screen in a prior run, but it is not evidence of a real renewable OAuth session or indefinite token validity. The actual remaining issue reported in Feedback.txt is downstream match join/scene transition after Start, not proof that guest login itself is broken.


The latest probe extension also hooks `Object.FindObjectOfType<PlayerSpawnRegion>` and records only whether a region pointer is returned. This lets the next trace distinguish a missing scene region from a later failure in room data or avatar creation. The updated Frida probe passed JavaScript syntax validation in CI run 52573525931 (success). No new device runtime trace has been collected yet.


### Full mode metadata cross-check added to schedule extraction

The TCP schedule extractor now verifies the entire notification tuple `(map_id, game_mode, match_mode)` against the captured request mode, not just `game_mode`. This protects against accidentally pairing a BR request with a Zombie/CS notification that happens to share framing. The refreshed schedule extraction workflow passed on commit `ad03c76cb7fd9ccde5afec1123b669cf65a7ebe4` and regenerated the three mode schedules successfully.


### Match-found to UDP session correlation — capture-backed timings

The matchmaking correlation artifact (run 52576006043; artifact 18168600446) confirms the notification-to-UDP sequence by source/destination tuple and timestamps:

- Classic BR: TCP 10701 request at 1797199240.127; MatchmakingSussNtf at 1797199255.383; client UDP HELLO on 10112 from source port 39289 at 1797199256.267 (884 ms after notification), 28 bytes; server's first UDP response is 14 bytes at 1797199256.624; the first cmd=100 lobby request is 780 bytes at 1797199272.396 (16.13 s after HELLO). A second UDP source port, 40019, starts at 1797199317.680 (62.30 s after notification) and sends an 868-byte cmd=100 at 1797199347.186. This supports the first 780-byte session as the waiting-island stage and the later 868-byte session as the PvP battle-stage candidate.
- Clash Squad: the notification advertises (map_id=1, game_mode=15, match_mode=1). UDP source port 38468 starts 1.215 s later, with the same 28-byte HELLO and 14-byte server response, then a 780-byte cmd=100 after 16.12 s. A later source port 39745 starts 49.73 s after notification and sends 868-byte cmd=100 after 29.85 s. The same waiting-then-battle sequence is observed.
- Zombie PvE: notification advertises (6,101,1). UDP source port 52940 starts 3.069 s later, then sends an 868-byte cmd=100 after 6.783 s. It is classified as direct_pve, with no preceding 780-byte waiting-island session. This is direct evidence that packet size alone cannot identify PvP battle: Zombie also uses 868 bytes, but enters direct PvE.

The 10702 auxiliary TCP socket is a separate control channel: captures show a 559-byte client cmd=1 hello, cmd=18 updates, 2-byte keepalive requests and one-byte server keepalive acknowledgements. The match data sessions are UDP to 10112. Do not confuse 10702 with the UDP match tuple.

### Real request fixture comparison

The 105-byte Classic request fixture is byte-for-byte identical to the request in SENT 1.39 waitin island and modes fix.pcap. In other captures, the same 105-byte request schema and mode field are present, but the opaque field-6 session identifier changes, so whole-frame equality is not a valid cross-session test. The correlation tool now reports both raw byte differences and a normalized structural comparison that masks only that opaque field. The Clash Squad request's mode field is 15, and its notification independently reports (1,15,1); Zombie request mode 101 matches notification (6,101,1). This cross-mode evidence now supports interpreting notification nested fields 6/7/8 as map/game/match metadata, rather than relying on the earlier single synthetic fixture.

These are capture/research milestones, not runtime proof that our local responder successfully drives the app through the same sequence. The runtime still needs mode-aware notification/session selection, and the 780-to-868 PvP session transition must be associated with actual client lifecycle rather than inferred by alternating HELLO count.


### Additional login/discovery TCP services found in the PCAP set

The all-endpoint inventory exposed a second TCP service chain that is separate from the local 10701/10702 matchmaking path:
- Port 6674 uses a 4-byte big-endian length prefix and protobuf. Its server reply is a compact endpoint record: field 1 IPv4 bytes, field 2 port, field 3 status. In the retained captures it returns different endpoints per discovery exchange: `SENT 1.39 waitin island...` → `148.222.67.6:13006`; `clash squad.pcap` → `148.222.67.10:12006`; `2.pcap` → `148.222.66.205:10006`; and `zbi.pcap` returns three endpoints across separate exchanges: `148.222.66.230:12006`, `148.222.66.212:8006`, and `148.222.67.1:11006`. Other CS captures also return 8006 endpoints. These are observed discovery results, not yet assigned to individual gameplay functions.
- Ports 13006, 12006, 8006 and 11006 also use 4-byte length-prefixed protobuf. Their initial request bodies share a 161/163-byte nested device/login-info block; server replies advertise adjacent service ports (for example 13008/13020, 12008/12020, 8008/8020, 11008/11020) and send periodic small keepalive/status frames.
- Port 8012 carries a larger protobuf login exchange. The client request contains a nested device/login-info message plus a second 128-byte field; an exact field-for-field match to `LoginReq` is not yet proven. The server response is about 992 bytes with repeated nested messages and may be `LoginRes` or a wrapper around it; exact mapping is not yet proven. Il2CppInspector confirms `LoginReq` fields such as game-server ID, client version, device/network info and region, and `LoginRes` fields such as account profile, server time, chat/voice endpoints, region mapping and game-server-node-manager list. We do not log account IDs, nicknames, device IDs or tokens.

These are observed online-capture flows, not yet proven requirements for the offline local route. They are not currently listeners in `srv_139.py` (which serves HTTP 8088, lobby TCP 10701, auxiliary TCP 10702 and match UDP 10112). The old PC test kit's 6674/8012/13006 responders now look materially relevant rather than incidental. Next check is runtime correlation: the Frida probe now traces `UIModelLogin.RequestLogin`, `CreateLoginReqInfoData`, middle/last login processing, error codes, and safe `LoginRes` getters. If those methods fire in the offline client, we will know whether the 8012 LoginReq/LoginRes chain is part of the main-screen path and whether it must be integrated into the in-app server.


### Runtime integration audit and spawn probe extension

A fresh source audit supersedes the older handoff note that mode routing was still entirely unwired. Current srv_139.py already decodes the client cmd=3 mode value on TCP 10701, selects the matching captured timed TCP schedule, rewrites the advertised UDP endpoint to local 127.0.0.1:10112, stores the pending mode, and loads mode-indexed UDP streams. Zombie mode bypasses the PvP waiting/battle branch and selects its direct-PvE stream. However, PvP stage selection still uses a per-client-IP UDP HELLO counter: first HELLO = waiting, next = battle. That matches the observed capture order but is not yet a robust session identity/lifecycle association. It must be improved or explicitly guarded before we call runtime routing complete.

The new Frida probe now logs PlayerNetwork constructor calls and PlayerSpawnRegion / PlayerSpawnPoint / PlayerRoundSpawnPoints construction, in addition to Player.CreatePlayer entry/return, PlayerNetwork.InitProperties, SetIsInWaitingRoom, room join/state getters, dispatcher registration/invocation, GameFacade.IsNoWaitingRoomGame, GetModeSetting, and PlayerSpawnRegion lookup. This creates a useful diagnostic chain for the waiting-island avatar failure, but the actual cause is still unknown until a fresh device trace is captured. CI syntax validation passed for the probe on run 52576559881; the later hook additions were syntax-checked in the same research workflow.

A new capture extraction check is being added to compare PvP WAIT_WELCOME_HEX and BATTLE_WELCOME_HEX. If the two handshakes are identical, we can defer final PvP stage selection until the first cmd=100 packet length (780 waiting vs 868 battle), avoiding reliance on HELLO count. If they differ, the server must preserve a provisional stage decision and validate it against the cmd=100 length before replaying the stream.


### Other captured network dependencies classified

The 18080 HTTP traffic is plain GET downloads of promotional UI images (for example pass/news/banner JPG/PNG assets), not the player model or match-state stream. The local config already sets `skipResourceDownload=true` and points CDN URLs at localhost, so these image requests should not be treated as a blocker for spawning. The capture also contains TLS sessions with SNI names including `client.barbosasmobile.com`, `connect.barbosasmobile.com`, `versionscommon.barbosasmobile.com`, `cdn.bsmobile.fun` and an AppsFlyer endpoint; their payloads are encrypted and their gameplay necessity is unproven. A separate older Android logcat records a 30-second timeout to `android.bugly.qq.com:80`, which is consistent with telemetry/reporting and is not evidence of a core login failure.


### HTTP MajorLogin versus TCP LoginRes are distinct protocol layers

The exact type metadata confirms two separate protobuf models: `MajorLoginRes` (HTTP `/MajorLogin`, containing account/region/token/TTL/server_url fields) and `LoginReq`/`LoginRes` (the separate login request/profile response types, including device/network fields and a game-server-node-manager list). Do not treat the HTTP guest grant or `MajorLoginRes` as interchangeable with the 8012 `LoginRes` exchange. The Frida probe now records constructor hits for `LoginReq`, `LoginRes`, `MajorLoginRes`, the HTTP `MajorLoginRes.server_url` length/TTL, and sanitized `LoginRes` fields. This will show whether legacy guest login bypasses the 8012 path or still constructs these types.


### Captured matchmaking timing confirmed

The extracted TCP schedules preserve the real delay and intermediate status traffic instead of sending match-found immediately:
- Classic BR mode 1, tuple `(1,1,1)`: 105-byte request; 777-byte success notification after 15,256 ms; 20 status frames plus the initial ACK.
- Clash Squad mode 15, tuple `(1,15,1)`: 105-byte request; 772-byte success notification after 72,995 ms; 30 status frames plus the initial ACK.
- Zombie PvE mode 101, tuple `(6,101,1)`: 105-byte request; 775-byte success notification after 73,045 ms; 30 status frames plus the initial ACK. Its UDP route is direct PvE, not a waiting-island/battle pair.

This is why the old content-only TCP replay was misleading: it returned the BR-style match-success conversation immediately and did not preserve each mode's captured matchmaking wait. The mode-aware runtime now schedules the correct captured exchange and selects the corresponding UDP stream; this is implemented in the candidate build but still awaits a fresh device run to verify the visual scene and avatar spawn.


### PvP stage lifecycle hardening — implementation pending candidate build

The capture-derived welcome packets are not interchangeable: the mode-stream artifact (run 52576868337, artifact 18168496133) shows both Classic BR and Clash Squad WAIT_WELCOME and BATTLE_WELCOME are 40 bytes but differ in content. Therefore the server cannot safely wait until cmd=100 to choose the welcome response. The previous per-IP HELLO counter was too eager: a reconnect or duplicate HELLO before the waiting stream completed could be misrouted to battle.

Replaced the count-based stage progression with a per-client PvP stage tracker. A new TCP match request creates a generation and resets the stage to waiting. The stage advances to battle only after the waiting UDP replay finishes naturally; a stopped/failed replay does not advance it. Generation checks prevent a late callback from an older match from advancing a newer match. Zombie remains direct_pve and does not use this tracker. The tracker is now explicitly embedded as mode_routing.py by the incremental APK updater, rather than relying on a development-only Python import.

Regression tests now cover repeated HELLOs remaining in waiting, waiting-to-battle progression only after completion, stale-generation rejection, and embedding/verification of mode_routing.py. The protocol test workflow passed on commit fc1652e9fba4c0f1b871d799fbbb91b5c5efe89f. The incremental candidate build for that commit is still running; this is not yet an installable/tested release.


The 8012 response contains many repeated field-3 nested messages, each with two length-delimited values plus one varint, and two field-5 nested endpoint records (IPv4, port 6674, status). The exact `RegionIDMapping` metadata has only `id` and `region`; `GameServerNodeManagerDesc` has `region`, `node_name`, `server_ip`, `is_default`, and `warn_capacity`. The observed field-3 shape does not match either class field-for-field, so the 8012 response may be a wrapper or another config type; mapping it directly to `LoginRes` is not proven. The analyzer extracts only valid IPv4 strings (never account/device/token strings) to compare returned endpoint data with the 6674 discovery exchanges.


### Runtime probe now captures actual socket destinations

Added a filtered `libc.connect` hook to the Frida probe. It records only destination port, address family, and broad scope (`loopback`, `private`, `public`, or IPv6), and only for the known 1.39 service-port set (HTTP/CDN, 6674/8012, 8006/11006/12006/13006, 10701/10702/10112 and their advertised adjacent ports). It does not log full IPs, request payloads, tokens, device identifiers or player identity. This will settle whether the local client actually attempts the old 6674/8012/backend chain or uses only the embedded 10701/10702/10112 route.

The probe also now records `LoginRes.get_region_id_mapping()` and `get_ping_addr_list()` counts in addition to the game-server-node-manager count. These three list counts can tell whether the 8012 response's region and endpoint configuration is consumed before the client reaches the main menu. The probe's prior syntax check passed in CI run 52579051985; the newest LoginRes list-hook update is queued for CI.


A further decode of the 8012 response shows two nested endpoint records under top-level field 5: `202.81.118.3:6674` and `202.81.118.1:6674`. That ties the 8012 response to the 6674 discovery service: the 8012 exchange appears to provide configuration/region data that includes the discovery-server addresses, and 6674 then returns a concrete game-server IP/port such as 13006, 12006, 8006, 11006 or 10006. This is now a strong observed chain in the PCAPs, although we still need the on-device connect trace to establish whether the offline/legacy-guest route invokes it.


### PvP UDP stage selection hardened

The runtime no longer chooses waiting-vs-battle by counting UDP HELLOs from a client IP. `PvpStageTracker` now keeps a per-client match generation and advances from `waiting` to `battle` only when the waiting-island replay actually completes; a late completion callback from an older match cannot advance a newer match. Zombie remains `direct_pve` and never enters the PvP stage tracker. Regression coverage now deliberately seeds the legacy HELLO counter to 99 and verifies that the second UDP session still receives the waiting stream until completion. CI passed this tracker/test state in run 52579507868.


### One-run waiting-island player creation verdict

The Frida probe now emits one consolidated event 40 seconds after the first `OnMsgMatchMakingSussNtf` in the run: `WAITING_ISLAND_PLAYER_CREATE_VERDICT`. Its `result` is one of:

- `PLAYER_OBJECT_RETURNED`: at least one `Player.CreatePlayer` call returned a non-null Player object. The event also counts returned objects with non-null MainCameraTransform, CharacterController and FollowCamera references, plus FollowCamera getter results.
- `ONLY_NULL_RETURNS`: the factory was called, but every observed return was null.
- `NO_CREATE_CALL`: no factory call occurred during the 50-second window after match-found. Investigate the upstream room/spawn dispatch path (RoomJoinNtf, RoomStateNtf, WaitingResponseHandler, spawn-region lookup and UDP dispatcher events).

The counters reset at match-found so a main-lobby player creation cannot contaminate the island verdict. The event also includes call and return counts. Keep the trace running for at least 40 seconds after match-found; use a PvP BR run, not Zombie, because Zombie intentionally bypasses the waiting island. This event answers whether the factory returned Player objects and whether those objects acquired camera/controller references. It does not yet identify which returned object is the local avatar: the factory may also create remote player objects, and the bool/value-type parameters are still being mapped. Local-vs-remote classification is the next static/runtime correlation gate.

CI was updated to run `node --check tools/frida_spawn_probe_139.js` whenever the probe changes. Method-address extraction is also running against the exact Barbosa 1.39 ARM32 library and metadata; its report will validate the offsets/signatures before we treat the Frida trace as conclusive.


### Incremental candidate build checkpoint — 2026-12-29

The tracker-integrated candidate build completed successfully on commit `16d6c104f384ab4c940d977fe2a835baab5ca568` (workflow run `52579853093`, artifact `18170620292`). The build includes the lifecycle-based `PvpStageTracker` in `srv_139.py` and embeds `mode_routing.py`; CI syntax/protocol tests, capture extraction, incremental patching, zipalign and signing all completed successfully. This remains a candidate, not a device-validated release. The newer spawn-verdict Frida probe is a separate diagnostic script and does not require an APK rebuild.


### Exact 1.39 player creation metadata verified

Il2CppInspector completed against the exact Barbosa 1.39 ARM32 `libil2cpp.v7a.so` and metadata (workflow run `52580072072`, artifact `18169773297`). It confirms `Player.CreatePlayer` at `0x01002B6C` returns `Player*`, with signature `(this, Transform*, UInt64, QWiJtu0081D, bool, Object*, MethodInfo*)`. The probe's non-null return test is grounded in the actual 1.39 metadata, not a guessed void method. The ARM32 `UInt64` consumes r2/r3, so the custom value-type `QWiJtu0081D`, bool and extra object are stack arguments. `QWiJtu0081D` is a struct, not an enum; its semantic role is not yet established, so the probe no longer logs its raw value. The boolean is logged neutrally as `flag`, without assuming it means local-player.

The same exact metadata confirms `Player.MainCameraTransform` at object offset `0x30`, `CharacterController` at `0x68`, and `FollowCamera` at `0xD8`. `PlayerNetwork` derives from `Player`; its constructor is `0x009514B8`, `InitProperties` is `0x0094EB08`, `SetIsInWaitingRoom` is `0x0094D248`, and `UpdateKinematics` is `0x00948490`. The one-run verdict reports these camera/controller pointer states on returned Player objects, plus counts for PlayerNetwork construction, InitProperties, waiting-room state and kinematics updates. The observation window is 50 seconds after match-found, covering the longest retained waiting-island capture window (about 44.4 seconds).

`PlayerSpawnRegion` has `m_Transform` at `0x0C` and `m_Radius` at `0x10`; `PlayerRoundSpawnPoints` holds a list of points and a spawn-type enum (`SpawnTypePVE=0`, `SpawnTypeCS=1`, `SpawnTypeNone=2`). These are static component layouts only; they do not prove that the BR scene instantiates or selects those components. Runtime hits will decide that. The probe's JavaScript syntax validation passed in workflow run `52580072072`; the latest camera-field extension is queued for the same validation workflow.


### Camera attachment path narrowed further

The exact 1.39 `Player` type metadata exposes a `FollowCamera` getter at `0x008E77A0` (obfuscated property name `HYyirD^`) and stores the `FollowCamera` reference at object offset `0xD8`. The probe now records the getter's return pointer (first eight calls only), alongside the `MainCameraTransform`, `CharacterController`, and `FollowCamera` field-null states captured immediately after `Player.CreatePlayer` returns. This separates three outcomes in one trace: no Player object, Player object with missing camera/controller references, or a Player object whose camera getter returns a valid object. `FollowCamera` type layout is also included in the next exact-metadata extraction artifact so we can trace its own initialization chain rather than guessing from field names.


### Guest-login response inventory and unresolved backend path

The current captured HTTP reply table contains 41 method/path entries, including `POST /oauth/guest/token/grant`, `GET /oauth/token/inspect`, `POST /MajorLogin`, `POST /GetLoginData`, and the profile/bootstrap endpoints used after login. `srv_139.py` serves these by exact method/path on local HTTP 8088. `GetLoginData` is rewritten so its secondary TCP endpoint points to local `127.0.0.1:10702`; the matchmaking/lobby endpoint is already local 10701. OAuth expiry timestamps are refreshed at response time when the captured JSON contains the relevant fields.

This establishes that the guest-login response set exists in the candidate, but not that the current app successfully consumes every stage. The separate captured TCP 8012 configuration exchange and TCP 6674 discovery service are not listeners in `srv_139.py`. The new device probe records `UIModelLogin.RequestLogin`, `CreateLoginReqInfoData`, middle/last response processing and filtered socket destinations. If a clean guest run attempts 8012 or 6674 before reaching the main menu, that will be the next missing-service gate; if it uses only local 8088/10701/10702, the existing guest route is sufficient to proceed to the lobby test. No token contents are logged or stored in the progress report.


### Correction: Player factory may create remote players too

A further metadata check found that `QWiJtu0081D` in the `Player.CreatePlayer` signature is a custom struct, not an enum. Its raw value is now omitted from the trace. More importantly, `Player.CreatePlayer` is a general Player factory and may be invoked for remote entities as well as the local avatar. Therefore `PLAYER_OBJECT_RETURNED` is deliberately an object-level verdict, not yet a claim that the local character spawned. The trace now aggregates camera/controller references across all returned Player objects and records which Player pointers receive a non-null `FollowCamera` getter result. The next static pass expands the full Player class body and searches local-player manager/factory methods so we can distinguish the local object without guessing what the obfuscated bool means.


### Camera-controller attachment correlation added

The 1.39 metadata identifies `CameraControllerBase` as the owner of the actual Unity `Camera` reference (`Camera` field at `0x0C`), with `get_Camera` at `0x017A8514` and `set_Camera` at `0x017CFC64`. The probe now follows the chain `Player -> Player.get_FollowCamera -> FollowCamera -> CameraControllerBase.get_Camera/set_Camera`. It correlates pointers in memory only for the duration of the trace and reports counts, not account/player IDs. The aggregate verdict now distinguishes a returned Player object from one whose FollowCamera controller actually has a non-null Camera assigned. That is a stronger local-avatar/camera-readiness signal than Player object creation alone, while final local-vs-remote semantics still await the expanded Player factory/manager metadata pass.


### Local-versus-remote player discriminator found

The expanded exact 1.39 method report surfaced the decisive discriminator methods:
- `Player.IsLocalPlayer()` at `0x008D5020` returns a bool for a concrete Player object.
- `Player.IsLocalPlayer(UInt64, QWiJtu0081D)` at `0x008E6AAC` returns a bool using the same two identity-typed inputs present in `Player.CreatePlayer`'s signature.

The Frida probe now hooks both methods without logging either identity value. It correlates the static overload's result to an in-progress `Player.CreatePlayer` call on the same thread, and maps the instance method's result to the returned Player pointer. The one-line event `WAITING_ISLAND_PLAYER_CREATE_VERDICT` now has definitive local/remote-aware outcomes:
- `LOCAL_PLAYER_CREATED`: at least one returned Player object is positively classified local.
- `ONLY_REMOTE_PLAYERS_CREATED`: Player objects were created, but every classified object is remote.
- `ONLY_NULL_RETURNS`: factory calls occurred but all returned null.
- `NO_CREATE_CALL`: the factory was never called during the 50-second post-match-found window.
- `PLAYER_OBJECTS_RETURNED_LOCALITY_UNKNOWN`: objects were returned but the local/remote discriminator did not run for them; treat this as incomplete evidence, not success.

The same event reports whether the local object has a FollowCamera controller with an actual non-null Unity Camera assigned. This now answers the user's requested created-vs-not-created question in one BR run, and distinguishes a missing local spawn from a remote-only entity stream. The exact metadata and probe syntax are validated in CI; a device trace is still required to produce the actual verdict.


### Duplicate listener startup guard

The server previously guarded `start()` only within one imported module object. If the Android bootstrap imported `srv_139.py` under multiple module names in the same Python process, each alias could attempt to bind HTTP 8088 and start duplicate TCP/UDP listeners. Startup now uses a process-wide registry stored on Python `builtins`, so the first module import starts the four listeners and later aliases return the same HTTP server without rebinding. A regression test imports two aliases and asserts one HTTP bind plus exactly four listener threads total. This addresses the known repeated `Address already in use` symptom when it is caused by duplicate module imports; a genuinely separate Android process would still have its own registry and must be checked in logcat.


### Candidate rebuilt with process-wide startup guard

The incremental Barbosa candidate including the process-wide listener startup guard completed successfully (workflow run `52584311871`, artifact `18170278522`, commit `653bab49184bf5d5c1505d69b506dc271a98270d`). The protocol/regression workflow passed, captured mode streams were extracted, the existing Barbosa APK was patched incrementally, then zipaligned and signed. This candidate includes the completion-driven PvP stage tracker, mode-indexed BR/CS/Zombie capture streams and the process-wide startup guard. It is still not device-validated. The updated local-vs-remote Frida probe syntax also passed CI on commit `279bc11893e10f41f70a19f66cbd7d0988744f6d`; its exact method-address artifact is still running.


### Direct local-player accessor found

The `GameFacade` type layout exposes `CurrentLocalPlayer()` at `0x015F6198`, returning `Player*`, and `GetLocalPlayerOrObserver()` at `0x015F6858`. This is a stronger identity source than inferring locality from a factory flag. The Frida probe now hooks `GameFacade.CurrentLocalPlayer`, retains only its returned object pointer for in-memory comparison, and checks whether it matches one of the `Player.CreatePlayer` return pointers collected after match-found. No player IDs or raw identity structs are logged. At verdict time, the direct accessor match takes priority; `Player.IsLocalPlayer` remains a secondary cross-check. The event can now distinguish `LOCAL_PLAYER_CREATED` (direct pointer match or positive local-player method), `ONLY_REMOTE_PLAYERS_CREATED`, `ONLY_NULL_RETURNS`, `NO_CREATE_CALL`, `LOCAL_PLAYER_PRESENT_UNTRACKED` (accessor returns a Player not seen from the factory), and `PLAYER_OBJECTS_RETURNED_LOCALITY_UNKNOWN`. It also reports whether that local object has a FollowCamera with an actual Camera assigned.


## 2026-12-29 — Phase 1 HTTP/login and menu-service audit

Source review of the active-branch `docs/server/replies.json` and `docs/server/srv_139.py` confirms 41 captured HTTP method/path entries. The captured set includes the guest-token grant and token-inspection routes, `MajorLogin`, `GetLoginData`, `GetPlatformProfile`, `LoginGetDesc`, profile/backpack, gacha information and purchase, loadout selection, profile selection, broadcast, store and exchange-store routes. This is useful coverage for the intended first-install/menu features, but the existence of a captured response is not proof that the feature works or that state changes persist.

### Confirmed current HTTP handler limitations

- `H._handle()` reads and discards the entire POST request body. It does not parse the request payload or use it to select/modify a response.
- `lookup_http_response()` prefers a method+path entry but falls back to path-only lookup. A method mismatch can therefore still receive a captured response for the same path.
- Unknown paths receive an empty HTTP 200 response rather than an explicit diagnostic/error response to the client.
- Responses are captured static payloads. There is no account/profile/item persistence layer in this handler; captured `SelectProfile`, `ChooseLoadout`, `PurchaseGacha`, etc. replies do not establish that a chosen name, equipped outfit, spin result or unlock is stored for the next launch.
- `GET /live/ver.php` capture has an empty `billboard_msg`; current code only rewrites the remote version string to `1.39.0`. The requested Infernuzz billboard message is not implemented yet.
- The guest-token response is a captured fixed identity, not a demonstrated per-install account-creation flow. OAuth expiry fields are refreshed locally, but that alone does not establish that the client accepts the full login sequence or that account data is unique/persistent.
- `GetLoginData` is rewritten to route the secondary service endpoint to local `127.0.0.1:10702`; the primary lobby endpoint is local `10701`. This does not yet prove no other bootstrap/discovery service is contacted.

### Implications and next implementation work

1. Capture the actual first-install request/response order on a clean 1.39 install and correlate it with the existing Frida socket-port probe and `srv139.log`. Specifically distinguish local 8088/10701/10702/10112 traffic from any attempts to use captured discovery/config services such as 8012 or 6674. Do not guess which missing service causes the network-connection error.
2. Build a request-aware HTTP compatibility layer only after recording the relevant request schemas. Preserve method-specific response selection, parse required POST fields, and return correct content types/statuses.
3. Replace the fixed guest identity with a deterministic local guest profile/account store appropriate for an offline single-user install. Persist the chosen name and profile state locally; do not log or commit access/refresh tokens.
4. Add a persistent local state model for inventory, clothing/collection unlocks, equipped slots, loadout and gacha outcomes. Captured responses may seed the initial catalog, but mutations must update the local state and survive process restart.
5. Set the billboard in the version/bootstrap response using the exact requested text, then verify the client actually displays that field.
6. Investigate FPS/shadow visibility in the 1.39 UI/native metadata separately; no source evidence reviewed in this audit proves those controls are currently exposed or safely forced on.

### Evidence boundary

This is a static source audit, not a device test. No new claim is made that guest login, account-name creation, gacha, loadout persistence, billboard display, FPS/shadow settings or full offline operation now work. Existing successful CI checks validate code/regression tests only. Device traces and gameplay validation remain required.


## 2026-12-30 — Offline billboard implementation

Implemented the requested billboard value in the 1.39 local version response:

- Added `BILLBOARD_MESSAGE = "Welcome to Infernuzz's Offline Game"`.
- Added `rewrite_version_response()`, which parses the captured `/live/ver.php` JSON and explicitly sets both remote version fields to `1.39.0` plus the billboard field to the requested text.
- Added a regression test that verifies the exact message, both version fields, and preservation of an unrelated response field.
- The change is in `docs/server/srv_139.py` and `tools/test_srv139_aux_tcp.py`.

Validation:
- Protocol workflow for commit `24fd3a9095d36297ecfc407f6f29324847390de4` completed successfully: Python compilation, Frida JS syntax check, matchmaking/mode tests and server regression tests all passed.
- The incremental APK candidate workflow for the same commit is still running at the time of this note. It must finish before an APK artifact can be considered available.
- This is a server-response implementation and unit-test result only. The client billboard display has not been device-verified.

## Candidate pipeline finding

The active-branch candidate workflow `.github/workflows/update-139-aux-tcp.yml` is the appropriate incremental build path: it starts from the existing integrated `build139/Barbosa139-srv.apk`, extracts the Research PCAPdroid capture archive, regenerates UDP and mode-specific TCP/UDP schedule modules, embeds the active-branch server/protocol modules, then signs and uploads an artifact. It does not rebuild the Unity lobby or use the stale `claude-139-plan` workflow. However, the workflow still depends on the existing integrated base APK from the `build139` release; the artifact is only as current as that base client integration. Do not equate a successful incremental patch with full feature completion or device validation.


## 2026-12-30 — HTTP capture, service discovery and billboard packaging audit

### Candidate build after billboard packaging fix

The incremental candidate workflow completed successfully after updating the APK patcher to modify the embedded `assets/localConfig.json` as well as `assets/chaquopy/app.imy`.

- Workflow run: `52597404063` — success.
- Artifact: `legendary-barbosa-139-match-replay-candidate`, artifact ID `18176843552`, 719,248,286-byte ZIP.
- APK SHA-256 from the build log: `26692b9670e873d75eaa6d41e111ea86e223a7a1384b5bb23c5a3f8bed3bd3c2`.
- Package: `com.tech.barbosa`; version `1.39.0`, versionCode `2019081302`.
- Minimum SDK 15; target SDK 28; native ABIs `armeabi`, `armeabi-v7a`, `x86`.
- The workflow's syntax/protocol regression-test step, incremental patch, alignment, signing and artifact upload all passed.

This remains a CI-built candidate, not a device-validated release. The artifact ZIP digest is separate from the APK SHA-256 above.

### Local configuration: billboard source of truth

Inspection of the integrated base APK confirmed these values in `assets/localConfig.json`:

- `skipVersionCheck: true`
- `skipResourceDownload: true`
- `legacyGuest: true`
- `debugSkipRoomCheck: true`
- `testIAPBundleAllPurchasable: true`
- `serverUrl: http://127.0.0.1:8088/`
- `CDNAddr: http://127.0.0.1:8088/sbt/ABHotUpdates/`
- `verAddr: http://127.0.0.1:8088/live/`
- `BillboardDesc: ""` in the old base.

Because version checking is explicitly skipped by this config, setting only the server's `/live/ver.php` `billboard_msg` field was insufficient as a packaging fix. The incremental APK updater now sets `BillboardDesc` to the exact requested message, `Welcome to Infernuzz's Offline Game`, while preserving all other existing config values. The updater verifies the rewritten config after repacking, and `tools/test_update_embedded_server.py` now tests the exact message and preservation of the legacy guest/version flags.

The 1.39 version-response handler also retains its independent billboard and version rewrite. The client-side display still needs device confirmation.

### HAR login/menu sequence and route coverage

A safe schema-only analyzer was added for the retained `Research/Barbosa.Lobby.har`. It emits method/path, host, status, body sizes, header/parameter names, JSON key names and protobuf field/wire/length shapes; it does not emit request or response values.

The HAR contains 72 entries. The captured core login/menu sequence includes:

- `GET /live/ver.php` on `versionscommon.barbosasmobile.com` — HTTP 200.
- `POST /MajorLogin` and `POST /GetLoginData` on `client.barbosasmobile.com` — HTTP 200.
- `POST /GetPlatformProfile`, `POST /LoginGetDesc`, `GET /LoginGetProfile`.
- `POST /GetBackpack`, `GET /GetGachaInfo`, `POST /LoginGetBroadcast`.
- `GET /GetEPInfo`, `GET /GetCardsAndIAPInfo`, plus friend, clan, mail, attendance, pet and collection/ranking calls.

Important request-body coverage limit: the HAR reports a 762-byte request body for both `MajorLogin` and `GetLoginData`, but their raw body text is not present in the retained HAR. Their request protobuf schemas therefore remain unknown from this capture. `GetPlatformProfile` does have a captured 102-byte protobuf request, `LoginGetDesc` a 4-byte request, and `GetBackpack` a 2-byte request. Do not infer a first-time nickname-creation schema from the unavailable login bodies.

The static reply table has 41 method/path entries across 39 unique paths. Most core routes in the HAR are covered. Additional observed paths include `/GetBingoRewardsInfo`, `/GetDailyRankingReward`, `/GetPlatformFriendIDs` and `/GetPlatformFriends`; their retained HAR responses are HTTP 200 with empty bodies, which the current unknown-route fallback also approximates with an empty 200. `/GetEPSubscriptionBonusStatus`, `/GetInstallmentItems`, `/GetFreshActivityInfo` and `/ActivityTrigger` returned HTTP 404 in the HAR. Analytics/telemetry paths and third-party SDK calls are not treated as core game services. The current response table still has static `PurchaseGacha`, `ChooseLoadout` and `SelectProfile` replies; none of those static replies implements persistent inventory or account mutations.

The 1.39 PCAP HTTP analyzer that filters for local port 8088 produced no HTTP flows because the retained PCAPs capture original remote endpoints, not the patched on-device loopback listener. That zero-flow result must not be interpreted as absence of login HTTP traffic; the HAR is the source for the observed HTTP route sequence.

### Additional network-service dependencies discovered in retained captures

The protocol analysis workflow now inventories TCP port 10006 as well as the previously tracked auxiliary ports. Across retained captures:

- TCP 8012 has a length-prefixed protobuf request/response in `SENT 1.39 waitin island and modes fix.pcap` (305-byte request, 996-byte response). The response contains nested service-configuration records and references the 6674 discovery services.
- TCP 6674 discovery responses contain server endpoint pairs. Examples in the retained captures include BR/waiting-island traffic resolving to port 13006, Clash Squad captures resolving to 8006 or 12006, and Zombie captures resolving to 8006, 11006 or 12006. Treat these as observed per-capture endpoint assignments, not a fully decoded mode-to-port specification.
- TCP 13006, 8006, 11006 and 12006 carry length-prefixed protobuf-like handshake/keepalive frames in the relevant BR, CS and Zombie captures. Port 10006 appears in `2.pcap`, whose exact mode context is not established. The service replies include adjacent port values (for example, the observed base service port plus 2 and plus 14); the meaning of those fields is not yet mapped.
- The existing local server currently binds HTTP 8088, TCP 10701, TCP 10702 and UDP 10112. It does not currently bind 8012, 6674, 13006, 10006, 8006, 11006 or 12006. The retained Frida probe already tracks these ports (including 8008/8020), so a future device trace can establish whether the candidate actually attempts them.

The 1.39 `GetLoginData` response also contains a nested endpoint at `93.127.212.2:8080` (protobuf field 44, nested field 3). The existing login-network analyzer found no matching TCP flow in its selected captures. Its purpose is unknown; do not redirect it or claim it is required until a device trace or additional protocol evidence establishes that.

### Next technical gates

1. Determine whether 8012/6674 and the discovered 13006/8006/11006/12006 services are invoked by the integrated offline candidate, and whether they are required before the first menu or only in later match/session phases.
2. Decode the 8012 configuration records and 6674 endpoint selection with field semantics grounded in repeated captures; then decide which services need local emulation versus safe bypass.
3. Continue guest-login/nickname research. The retained HAR omits the raw 762-byte login bodies, so static metadata and a device-side request-shape trace are needed before implementing a nickname mutation.
4. Inspect profile/backpack/gacha/loadout state mutations and identify local persistence points; static replies alone are not sufficient.
5. Validate billboard display and the candidate's local-config routing on device only after the missing service dependencies are understood.

### New research tooling

- `tools/analyze_139_http_request_shapes.py` and `.github/workflows/analyze-139-http-request-shapes.yml`: safely inventory HTTP request routes on captured port 8088 when present and emit no values.
- `tools/analyze_139_lobby_har.py` and `.github/workflows/analyze-139-lobby-har.yml`: safely summarize the retained HAR, including protobuf response field shapes.
- `tools/analyze_139_auxiliary_tcp_ports.py` and `tools/analyze_139_auxiliary_protobuf_services.py` now include observed port 10006.
- `tools/analyze_139_embedded_http_paths.py` now reports the embedded local config's relevant flags and local URLs.
- `tools/report_methods.py` now searches the exact 1.39 IL2CPP metadata for nickname/profile, inventory, loadout, gacha, cosmetics, graphics, mode-selection and expansion-resource method names. Its metadata workflow is running for the expanded search.


## 2026-12-30 — Exact client metadata: nickname registration, inventory and gacha

### First-time nickname creation is now mapped to a concrete client method

The exact 1.39 Il2CppInspector metadata contains:

- `UIModelLogin_RequestPlatformRegister` at `0x00F56F20`, signature `void RequestPlatformRegister(String nickname, UInt32 avatar_id)`.
- `PlatformRegisterReq_set_nickname` at `0x024E9624`.
- `UIModelLogin_RequestLogin` at `0x00F54744`.
- `UIModelLogin_CreateLoginReqInfoData` at `0x00F55D64`.
- `UIModelLogin_ProcessSuccessfulLogin` at `0x00F5AB64`.
- The metadata also defines `PlatformRegisterReq`, `PlatformGuestBindReq`, `NicknameReq` and `ModifyNicknameReq`. The latter includes account ID, nickname, region and use-card fields and appears to represent a later nickname-change operation rather than first registration.

This is strong evidence that first-time nickname creation is a dedicated platform-registration flow taking a nickname and avatar ID. It is more specific than the earlier guess that a separate HTTP route must exist. The request transport, exact request/response message pairing, first-install invocation condition and persistence path still need to be traced before implementing it. The retained HAR omits the raw `MajorLogin`/`GetLoginData` request bodies, so those cannot be used to fill in the missing registration schema.

### Inventory, collection and gacha client entry points

Exact 1.39 metadata also identifies:

- `UIModelInventory_RequestBackpack` at `0x01105D8C`.
- `UIModelInventory_ChooseLoadOut` at `0x0110AB14`, signature `ChooseLoadOut(UInt32 oldItemId, UInt32 newItemId, Boolean)`.
- `UIModelInventory_UpdateBackPackInfo` at `0x011087E4` for `CSGetBackpackRes` updates.
- `UIModelCollection_RequestBackpackCollection` at `0x010C9DB8`.
- `UIModelGacha_RequestGachaInfoRes` at `0x010ED2E4`.
- `UIModelGacha_RequestGachaDescRes` at `0x010EB764`.
- `UIModelGacha_Purchase` at `0x010EDC08`, signature `Purchase(UInt32 chestId, GachaDrawType, ConsumeType, Boolean)`.
- `UIModelGacha_ExchangeGachaExtraReward` at `0x010ED908`.

These confirm the relevant client-side feature paths exist in 1.39; they do not prove the static local server currently handles their mutations. The message types include `CSGetBackpackRes`, `CSGetGachaInfoRes`, `CSLotteryReq`, `CSChooseLoadoutReq` and `CSSelectProfileReq/Res`. The next disassembly/type-layout pass now includes these exact methods and message types so their transport and field structures can be mapped.

The first-pass disassembly artifact was generated successfully, but its direct-call cross-reference section did not resolve useful callers and the short method snippets are not sufficient to establish request construction. Treat the metadata method addresses/signatures as confirmed; do not infer the transport or request schema from that disassembly output alone.

### Expansion asset presence in the integrated base APK

The CI APK inventory found 22,833 archive entries, including:

- `assets/android/gameassetbundles/main/gameentry.*`
- `assets/android/gameassetbundles/config/resconf.*`
- `optionalab_1` through `optionalab_38` — all 38 indexed optional asset-bundle files are present.
- Avatar/wardrobe asset paths and thousands of Unity resource files.

This is strong evidence that the integrated 1.39 base APK already contains a substantial set of expansion/optional asset bundles, despite `skipResourceDownload: true`. It does not yet prove every required clothing item is present, indexed, unlocked or loadable in-game. We should first verify the in-package asset index and actual wardrobe item-to-bundle mapping before enabling external resource downloads.

### HAR-to-static-response mismatch discovered

A body-hash and protobuf-shape comparison between the retained `Barbosa.Lobby.har` and the active branch's static `docs/server/replies.json` found several significant mismatches. This is not merely a hash difference from dynamic tokens: some responses have different sizes, repeated-record counts or even incompatible field structures.

Examples:

- `POST /MajorLogin`: same length (629 bytes) and same top-level field/wire layout; hashes differ, consistent with dynamic/account-specific fields.
- `POST /GetLoginData`: HAR 296 bytes / 27 top-level fields; static reply 283 bytes / 25 fields. HAR includes fields 20 and 31 that are absent from the static response. Existing local endpoint rewriting still needs to be reconciled with the full HAR shape.
- `GET /LoginGetProfile`: HAR 241 bytes with nested payload sizes 209, 15 and 10; static reply only 40 bytes with payload sizes 29, 5 and 0. The static profile is a minimal placeholder compared with the retained 1.39 profile response.
- `GET /GetFriendIDs`: HAR 34 bytes; static reply 10 bytes.
- `GET /GetEPInfo`: HAR 1,274 bytes / 119 top-level fields; static reply 1,018 bytes / 117 fields.
- `POST /GetBackpack`: HAR 43,968 bytes / 1,801 top-level fields; static reply 43,251 bytes / 1,775 fields.
- `GET /GetFriend`: HAR 1,080 bytes / eight repeated friend records; static reply 253 bytes / two records.
- `GET /GetGachaInfo`: HAR 60 bytes; static reply 50 bytes. Both have five repeated top-level entries, but nested record lengths differ.
- `GET /GetManualCollectInfo`: HAR is a 125-byte field-1 length-delimited message; static reply is a 2-byte field-15 varint. This is a top-level schema mismatch and is a clear collection-data defect.
- `POST /LoginGetBroadcast`: HAR 354 bytes; static reply 597 bytes.
- `POST /GetAttendance`, `POST /GetClanInfoByClanID`, `POST /GetClanRaceInfo`, `GET /GetCardsAndIAPInfo`, `POST /LoginGetSplash` and `GET /GetManualAllMapRewardStates` have matching top-level shapes (some exact lengths/hashes match).

The HAR and static table likely represent different captured account/session snapshots. Do not blindly replace all static replies with HAR bodies: profile, backpack, friend and other records may contain account-specific values. First map the message types and identify which fields are IDs, nicknames, inventory items, timestamps, endpoints and dynamic tokens. Then seed safe catalog data and build a local mutable state layer. `GetManualCollectInfo` and `LoginGetProfile` are high-priority response-shape fixes; `GetLoginData` is a high-priority login compatibility comparison.

### Immediate next steps

1. Complete the expanded type-layout extraction for platform registration, login, profile, backpack, gacha and collection protobuf types.
2. Trace `UIModelLogin_RequestPlatformRegister` through its callback and message construction; determine the actual route/command and what success response advances the UI.
3. Map the `GetLoginData` fields 20 and 31 against the exact 1.39 message definition before changing the local reply.
4. Correct the `LoginGetProfile` and `GetManualCollectInfo` response structures using the exact message schemas, then add tests.
5. Design local persistence for nickname, profile, unlocked inventory, equipped slots, collection and gacha results; do not leave `PurchaseGacha`, `ChooseLoadout` or `SelectProfile` as static no-op responses.


## 2026-12-30 — Registration and game-message schemas; runtime probes expanded

### Exact 1.39 protobuf model findings

The expanded Il2CppInspector type-layout artifact confirms these structures:

- `PlatformRegisterReq`: `nickname`, `access_token`, `open_id`, `region`, `avatar_id`, `platform_type`, `platform_sdk_id`, `source`.
- `PlatformRegisterRes`: `success` (bool) and `reason` (string).
- `CSGetManualCollectInfoRes`: only one property, `uint[] manual_event_ids`. Therefore the current two-byte `GetManualCollectInfo` reply (field 15 varint) is definitively the wrong message shape; the 1.39 response should be field 1 repeated uint IDs, or a valid empty instance.
- `CSGetBackpackReq`: `item_type` and `is_login`; `CSGetBackpackRes`: `wallet`, `selected_items`, and `items`.
- `CSLotteryReq`: `chest_id`, `gacha_type`, `chest_sub_id`, `consume_type`.
- `CSLotteryRes`: `lottery_goods`, `reward_goods`, `extra_one_goods`, `lottery_count_weekly`, `next_free_time`, one-/ten-draw purchase limits, `not_got_num`, `first_draw_reward_num`, `exchange_item_num`, and `has_big_reward`.
- `CSChooseLoadoutReq`: `uint[] loadouts` and `ulong group_id`; `CSSelectProfileReq`: `avatar_id`.

This establishes that gacha draws, loadout changes and profile selection have dedicated protobuf message models. It does not yet establish their command IDs or whether every operation uses the same TCP path. The static HTTP `PurchaseGacha`/loadout/profile routes should not be assumed to be the real mutation path until the client send calls are observed.

### Runtime probe additions

`tools/frida_spawn_probe_139.js` now also records:

- `UIModelLogin.RequestPlatformRegister`: nickname length only and selected avatar ID (never the nickname text).
- Registration callback: HTTP error code and whether a response object is present.
- `PlatformRegisterRes.get_success` and reason-string length.
- `HttpManager.RequestPost` and `CreatePostReq`: safe command/path text, request/response data-type flags and whether the data object is null; no body, token or credential contents.
- `UIModelGacha.Purchase`: chest ID, draw type, consume type and repurchase flag.
- `NetworkClient.Send` within two seconds of gacha or loadout actions: message type only, to correlate the action with the actual protocol command.
- Backpack request, collection request and loadout-change entry points.

This should allow the next on-device trace to identify the registration HTTP command and gacha/loadout TCP message IDs without collecting names, tokens, account IDs or packet payloads. No device trace has been collected yet.

### Ghidra limitation

An active-branch Ghidra workflow was added for the exact 1.39 native library and the login/inventory/gacha method addresses. The workflow ran, but Ghidra reported bad instruction data at the supplied method starts and did not produce trustworthy pseudocode. The Il2CppInspector metadata addresses and method signatures remain valid evidence, but the first-pass Ghidra output is not usable for call-flow conclusions. Runtime hooks and protobuf type layouts are the current reliable next steps.

### Pending correction

The invalid `GetManualCollectInfo` response is now fully explained by the 1.39 message definition. The next server change should replace its current field-15 response with a valid field-1 repeated-`uint32` message (or a valid empty instance), with a regression test. The exact captured manual event IDs can be extracted from the retained HAR if a populated initial collection state is preferred.


## 2026-12-30 — Critical candidate startup and embedded reply-data fixes

A further build-pipeline audit found two issues that earlier CI did not catch:

1. `srv_139.py` built `BY_PATH` before defining `rewrite_version_response()` and `BILLBOARD_MESSAGE`. The old unit-test fixture supplied an empty `DATA` dictionary, so the response loop never called the missing function and the import-order bug was hidden. The billboard helper is now defined before the response table is constructed. The server regression test now loads the real active-branch `docs/server/replies.json`, so startup exercises the real 41-route table.
2. The incremental APK updater preserved the base APK's old `replies_data.py` instead of embedding the active branch's `docs/server/replies.json`, `login_data_local.b64` and `tcp_conv.b64`. Changes to the active reply table therefore would not have reached the candidate. Added `--replies-data` to `tools/update_embedded_server.py`; the active candidate workflow now generates the module from current branch files, embeds it, verifies it after repacking and includes it in the workflow artifact. The updater regression test now verifies that the reply-data module is replaced, not merely preserved.

The `GET /GetManualCollectInfo` entry was also corrected from the invalid two-byte field-15 varint to a valid empty protobuf instance. Exact 1.39 metadata shows `CSGetManualCollectInfoRes` contains only repeated `uint32 manual_event_ids` on field 1. An empty instance is schema-valid and represents no manual event IDs yet; it does not grant collection unlocks. The regression test checks this shape.

Validation:
- Protocol/regression workflow run `52602077994` completed successfully, including real HTTP reply-table import, server tests, updater tests and Frida syntax.
- New candidate workflow run `52602078058` is building from commit `8a4ca88d178b302d1f9289dd75e238fe44c393b3`; the active replies-data embedding step and final APK artifact are not yet complete at the time of this note.

These fixes improve the reliability of the next candidate but do not validate guest registration, persistent nickname state, profile/inventory mutations or device gameplay.


## 2026-12-30 — Provisional local platform registration and nickname persistence

Based on the exact 1.39 metadata method `UIModelLogin_RequestPlatformRegister(String nickname, UInt32 avatar_id)`, its `PlatformRegisterReq` message and `PlatformRegisterRes(success, reason)` response, a provisional local registration handler has been added.

Current behavior:
- Handles `POST /PlatformRegister` (route spelling is inferred from the client method/message names and remains pending device confirmation).
- Parses only protobuf field 1 (nickname) and field 5 (avatar ID); access token, open ID, region and platform fields are deliberately discarded.
- Persists only `nickname` and `avatar_id` in `privateparty-profile.json` under the app-specific external files directory, with the Chaquopy home directory as fallback.
- Returns `PlatformRegisterRes(success=true)` after successful local persistence; returns a protobuf failure response if the request is invalid or storage fails.
- On subsequent `POST /GetLoginData`, rewrites `LoginRes.nickname` (field 4) to the persisted player-selected nickname. The existing captured response and all unrelated fields are preserved.
- No auth token, open ID, account ID, device identifier or raw nickname is written to logs.

Regression coverage now includes synthetic `PlatformRegisterReq` parsing, persistent file round-trip, response encoding, nickname rewrite and a simulated `POST /PlatformRegister` followed by `POST /GetLoginData`. The test fixture loads the actual active-branch `replies.json`, so the module import also exercises the real response table and catches initialization-order regressions.

Validation:
- Protocol workflow run `52603117834` completed successfully, including Python compilation, server regression tests, updater tests and Frida syntax validation.
- Candidate workflow run `52603117918` is building from commit `3d188ec248be1e5f0c69c87ed02c918f0a53c387`; final artifact status is pending.
- The route name and request field tags are strongly supported by the metadata but still need a device-side `HttpManager.RequestPost` trace. The runtime probe now records the safe command string to confirm the actual path and request/response types.
- No claim is made that guest login or name creation is device-verified. The handler may not be invoked if `legacyGuest` bypasses platform registration in this build.


## 2026-12-30 — Typed HTTP route map, offline customization gate and candidate artifact

### Client-side HTTP routing is now much clearer

The exact 1.39 metadata identifies these shared generic HTTP entry points:

- `HttpManager.RequestPost<T>` shared implementation at `0x01BACA40`. Constructed generic instantiations include `MajorLoginRes`, `PlatformProfileRes`, `PlatformRegisterRes`, `PlatformGuestBindRes`, and other menu/profile responses.
- `GameFacade.SendServerRequest<T>` shared implementation at `0x01BA6050`. Constructed generic instantiations include `CSGetBackpackRes`, `CSLotteryRes`, `CSSelectProfileRes`, `CSUnlockProfileRes`, and `CSGetManualCollectInfoRes`.

This confirms that the main backpack fetch, gacha draw, profile selection and manual-collection fetch paths are typed HTTP requests, not the UDP matchmaking channel. The static HTTP route table therefore is relevant for these operations, but static replies still do not implement mutations or persistent inventory.

The exact `UIModelLogin` metadata also exposes:
- `PropID_LoginRetNewUser = 4`
- `PropID_RegisterSuccess = 256`
- `PropID_GuestBindSuccess = 8`
- `PropID_LoginRetOK = 2`
- Dedicated `RequestPlatformRegister(String nickname, UInt32 avatar_id)`, with a `PlatformRegisterRes(success, reason)` callback.
- A nested registration callback and two follow-up callbacks, including a `randomName` field. This indicates the client has a built-in registration retry/name-generation path; the exact runtime sequence still needs observation.

The expanded Frida probe now hooks the generic `HttpManager.RequestPost<T>` entry point at `0x01BACA40` and records only the safe command string, data-null flag and request/response type flags. It also records region-selection and platform-profile request stages, plus offline-login model entry points. No request body, access token, open ID, account ID or nickname text is logged. This is the key hook needed to confirm whether the inferred `/PlatformRegister` route is actually used.

### Important offline cosmetics warning

The exact 1.39 string table contains:

`AVATAR CUSTOMIZE IS DISABLED IN OFFLINE VERSION, PLEASE LOGIN!`

The metadata also exposes `GameFacade.OfflineMode` and separate `UIModelUser.LoginOffline`, `UIBaseModel.LoginOffline` and `UIModelManager.LoginOffline` methods. This is a concrete warning that some avatar-customization UI may be explicitly gated when the client enters its built-in offline-login path. It does not prove that every wardrobe or cosmetic path is disabled, but it means the offline cosmetics requirement needs a focused gate investigation before we claim it works.

### Profile message research expanded

The selected-type extractor now includes `LoginProfileRes`, `CSGetProfileListRes`, `BaseProfileInfo`, `AccountInfoBasicBundleRes` and related profile models, in addition to the registration, inventory and gacha structures. The matching metadata workflow is running for the latest expanded target list. Its output will be used to fix the severe `LoginGetProfile` HAR/static shape mismatch rather than copying account-specific HAR data blindly.

### Candidate build and install status

A complete incremental candidate was successfully built from commit `3d188ec248be1e5f0c69c87ed02c918f0a53c387`:

- Workflow run `52603117918`: success.
- Artifact `legendary-barbosa-139-match-replay-candidate`, ID `18178468640`.
- APK SHA-256: `2a6654f8f9cb3db8e560e682622a2b9d041f47551e8a78c6362fcc182607640d`.
- Package `com.tech.barbosa`, version `1.39.0`, versionCode `2019081302`.
- Minimum SDK 15, target SDK 28; native ABIs `armeabi`, `armeabi-v7a`, `x86`.
- Incremental patch, active-branch reply-data generation, signing, manifest inspection and artifact upload all passed.

However, that candidate predates the subsequent app-private profile-storage adjustment. The newer candidate build from commit `6575f7690769fe6fa8e7841c7074b9abbb8b8c58` was still running at the time of this note (workflow `52603572396`). Do not treat the older artifact as the latest candidate, and do not install it as a validation release yet. Neither candidate has been tested on a physical device.

The updater's verification checks the embedded `localConfig.json` billboard value and current reply-data module. One console message in `tools/update_embedded_server.py` still incorrectly says only `app.imy` was replaced; the actual patcher also replaces `localConfig.json` and the embedded reply-data module. Correct this stale diagnostic message during the next updater edit.

### Current limitations and next steps

1. Confirm the actual first-time registration command/path and request/response data types using the new generic HTTP hook; the current `/PlatformRegister` handler is provisional.
2. Confirm the protobuf field numbers used for nickname and avatar ID. The current local handler assumes field 1 and field 5; the unit test is synthetic and is not a captured request.
3. Complete the expanded profile type-layout workflow, then repair `LoginGetProfile` with a schema-correct response.
4. Investigate the offline avatar-customization gate and distinguish wardrobe browsing/equipping from the separate profile/customization feature.
5. Correlate `UIModelInventory.ChooseLoadOut` with generic HTTP or `NetworkClient.Send`; do not assume the old `/ChooseLoadout` static route is the live mutation path.
6. Continue the 8012/6674 discovery and match-service dependency investigation.
7. Only after the current candidate build is complete and the login/service path is sufficiently covered should we schedule a device install/trace. A successful CI APK build is not proof of guest login, lobby spawn, cosmetics or match play.


## 2026-12-30 — Candidate with active reply data and nickname registration built

The candidate workflow completed after the active reply-data embedding, corrected manual-collection reply and provisional nickname-registration handler were added.

- Workflow run: `52603572396` — success.
- Commit: `6575f7690769fe6fa8e7841c7074b9abbb8b8c58`.
- Artifact: `legendary-barbosa-139-match-replay-candidate`, artifact ID `18179643312`, 719,290,339-byte ZIP.
- Artifact digest: `sha256:30350676bff253ea7fd8b8add76c4ad5b89e01977e5c8bcd89e9535ab533578f`.
- The workflow passed syntax/protocol tests, regenerated the active-branch replies module, embedded and verified the updated modules, aligned/signed the APK and uploaded the candidate.
- Package remains `com.tech.barbosa`, version `1.39.0`, min SDK 15, target SDK 28, ABIs `armeabi`, `armeabi-v7a`, `x86`.

This is still a CI candidate. No installation or gameplay validation has been performed. Later changes to the Frida probe and metadata extractors do not change this APK; any server/client patch after this commit requires another candidate build.

## 2026-12-30 — Exact 1.39 graphics gates and mode-selection entry points

The expanded exact 1.39 metadata search identified concrete settings gates:

- `GameSettingData_HasHighFPSSetting` at `0x0126F268`.
- `GameSettingData_GetHighFPSSetting` at `0x0126F328`.
- `GameSettingData_SetHighFPSSetting` at `0x01270D98`.
- `GameSettingData_IsHighFramerate` at `0x0126F0AC`.
- `GameSettingData_ShowShadowOption` at `0x0126F4EC`.
- `GameSettingData_GetShadowSetting` at `0x01270E74`.
- `GameSettingData_IsHDGraphics` at `0x0126F648`.
- `GameSettingData_SetQuality` at `0x0126E884`, `GetQuality` at `0x0126EA30`, `GetGraphicQuality` at `0x0126EE40`.
- `GameFacade_SetFrameRate` at `0x015FA1AC`.

These are the right places to distinguish UI visibility from actual graphics capability. The next change should expose the high-FPS/shadow controls without falsely claiming that a device can render at an unsupported frame rate or shadow quality. Enum layouts for `EHighFPS`, `EShowShadow` and the quality enums are being extracted.

The exact lobby mode-selection path also exists in the 1.39 client:

- `UILobbyNewController_IsSelectedSpeedMode` at `0x00C53B3C`.
- `UILobbyNewController_CheckMapMode` at `0x00C52870`.
- `UILobbyNewController_OnMapModeSelected` at `0x00C54354`.
- `UIModelMapOpeningInfo_IsGameModeOpening` at `0x00F7BCA8`.
- `UIModelGroup_RequestCreateGroup` at `0x010FCDF8`, carrying map ID, ranked flag, game-mode ID, group-mode enum, difficulty and match-mode ID.
- Button handlers include `OnBtnEnterGamePVEClick` (`0x00C55AC8`) and `OnBtnEnterGameCSClick` (`0x00C564BC`), plus other mode-specific buttons.

The Frida probe now logs the high-FPS/shadow gates and selected enum values, speed-mode selection, map-mode availability, PVE/CS button clicks and the numeric `RequestCreateGroup` selection. This should show whether the wrong mode is being selected by default, whether intended modes are marked closed, or whether the UI hides them after map-opening checks. No device return values have been collected yet.


## 2026-12-30 — Profile-response schema correction and avatar unlock path

The expanded type-layout pass identifies the exact `LoginGetProfile` response model:

- `LoginProfileRes` contains `profile_res` (`CSGetProfileListRes`), `skill_res` (`CSGetSkillListRes`) and `pet_info` (`PetInfo`).
- `CSGetProfileListRes` contains repeated `AvatarProfile` records.
- `AvatarProfile` contains `avatar_id`, `unlocked_level`, `skin_color`, `clothes` (uint array), `equiped_skills`, `is_selected` and `pve_primary_weapon`.

Correction to the earlier response comparison: the 40-byte static `LoginGetProfile` response is sparse, but its nested structure is plausibly a minimal `LoginProfileRes` with one `AvatarProfile`; it is not proven to be an incompatible schema. The 241-byte HAR response contains a much richer profile/skill/pet snapshot. Do not rewrite a nested field 3 as nickname: inside `AvatarProfile`, field 3 is `skin_color`. The main nickname rewrite remains on `LoginRes.nickname` in `GetLoginData` field 4.

The exact client also exposes:
- `UIModelAvatarProfile_ChangeSelectedAvatar` at `0x0118B20C`.
- `UIModelAvatarProfile_RequestUnlockProfile` at `0x0118C4A0`, taking avatar ID and currency type.
- `UIModelAvatarProfile_RequestUseUpgradeCard` at `0x0118C778`.
- `UIModelAvatarProfile_RequestUnLockSkillSlot` at `0x0118D370).

The Frida probe now logs those avatar-profile mutations, response callback outcomes, and (during the profile response window) avatar IDs, equipped-clothes array counts and selected-state booleans. It does not log clothing IDs, nicknames or credentials. This should help distinguish an incomplete profile snapshot from a missing unlock/equip mutation path.

The exact `LoginProfileRes`, `CSGetProfileListRes`, `AvatarProfile` and graphics-setting type-layout extraction completed successfully in workflow run `52603694041`. No runtime profile or clothing state has been device-verified.


## 2026-12-30 — Login profile response schema and latest candidate build

### LoginGetProfile is now mapped one level deeper

The exact 1.39 metadata confirms `LoginProfileRes` contains three nested members:

1. `profile_res` → `CSGetProfileListRes`
2. `skill_res` → `CSGetSkillListRes`
3. `pet_info` → `PetInfo`

`CSGetProfileListRes` contains a repeated `AvatarProfile` list. The HAR-only recursive schema report found five repeated profile records in the captured profile list, with nested message lengths 25, 42, 42, 44 and 46 bytes. The sibling skill response is a 15-byte nested message with two fields (field 1 varint, field 2 length-delimited 8-byte value); pet info is a 10-byte nested message with varint fields 1, 3 and 5.

The active static `GET /LoginGetProfile` reply is 40 bytes:
- Top-level field 1: 29-byte profile-list message containing one profile record (27 bytes).
- Top-level field 2: 5-byte skill message with one varint.
- Top-level field 3: empty pet-info message.

This means the static reply has the same three-member outer `LoginProfileRes` shape but only a one-profile/minimal skill/pet payload compared with the five-profile HAR snapshot. It is not safe to copy the HAR response wholesale because the contained profile data is account-specific. The next extraction adds `CSGetSkillListRes`, `PetInfo` and `AvatarSkillSlot` to resolve their exact member names and build a local profile response from valid 1.39 schema elements.

The recursive HAR analyzer deliberately emits only field numbers, wire types and lengths, not profile values or account identifiers. Some packed numeric/string byte fields can accidentally parse as nested protobuf candidates; those candidate sub-shapes are not treated as proof of nested message types without matching metadata.

### Latest candidate is now built

The newer incremental candidate from commit `6575f7690769fe6fa8e7841c7074b9abbb8b8c58` completed successfully:

- Workflow `52603572396`: success.
- Artifact `legendary-barbosa-139-match-replay-candidate`, ID `18179643312`.
- APK SHA-256: `71ca63b2f9f7d0751551be4071572f18c3c90f11ee9a7f2cde994dd01777ca14`.
- Package `com.tech.barbosa`, version `1.39.0`, versionCode `2019081302`.
- Minimum SDK 15, target SDK 28; ABIs `armeabi`, `armeabi-v7a`, `x86`.
- Candidate build, incremental patch, signing, manifest checks and artifact upload all succeeded.

This candidate includes the newer app-private profile-storage adjustment. It is still only a CI-built diagnostic candidate: no physical-device install or runtime test has been performed. The latest subsequent changes are research/probe/type-layout work, not changes to the embedded server runtime. The protocol regression suite passed on the latest code commit `2fff49c7d2b3d78594603fc86dbe8df668cfb891` (workflow `52604373910`). The expanded type-layout extraction for the nested skill/pet/profile-slot types is still running (workflow `52604373948`).

### Install decision

There is now a signed candidate artifact available, but it is not yet the recommended user test build. The first-time registration route and request field numbers remain unconfirmed; 8012/6674 discovery services remain unimplemented; and the offline customization gate is unresolved. Do not call this a guest-login/cosmetics/match-ready build. First complete the targeted profile extraction and confirm the registration command path, then decide whether a narrowly scoped device test is worth doing to collect the safe Frida trace.


## 2026-12-30 — Nested profile models fully identified

The expanded exact 1.39 type-layout artifact (workflow `52604373948`, artifact `18181210331`) now confirms the full model names and member types behind `LoginProfileRes`:

- `LoginProfileRes`: `profile_res`, `skill_res`, `pet_info`.
- `CSGetProfileListRes`: `List<AvatarProfile> profiles`.
- `AvatarProfile`: `avatar_id`, `unlocked_level`, `skin_color`, `clothes[]`, `equiped_skills`, `is_selected`, `pve_primary_weapon`.
- `AvatarSkillSlot`: `slot_id`, `skill_id`.
- `CSGetSkillListRes`: `account_id`, `skills[]`.
- `PetInfo`: `id`, `name`, `level`, `exp`, `is_selected`, `skin_id`, `actions[]`, `skills`.

This resolves the nested CLR/protobuf message types that were previously only inferred from the three nested HAR payloads. The exact numeric `ProtoMember` tag for every AvatarProfile/PetInfo property still needs to be mapped before building a response encoder; Il2CppInspector's generated `types.cs` shows the `[ProtoMember]` attributes but omits their constructor arguments. Do not assume property declaration order equals wire-field number.

The active static profile response already has a valid outer `LoginProfileRes` structure and one profile record, while the retained HAR snapshot has five profile records. The next implementation should create a locally seeded/default profile list and mutable selected cosmetics, not clone the five account-specific records from the HAR. The account ID in `CSGetSkillListRes` must also be handled carefully; do not copy a HAR account identifier into a local guest profile.

Validation:
- Expanded profile-type extraction workflow `52604373948`: success.
- Latest protocol/regression workflow at commit `2fff49c7d2b3d78594603fc86dbe8df668cfb891`, run `52604373910`: success.
- Latest signed candidate remains artifact `18179643312` from run `52603572396`; it has not been installed or device-tested.


## 2026-12-30 — Gacha transport correction and route coverage

The exact metadata callback signatures clarify the gacha transport:

- `UIModelGacha_Purchase` at `0x010EDC08` has callback `UIModelGacha_Purchase_c_AnonStorey3___m__0(HttpErrorCode, Object)`.
- `UIModelGacha_ExchangeGachaExtraReward` at `0x010ED908` has callback `UIModelGacha_ExchangeGachaExtraReward_c_AnonStorey2___m__0(HttpErrorCode, Object)`.
- `UIModelGacha_RequestDoGachaSpecialExchange` at `0x010ECBCC` also has an `HttpErrorCode, Object` callback.
- `UIModelGacha_RequestGachaInfoRes` and `RequestGachaDescRes` are HTTP-response handlers.

Therefore the main UI gacha purchase/special-exchange flow is HTTP-backed. The existence of `CSLotteryReq/CSLotteryRes` protobuf classes does not prove that `UIModelGacha_Purchase` sends those TCP messages; do not conflate the two paths. The runtime `HttpManager.RequestPost` probe is now the way to confirm exact command strings and request/response data types.

The active reply table has:
- `GET /GetGachaInfo` — 50-byte static response, five repeated GachaInfo records.
- `GET /GetGachaDesc` — 1,506-byte static prize/description response.
- `POST /GetGachaSpecialExchangeDesc` — 1,088-byte response.
- `POST /PurchaseGacha` — 32-byte static response.
- `POST /ExchangeGachaExtraReward` — 15-byte response.

The retained HAR's `GET /GetGachaInfo` response is 60 bytes with five repeated records. Its nested records include field 5 (`not_got_num`) and one record also includes field 8 (`first_draw_reward_num`); the static 50-byte table omits those fields. The 1.39 `GachaInfo` type defines `chest_id`, `lottery_count_weekly`, `exchanged_reward_list`, `next_free_time`, `not_got_num`, one-/ten-draw purchase limits and `first_draw_reward_num`. The static response is a sparse but parseable snapshot, not proof that free-draw timers, purchase limits or results update dynamically.

The Frida probe now records the gacha purchase and exchange arguments, callback error/result presence, result-cache lookup and HTTP command string, without logging request bodies or tokens. The type-layout extractor now includes GachaResultInfo, GachaShowItem, ExchangedAward and special-exchange message models. Incubator/turntable rendering and actual prize-result persistence remain unverified.


## 2026-12-30 — Incubator/turntable path identified in the 1.39 client

The exact client metadata contains a dedicated `UIGachaTurntableContent` implementation. Its methods include:

- `OnHatchingDoorClick` at `0x00C32D88`.
- `OnRareProbabilityClick` at `0x00C32FA0` and `ShowRareProbabilityTips` at `0x00C330A8`.
- `OnSingleBuy` / `OnMultiBuy` at `0x00C30CE0` / `0x00C30F08`.
- `OnPurchaseResult` at `0x00C31130`.
- `ShowDrawResult` at `0x00C315F8`, `Circle(GachaResultInfo)` at `0x00C31340`, and `ShowResultView` at `0x00C32C54`.

The parent `UIGachaController` maps chest IDs to tabs (`ChestID2TabIdx`, `TabIdx2ChestID`), selects tabs (`OnGachaTabClick`) and chooses the content implementation through `GetGachaContent(ELottery.Type)`. This is strong evidence that the incubator/turntable is a first-class local UI flow, not an entirely absent feature.

The Frida probe now logs chest-ID/tab mapping, lottery type, incubator hatching-door clicks, one-/ten-draw button actions, purchase success, draw-result display, turntable result data presence and rare-probability UI. The type-layout workflow also includes `ClientChestType`, `ELottery.Type`, `GachaResultInfo`, `GachaShowItem`, `ExtraRewardDesc` and related special-exchange messages.

Still unknown: which captured `GachaDesc.chest_type` maps to the incubator, whether its tab is hidden by opening/config data, and whether the static `GetGachaDesc`/purchase replies return compatible current prize data. The next trace should correlate the selected chest ID with the HTTP command and purchase result. No actual spin or incubator animation has been device-tested.


## 2026-12-30 — Static gacha catalog identifies a likely turntable chest

A safe structural analyzer now summarizes the active `replies.json` gacha catalog without emitting reward item IDs or account values. It found five `GetGachaDesc` entries:

| Chest ID | ClientChestType.priority | ClientChestType.type (field 45) | Prize records | Extra reward records |
|---:|---:|---:|---:|---:|
| 88 | 3 | default 0 | 16 | 5 |
| 89 | 2 | default 0 | 18 | 5 |
| 87 | 1 | default 0 | 18 | 5 |
| 9 | 4 | 1 | 12 | 0 |
| 86 | 5 | default 0 | 15 | 0 |

The important schema detail: `GachaDesc.chest_type` is a nested `ClientChestType` message, not a scalar enum. In that message, field 45 is `ELottery.Type type` and field 46 is `forge_tab_id`. Chest ID 9 is the only catalog entry with explicit field 45 value 1 and field 46 value 3. This makes chest 9 / lottery type 1 a strong candidate for the special turntable/incubator content, but the exact enum-name mapping is still pending. The client has a dedicated `UIGachaTurntableContent` implementation with an `OnHatchingDoorClick` handler, and `UIGachaController.GetGachaContent(ELottery.Type)` chooses the content implementation.

The same catalog has five `GetGachaInfo` status records for chest IDs 88, 89, 87, 9 and 86. The static records include fields 1, 6 and 7; the HAR capture additionally contains field 5 (`not_got_num`) and field 8 (`first_draw_reward_num`) in some records. The client `GachaInfo` model confirms these are real state fields, so the static reply is sparse and does not demonstrate dynamic free-draw/purchase state.

The `GetGachaSpecialExchangeDesc` static response contains six repeated records, consistent with a separate exchange/prize catalogue. No reward item IDs were copied into the report. The next validation is to observe `ChestID2TabIdx`, `GetGachaContent`, selected tab and HTTP purchase command on device to confirm whether chest 9 is the incubator and whether the turntable content is actually selected.


## 2026-12-30 — Mode visibility depends on a separate opening-info model

The exact 1.39 metadata/type layouts show that the lobby does not simply display every hard-coded mode:

- `GameOpeningInfoRes` contains `opening_info_list`, `timezone_offset_secs` and `game_mode_name_list`.
- `MapModeData` contains `match_mode`, `game_mode`, `map_mode`, `info_id`, background sprite, new/auto-match flags, `config_id`, level visual style, difficulty list and sort ID.
- `MapOpeningInfo` contains map config, start/end times, weekdays, rank/count limits, match mode, unique info ID, permanent/new/auto-match flags, player counts and difficulty list.
- `UIModelMapOpeningInfo.RequestMapOpeningInfo` at `0x00F7A3D0` requests this data; `UpdateMapOpeningInfo(GameOpeningInfoRes)` at `0x00F7A620` consumes it.
- Availability is then checked by `IsMapOpening(map_id, game_mode, match_mode)`, `IsGameModeOpening(game_mode)`, `IsMapLimitedOpen(MapModeData)` and `IsMapDataAvailable(retry)`. `GetMapModeData(match_mode, game_mode, map_mode)` resolves the selected mode.

This is a likely gate for BR/CS/PvE menu visibility. The active static HTTP reply table has no obvious map-opening response route, so the actual request command/path and transport need to be observed before adding a synthetic opening schedule. The runtime probe now logs the request, response-object presence, map-mode/opening list counts, per-mode availability results, PVE config/difficulty lookups and the exact selected matchmaking IDs.

Separately, `GameModeSettingManager.GetModeSetting(map_id, mode_id, isWaitingRoom)` at `0x015FC360` loads local per-mode gameplay rules (inventory, ammo, vehicles, HP, etc.) from resource configuration. The probe now records the requested map/mode and whether a local settings object is returned. This is distinct from the server-fed opening schedule and should not be conflated with mode visibility.

No mode-opening response or UI visibility has been device-verified yet.


The mode-opening probe was extended to dump bounded, value-safe list summaries from the actual runtime objects: up to 32 `MapModeData` tuples (`match_mode/game_mode/map_mode/config_id/sort_id`) and `MapOpeningInfo` records (`MatchMode/InfoUniqueID/limits/permanent/auto-match/sort`). It also records the selected/default map tuple and the resolved PVE config tuple. This should identify the exact three mode records to include in a local opening-info response without guessing their identifiers.


The first enum extraction confirms `EHighFPS.On = 0`, `EHighFPS.Off = 1`, and `EShowShadow.On = 0`, `EShowShadow.Off = 1`. These are setting values, not proof that the options are currently visible or that the device can sustain a requested frame rate. The probe records both the visibility-gate return values and the selected setting values before any patch is attempted.


The exact opening-message model is now available too. `GameOpeningInfoDesc` carries `map_id`, localized name/language, start/end times, tips, rank/count limits, `enable`, `game_mode`, `match_mode`, new flag, config time window, player-count limit, visual style, difficulty, PVE force-matchmaking flag, weekday and sort ID. `GameOpeningInfoRes` wraps the repeated description list, timezone offset and localized game-mode-name list.

The local `MapConfigData` table contains `ConfigID`, `MapID`, `ModeID` and the map/waiting-room/resource identifiers. It exposes `MakeConfigID(map_id, mode_id)`, `GetMapIDFromConfigID(configID)` and `GetModeIDFromConfigID(configID)`. The Frida probe now logs these mapping inputs/outputs and the `GameOpeningInfoDesc` map/game/match IDs, enable flag, PVE force-matchmaking flag and sort ID while the opening response is processed. This will resolve whether the response's `map_id` is a map ID or a packed local config ID before any local response is synthesized.


### Incubator mapping confirmed from the exact enum

The extracted nested `ELottery.Type` enum resolves the earlier uncertainty:

- `Type_NORMAL = 0`
- `Type_TURNTABLE = 1`
- `Type_ULTRAMATE = 2`
- `Type_LEGENDARY = 3`

The `ClientChestType.type` property is field 45. The catalog's chest ID **9** has field 45 = 1 and `forge_tab_id = 3`, so chest ID 9 is definitively the `Type_TURNTABLE` entry. This matches the dedicated `UIGachaTurntableContent` UI, including `OnHatchingDoorClick`; this is the 1.39 incubator/turntable path. The catalog includes 12 prize records for chest 9 and a separate special-exchange description service.

This confirms that the original incubator content exists in the captured static catalog and the client. It does not yet prove that the local server returns the right purchase result, that spins choose a random valid prize, or that rewards persist in the player's inventory.


## 2026-12-30 — Map-opening mode schedule is a lobby TCP notification, not HTTP

A deeper exact-metadata check corrected the earlier transport uncertainty:

- `LobbyServiceConnectionHandler.OnMsgGameOpeningInfoNtf` is at `0x01CF90C8`.
- It deserializes `GameOpeningInfoRes` through `TCPClientMessageUtil.UnSerialize<GameOpeningInfoRes>` at `0x00BBEAB0`.
- `GameOpeningInfoReq` exists and contains `region` and `language` fields (constructor `0x025B30B8`; setters `0x025B319C` and `0x025B31A4`).
- The model still exposes `UIModelMapOpeningInfo.RequestMapOpeningInfo` and `UpdateMapOpeningInfo(GameOpeningInfoRes)`, but the actual server-fed opening schedule arrives through the lobby TCP notification handler. It is not an HTTP `/GetMapOpeningInfo` route.

This means the earlier note that no HTTP route was found is not the actionable blocker: the local lobby TCP service/replay must deliver a valid `GameOpeningInfoRes` notification, with the correct message ID/framing. The exact command ID and whether the retained lobby captures already contain this notification remain unresolved. The new Frida probe records `GameOpeningInfoReq` construction, region/language string lengths, `NetworkClient.Send` message IDs shortly after `RequestMapOpeningInfo`, and the incoming notification's result code/data length. Existing bounded mode-list probes then record the actual BR/CS/PvE mode tuples without exposing account data.

Next: inspect the retained TCP lobby PCAP/replay streams for this notification and map the handler's command ID; if absent, derive the exact request/notification framing before adding a local synthetic response. Do not synthesize a map-opening payload from guessed mode IDs.

## 2026-12-30 — Incubator catalog and prize tiers

The latest safe gacha catalog analyzer now reports prize categories and reward-tier counts without printing reward item IDs:

- Chest 88: normal, 16 prize records, 5 extra-reward records; all 16 are `item_type=1`, two have `reward_level=3`.
- Chest 89: normal, 18 prize records, 5 extra-reward records; all 18 are `item_type=1`, one has `reward_level=3`.
- Chest 87: normal, 18 prize records, 5 extra-reward records; all 18 are `item_type=1`, one has `reward_level=3`.
- Chest 9: `Type_TURNTABLE`, 12 prize records, no extra-reward records; all 12 are `item_type=1`, with `turntable_props_type` values 1 and 2 represented once each.
- Chest 86: normal, 15 prize records, no extra-reward records; all 15 are `item_type=1`, one has `reward_level=3`.

This confirms chest 9 is the incubator/turntable catalogue entry and that its 12 rewards use turntable-specific property categories. It does not yet prove the purchase result returns a valid 12-slot turntable result or that those rewards are added to the persistent backpack. The static `PurchaseGacha` response remains a single captured response, not a random prize generator.

The exact `ELottery` enum also defines draw type, pool type, coin type, weight type, consume type, extra-reward state, lottery content type, rare type and limit-purchase type. The latest analyzer workflow `52609021120` completed successfully and produced artifact `18181347361`.

## 2026-12-30 — Runtime protobuf tag mapping and gacha response telemetry

Static disassembly of the generated `ProtoMemberAttribute_CustomAttributesCacheGenerator` stubs did not expose the numeric field tags; that experimental workflow step and helper were removed. The exact `ValueMember` layout gives a better runtime route:

- `ValueMember.fieldNumber` offset `0x08`.
- `ValueMember.parentType` offset `0x14`.
- `ValueMember.SetName(string)` at `0x015242F8`.
- `ValueMember.get_FieldNumber()` at `0x0151D84C`.
- `MonoType.get_FullName()` at `0x01A32E00`.

The Frida probe now correlates the actual runtime property name with its field number and parent type while protobuf-net builds its model. It filters to the relevant registration, profile, inventory, gacha and reward properties; it does not log account IDs, tokens, nicknames or reward item IDs. This should resolve the exact field tags for `PlatformRegisterReq`, `AvatarProfile`, `PetInfo`, `ClientChestType`, `GachaShowItem` and `CSLotteryRes` when the relevant serializers are initialized on-device. This probe is not yet device-tested.

The probe also records only list counts and result flags from `CSGetGachaInfoRes`/`CSLotteryRes`, plus `ClientChestType.get_chest_id`, `get_type` and `get_forge_tab_id`. The UI's direct high-frame visibility gate `GameSettingData.ShowHighFrameOption` at `0x0126F3F8` is now instrumented alongside `HasHighFPSSetting`, `ShowShadowOption`, the setting getters/setter and actual frame-rate calls. No settings gates have been patched yet.

### Current validation boundary

- The latest gacha catalog analyzer succeeded (run `52609021120`).
- Protocol tests passed on commit `642f33e37832c6b7ded5bcb49fbd51d9412a6d8e` (run `52608643735`) and earlier commits; the latest probe commit's protocol run `52609019032` was still running at this note.
- No candidate has been physically installed. The signed candidate artifact `18179643312` is still a CI artifact only; no guest login, menu modes, incubator spin, billboard display, player spawn or match flow is device-verified.


The runtime probe also contains a protobuf-net metadata observer: it correlates `MonoType.get_FullName` with `ValueMember.SetName` and records only `type/property/tag` triples for an allowlist of relevant fields. The allowlist now covers guest registration, LoginRes/profile, backpack/inventory, GachaInfo/GachaDesc/GachaShowItem/ExchangedAward and GameOpeningInfoRes/GameOpeningInfoDesc. The generic `HttpManager.RequestPost<T>` hook records command name and request/response serializer-type flags. No serialized values, request bodies, tokens or player names are captured. This runtime evidence should settle field-tag and route questions that static type layouts alone cannot.


The expanded catalog report further shows that chest 9 has 12 `GachaShowItem` records, all with `item_type = 1`; two records carry explicit `turntable_props_type` values (1 and 2), while the rest default to 0. The captured `is_show` field is absent/false for the catalog entries, so it should not be treated as a reliable visibility flag without observing the UI. The six special-exchange records are separate from the 12 turntable prize entries.

The static `POST /PurchaseGacha` reply is 32 bytes: one nested six-field `ExchangedAward` record plus top-level fields 4, 6, 7 and 8. This is enough to identify a fixed award-result shape, but not yet enough to name the top-level counters confidently. The current reply is captured/static, so repeated draws would not produce genuine random rewards or update backpack inventory. The dynamic draw implementation remains pending request/response type confirmation from the runtime `RequestPost<T>` and protobuf-tag hooks.


The `GameModeSettingManager.GetModeSetting` return-object trace now summarizes the actual local rule fields for each requested map/mode: player/vehicle HP, inventory enabled, in-game quit, unlimited ammo, unlimited bag capacity, big-head flag and score-to-win. This can distinguish a mode whose menu is visible from one whose local gameplay configuration is missing or inappropriate.


## 2026-12-30 — Backpack and loadout state audit

The static `POST /GetBackpack` response is 43,251 bytes and contains the expected top-level `wallet`, `selected_items` and repeated `items` fields. Structural analysis found:

- 1,773 inventory `Item` records.
- `SelectedItems` includes avatar ID, skin colour, four equipped clothes IDs, banner, head picture, slots and PVE primary weapon skin.
- The captured `SelectedItems.loadouts` list is absent/empty; the captured emotes, shows and ranking-card fields are also absent.
- Each inventory item in this capture carries status field 7; item type/subtype are omitted and therefore must be derived from the local item catalog. No item IDs, quantities or wallet balances were emitted by the analyzer.
- Wallet submessage contains two fields; their values were intentionally not reported.

The exact request model `CSChooseLoadoutReq` contains `loadouts: uint[]` and `group_id: ulong` (not the old/new/bool fields suggested by the UI method signature alone). `CSGetSelectedItemsRes` wraps a `SelectedItems` object. The 69-byte static `GET /ChooseLoadout` response has one nested field and is consistent with a selected-items response, but its nested structure is being checked separately. The 29-byte `POST /SelectProfile` response is similarly a one-field wrapper.

The current static backpack snapshot therefore provides a large inventory but not a complete loadout/emote/collection state. A real offline implementation needs to persist the chosen clothes, loadout array, banner/head picture, slots, emotes, shows, PVE weapon skin and ranking cards, then rewrite `GetBackpack` and mutation responses from that state. The runtime protobuf-tag and HTTP-command hooks now cover `CSChooseLoadoutReq`, `SelectedItems`, `Item`, and collection mutations; no dynamic inventory mutation is claimed yet.


## 2026-12-30 — GameOpeningInfoRes already exists in the bundled lobby TCP replay

The privacy-safe inventory of the bundled `tcp_conv.b64` replay found a server notification that matches the exact 1.39 `GameOpeningInfoRes` model:

- Captured server frame: TCP command 3, region 0, body length 613 bytes.
- The outer protobuf envelope has fields 1, 2, 4 and 5; field 5 is a 601-byte nested payload.
- That nested payload has the expected `GameOpeningInfoRes` shape: field 1 opening-info list (516 bytes), field 2 timezone offset, field 3 mode-name list (69 bytes).
- The opening-info list contains six repeated records; the mode-name list contains three repeated `GameModeNameDesc` records.
- The same conversation also contains a second 613-byte copy and a separate 772-byte notification whose exact message type is not yet mapped.

This is an important correction: the captured lobby TCP replay already contains the opening schedule data. We do not need to invent a new map-opening response. The current `tcp_conn` handler replays `CONV` entries in order for successive client TCP events. The conversation's third entry contains this notification and is sent after the third incoming main-TCP event, following the first two captured requests. If the client sends the same request sequence, the existing replay should deliver the schedule.

The new runtime probe now correlates `UIModelMapOpeningInfo.RequestMapOpeningInfo`, `GameOpeningInfoReq` construction and `NetworkClient.Send` message IDs, and observes `OnMsgGameOpeningInfoNtf`. The immediate question is now whether the current client reaches the third replay entry and accepts the notification, or whether request ordering/region/language differs from the capture. The exact envelope field-1 value is being added to the inventory report as a candidate message discriminator; it is not yet named as a confirmed command ID.

The TCP replay inventory was also made safer: it now omits protobuf scalar values and opaque frame prefixes, retaining only field/wire/length structure and hashes. The latest run `52610079001` succeeded with artifact `18182217005`; a follow-up run is queued to include the outer field-1 discriminator.


The nested reply comparison resolves the two mutation response shapes:

- `GET /ChooseLoadout` is a one-field wrapper whose field 1 contains a `SelectedItems` message (fields 1, 2, 3, 5, 6, 7 and 10 in the captured response). This matches `CSGetSelectedItemsRes.items`; it is not merely a boolean success reply.
- `POST /SelectProfile` is a one-field wrapper whose field 1 contains an `AvatarProfile` message (fields 1, 3, 4 and 6 in the capture), matching avatar ID, skin colour, clothes and selected state.

The captured `SelectedItems` has 15 slots and four clothes entries, but no loadout list, emotes, shows or ranking cards. A future stateful `ChooseLoadout` handler therefore needs to return the updated `SelectedItems` wrapper, and a stateful `SelectProfile` handler needs to return the selected `AvatarProfile` wrapper. Static replies cannot reflect the user's latest choices.


## Backpack / loadout structure diagnostics — 2026-12-30

A CI-only structural inventory of the retained 1.39 `GET /GetBackpack` response was added and run. The 43,251-byte payload contains top-level fields 1 (wallet), 2 (selected items) and 3 (inventory records), with 1,773 inventory records. The selected-items message contains fields 1, 2, 3, 5, 6, 7 and 10; field 3 decodes as four packed clothing IDs and field 7 as 15 packed slot values. The wallet submessage has fields 1 and 2. No values or account identifiers are emitted by the report.

The first diagnostic version incorrectly assumed inventory item type/subtype were fields 8/9 and loadout records were repeated field 4. The CI output showed those assumptions were wrong: each inventory record has varint fields 1, 2 (missing from one record), 4, 5 (missing from one record), and 7; field 7 is present once in all 1,773 records. The expanded structural report now aggregates wire types and child-field shapes without exposing item IDs or balances. It is not yet enough to label fields 4/5 or selected fields 5/6/10 semantically. Do not implement item mutations from guessed field meanings.

The expanded analyzer is `tools/analyze_139_backpack_state.py`, commit `4d4218933706bfed56105deced2b218668f062a6`; its workflow `Analyze 1.39 backpack and loadout state` run `52610873919` completed successfully. It confirms the observed structure and keeps item IDs, quantities, balances, nicknames, account IDs and tokens out of its output. This is static captured-response analysis only, not proof that any inventory action is functional or persistent.

The exact 1.39 metadata extractor already includes `CSGetBackpackRes`, `BackPackBaseInfo`, `BackPackData`, `InventoryItemInfo`, `LoadoutInfo`, `SelectedItems`, `AccountWallet`, `CSChooseLoadoutReq/Res`, `CSGetSelectedItemsRes` and `CSChangeClothesReq/Res` in its target set. Next, compare those exact type declarations with the observed field shapes and obtain verified protobuf-net field tags before assigning semantic names or writing a local stateful response encoder.

### Mode-opening and protocol investigation correction

The latest static metadata finding is that mode visibility is driven by lobby TCP `GameOpeningInfoRes` notification handling at `LobbyServiceConnectionHandler.OnMsgGameOpeningInfoNtf` (`0x01CF90C8`), not a known HTTP endpoint. The Frida probe currently hooks the notification handler and request/update methods, but the TCP command ID/framing and actual response delivery still need capture/runtime correlation. Do not continue searching only the HTTP reply table for this response.


## 2026-12-30 — Durable local profile state foundation added

The embedded docs/server/srv_139.py profile persistence was expanded from a two-field {nickname, avatar_id} record into a versioned local profile document:

- schema_version, nickname and avatar ID;
- profile identity selections (banner/head picture/profile selection);
- equipment (four clothes slots, pet and pet skin, weapon skins, loadouts and PVE primary weapon);
- inventory (owned-item collection and currency balances);
- progression (gacha draw state, pass state and collections);
- preferences (high-FPS and shadow settings).

The store has a legacy migration path for the existing nickname/avatar JSON, atomic temp-file replacement, and section-level updates that preserve unrelated saved sections. The identity-save path now merges nickname/avatar into existing state instead of overwriting future equipment/inventory/progression. No HAR account values or captured item IDs are seeded into the new default state.

Regression coverage was added to tools/test_srv139_aux_tcp.py for schema creation, legacy migration, section persistence/reload, and ensuring a later identity update does not wipe equipment or currency state.

IMPORTANT BOUNDARY: this is the durable storage foundation only. The client protocol handlers are not yet mapped to all these fields; guest registration route/field tags remain runtime-trace pending, and no menu action currently proves that clothes, pets, weapons, banners, Royale draws, pass claims or currencies mutate this store. Do not claim full persistence or ask for a full feature acceptance test yet. The existing registration request parser's field assumptions remain provisional until runtime protobuf-tag evidence is obtained.

Source commits made during this work: 582d09ee235aab129d9858b9522b6d41956ba729 (profile schema/store) and a43b616a7355f62df50467e8ed5c156b9bb1a2f8 / d11bb71e1492cb939fa45eb0540e6aba0e2073aa (regression coverage). Automated GitHub Actions status for these exact commits was not available through the connector at the time of this note; treat the tests as added, not yet verified passing.

Next: obtain a successful run of the active incremental candidate workflow, then map the exact registration/profile/loadout/gacha request and response fields before wiring any mutation handler to this store. Also inspect the embedded app's Python runtime version and Chaquopy storage permissions on-device before relying on the private path.


## 2026-12-30 — Local progression storage scaffold and regression repair

The current srv_139.py now has a normalized per-install JSON state model with schema version 1 and these sections: identity (nickname, avatar_id), profile (selected_profile_id, banner, head picture), equipment (clothes, pet and pet skin, weapon skins, loadouts, PVE primary weapon), inventory (owned-item list and currencies), progression (gacha draws, pass, collections), and preferences (high-FPS/shadows). Writes use a temporary file plus os.replace, and the path preference is the Chaquopy private app directory (ANDROID_PRIVATE) before app-specific fallback paths. Legacy nickname/avatar-only JSON is normalized into the expanded schema.

update_local_profile_state can merge one of the local sections, and save_local_profile preserves existing equipment/inventory/progression when the identity is updated. This is a persistence foundation, **not yet end-to-end game persistence**: the live HTTP handler still serves captured/static /GetBackpack, /ChooseLoadout and /SelectProfile replies, and no verified request route currently mutates the new equipment/inventory/progression sections. Do not claim clothes, pets, banners, Royale rewards, currencies or pass claims are usable or saved in-game until their exact request schemas are mapped, state mutations are connected to the handlers, and restart behavior is device-tested. The local JSON file is an atomic durable-storage implementation; SQLite is not currently used.

A new regression assertion checks that changing the nickname/avatar after storing equipment and inventory does not reset pet skin or currencies. Its first CI run exposed malformed try/finally indentation in the test file (run 52611294153, failed during py_compile, before tests ran). The test structure was corrected in commit b2a420391fda55234b106b3d04421a1abff5d8b7; protocol workflow 52611468378 then completed successfully, including Python compilation, Frida syntax check and regression tests. Incremental APK build run 52611468250 was still in progress at the time of this note; it is a candidate build only, not device validation.


## 2026-12-30 — CI caught and isolated profile-test syntax regression

The first profile-state commits correctly reached the active workflows, but CI failed before running tests: the first profile persistence test's temporary-path cleanup finally block was missing in the tested commit. The failing line was the next test definition at tools/test_srv139_aux_tcp.py:184; this was a test-harness syntax issue, not a runtime server failure.

The current active branch copy of tools/test_srv139_aux_tcp.py now includes the missing finally cleanup in that first test, and the subsequent state/migration tests each have their own cleanup. This correction must be confirmed by a fresh protocol-test run before treating the profile-state regression suite as passing. The candidate build was blocked at its syntax/regression step and did not produce a new APK from the profile-state changes.

Relevant failed runs:
- 52611194684 (incremental candidate, run 107): failed at syntax/regression step.
- 52611235687 (protocol tests, run 265): failed compiling tools/test_srv139_aux_tcp.py.
- 52611294153 (protocol tests, run 266): same syntax failure.
- 52611380356 (protocol tests, run 267): same syntax failure.
- 52611407104 (protocol tests, run 268): same syntax failure in commit f77db890; the active branch copy subsequently showed the cleanup block restored, so trigger/check a new run against the actual latest branch head.

Do not mark profile-state tests passed until the new run reaches and passes the "Run protocol regression tests" step. Do not claim a new APK candidate exists from this work.


## 2026-12-30 — Profile persistence regression suite now passes in CI

The missing cleanup issue was corrected in the active branch test file. Fresh CI confirms:

- Protocol workflow run 52611723228 (run 273, commit af17d09df61999b09f74c6ea58f35c5467b14fa8): all compile, Frida syntax and protocol regression steps passed.
- Run 52611837852 (run 274, commit cf4c43fa6b3506942c5c963a831ec514f3c1429c): protocol regression workflow passed after adding recursive nested-map merging.
- Run 52611863727 (run 275, commit c66a7e51851771989d6d1347a540607387872e1c): latest protocol regression workflow passed, including the nested currency update regression.

The state update helper now deep-merges nested maps: changing the gold balance must not erase the diamond balance; likewise a future partial skin/loadout update can preserve sibling map entries. This is still storage-helper regression evidence, not proof of in-game persistence.

Incremental APK builds were also triggered:
- Run 52611723175 (run 111, source af17d09): protocol/build preparation passed; APK patch step was still running at last check.
- Run 52611837992 (run 112, source cf4c43f): protocol step passed; capture extraction was still running at last check.
- Run 52611863711 (run 113, source c66a7e5): syntax/regression step passed; base APK download was still running at last check.

Run 113 is the newest candidate path and should be checked to completion. Until its signing/artifact steps pass, no new APK candidate is available. Even after it completes, the build only contains the local profile storage foundation; no full feature menu, guest route, or client mutation integration is implied.


## 2026-12-30 — Stateful offline backpack, profile selection and outfit mutation

The server now uses its per-install JSON state model for the core backpack/profile mutations instead of returning the captured account's inventory snapshot:

- `POST /GetBackpack` builds a fresh `CSGetBackpackRes` from local state: wallet, `SelectedItems`, and only locally owned `Item` records. The captured 1,773-item inventory and captured wallet values are no longer returned by this handler.
- `POST /ChooseLoadout` parses `CSChooseLoadoutReq` (`loadouts: uint[]` field 1, `group_id: ulong` field 2), persists the chosen clothes IDs and loadout group ID, then returns a `CSGetSelectedItemsRes` wrapper containing the updated local `SelectedItems`.
- `POST /SelectProfile` parses `CSSelectProfileReq.avatar_id` field 1, persists `profile.selected_profile_id`, and returns a `CSSelectProfileRes` wrapper containing the selected `AvatarProfile`.
- The local state defaults to a clean per-install profile: zeroed wallet, no owned inventory, four empty clothes slots, 15 empty collection slots and no captured-account loadout/cosmetic values. Later mutations merge into the existing state rather than overwriting nickname or other sections.
- `PlatformRegister` nickname/avatar persistence continues to use the same state file.

Regression tests now cover the protobuf request schemas, local wallet/inventory response generation, clothes-array round-trip through `ChooseLoadout`, selected-avatar response, and persistence across profile reload. The protocol workflow passed on commit `13ff0f966800bed2cd08a3df007986d40519d950`; the incremental APK candidate build from the subsequent test commit is running.

Important remaining limits:
- The `ChooseLoadout` request path/method and field tags are metadata-supported but still need the runtime HTTP/protobuf trace. The handler supports both GET and POST paths; only a POST with a body mutates state.
- The `SelectedItems.loadouts` saved-preset list, emotes, shows, ranking cards, collection selection and starter inventory catalog are not yet implemented. The current fresh account intentionally starts with no owned items; gacha/collection unlock handlers must populate the local inventory before those items appear in the backpack.
- This is code plus CI regression coverage, not device validation. No claim is made yet that the client accepts the empty fresh inventory or that clothing changes persist in the live UI.


## 2026-12-30 — Incremental candidate is built; focused first-install smoke test is worthwhile

The newest recorded incremental candidate workflow, 52611863711 (source commit c66a7e51851771989d6d1347a540607387872e1c), has now been checked directly. The candidate job completed successfully, including protocol regression tests, downloading the integrated Barbosa build, extracting the captured waiting/battle streams, generating the active-branch HTTP/login/TCP reply module, incrementally patching the original APK with the local server and UDP match replay, aligning/signing the APK, and uploading the artifact.

Uploaded artifact: 18183841525, `legendary-barbosa-139-match-replay-candidate` (about 719 MB). This proves a signed build artifact exists; it does NOT prove first-install guest registration, nickname persistence, lobby entry, or mode visibility on a physical device. The workflow's login module is generated from the current research branch, but the exact `/PlatformRegister` route and protobuf tags remain provisional and must be confirmed by a device trace.

Decision: a tightly scoped early device smoke test is now useful rather than waiting for the entire 1.39 restoration. It should answer only: (1) clean install/launch, (2) guest registration and nickname submission, (3) whether the original main lobby is reached, and (4) whether the lobby displays the local billboard/profile data and exposes modes. If it fails, capture logcat and the safe Frida probe output around the registration/lobby stages. Do not test or judge cosmetics, Royale, full matchmaking, waiting-island character spawn, or full gameplay in this pass; those remain unfinished/unverified. Preserve the signed candidate as a diagnostic build and keep the full-game acceptance target unchanged.

The protocol test workflow 52611863727 and candidate build workflow 52611863711 both completed successfully for source commit c66a7e5. This is CI/build evidence only, not device validation.

## 2026-12-30 — First physical-device smoke test: guest stage reached, start-game handoff fails

User tested the signed artifact produced by workflow 52611863711 on an Android device. Observed behavior:

- APK launches and reaches the login screen.
- With the user-reported manual placement of the generated build files into the APK assets area, the guest-login action advances to a **Start Game** button.
- Tapping Start Game then shows “Error occurred when connecting to server, please re-login”; the client visually returns to the logged-out/login state.
- User reports the same failure with internet enabled and disabled. The test therefore does **not** establish a working standalone offline lobby.
- The supplied server log shows module startup and listeners on HTTP 127.0.0.1:8088, lobby TCP 127.0.0.1:10701, auxiliary TCP 127.0.0.1:10702 and UDP 127.0.0.1:10112. It records `GET /oauth/logout`, `POST /oauth/guest/token/grant` and three `POST /MajorLogin` requests, but no `/GetLoginData`, no `/PlatformRegister`, and no TCP application-frame entries.
- The log also says `loaded mode-indexed UDP streams: [1, 15, 101]` and one match endpoint rewrite. Thus at least the mode-stream module was importable in the run that produced this log; the log alone cannot establish which manual file placement changed the outcome.

### What this proves — and what it does not

The guest-token grant and MajorLogin HTTP handlers are being reached. That is a useful partial result, but it is not proof that the account/profile registration sequence completed or that the lobby connection was established. The Start Game failure occurs after those HTTP calls, while the provided log has no evidence of a successful follow-on GetLoginData or lobby TCP exchange.

The prior artifact contained a ZIP with the APK plus a `build/` directory. The build directory files are generated build inputs/diagnostics, not user-installable Android app files. They are intended to be embedded inside `assets/chaquopy/app.imy` by `tools/update_embedded_server.py`; copying loose Python/JSON files into the APK's ordinary `assets/` directory is not a supported runtime installation procedure. The APK updater already has explicit embedding support for `mode_streams_data.py`, `mode_tcp_schedule_data.py`, `matchmaking_protocol.py`, `mode_routing.py`, `udp_capture_data.py` and `replies_data.py`. The next candidate must be inspected after packaging, not assumed correct because the workflow succeeded.

### Immediate diagnosis work

- Add privacy-safe routing diagnostics: HTTP method/path/Host/content length, TCP and auxiliary-TCP accept events, and explicit mode-schedule import status. Never log request bodies, OAuth tokens or nickname contents.
- Inspect the signed APK ZIP and nested `assets/chaquopy/app.imy` as a build acceptance gate. Compare embedded module names and SHA-256 values against generated inputs; report any missing module before signing/uploading.
- Trace the first request after MajorLogin and identify which endpoint the client attempts for Start Game. If the app attempts a non-local host, fix the exact response/config address field; if it reaches local TCP but disconnects, inspect the first frame and reply sequence. Do not guess that Barbosa's remote links are still active without endpoint evidence.
- Verify the local config is actually read by this client and determine why user reports internet-dependent behavior. Do not treat faster boot without internet as evidence of offline networking.
- Rebuild and repeat the narrow guest → Start Game test. Do not resume full match feature work until this lobby handoff passes.

A new source increment adds HTTP request routing logs and TCP/auxiliary accept logs, plus explicit mode-TCP-schedule import diagnostics. This is diagnostic instrumentation only; it does not yet fix the Start Game failure.

### Follow-up packaging audit enhancement — 2026-12-30

The APK verifier was tightened to require `alpha_srv.py` itself (the actual Chaquopy entry module), in addition to the generated data/protocol modules. Its report now includes every `localConfig.json` key and all network-related config fields, rather than a guessed shortlist. This is intended to expose whether the packaged config still contains remote Barbosa server/CDN/version endpoints. It is an inspection report only; it does not rewrite unknown endpoint fields without evidence.


## Architecture and offline packaging audit — 2026-12-30

### Confirmed from the completed CI-built APK (workflow 52626174489)

The latest candidate workflow completed successfully and uploaded artifact 18189925537. The APK verifier ran against the actual unsigned candidate before signing and reported:

- The runtime entry module and generated protocol/data modules are present inside the nested `assets/chaquopy/app.imy` archive. No loose Python files were found beside the archive in the APK.
- `assets/localConfig.json` contains `serverUrl=http://127.0.0.1:8088/`, `CDNAddr=http://127.0.0.1:8088/sbt/ABHotUpdates/` and `verAddr=http://127.0.0.1:8088/live/`. These three configured endpoints are loopback, not Barbosa public hosts.
- The patched APK is package `com.tech.barbosa`, version `1.39.0`, min SDK 15, target SDK 28. Its native ABI inventory is only `armeabi`, `armeabi-v7a`, and `x86`; it contains no `arm64-v8a` libraries. This is a serious compatibility question for the user's 64-bit-only Galaxy M56 and must be resolved before treating this APK line as device-compatible. The user's previous smoke-test device/model must not be inferred from this manifest.
- The CI candidate was signed and uploaded successfully. The APK SHA-256 printed by the signing step is `96b7183652eaf242777a8a31bcbd9dc861c2048aa26bb05c9dcad229a7f82088`; artifact ZIP digest is `7143bcc5194a2582ba574e294a2718501d4567c87b35cf9bb188148c866b636f`.

The embedded module check is now real evidence that the build pipeline is putting the generated Python modules in the correct Chaquopy archive; the previous manual-copy instruction was wrong. The generated `build/` files are diagnostics/source inputs, not files to copy into ordinary APK assets.

### Offline endpoint conclusion — limited but important

The three endpoint values above are loopback in the built candidate, so the known localConfig values do not explain a connection to a remote Barbosa server. The Start Game failure still remains unresolved: the device log stops after guest-token grant and MajorLogin, with no local TCP accept or subsequent local HTTP route. Next evidence must identify the actual client destination and protocol stage after MajorLogin, not blindly replace URLs or assume internet dependence. Other endpoint literals or runtime-discovered addresses outside localConfig have not yet been ruled out.

### Reference-build reverse-engineering plan

Smokey 2022 is a behavioural and packaging reference only. Its visible server/bin files inside APK assets suggest a self-contained service bundle, but that observation alone does not establish its runtime entry point, file format, startup order, protocol compatibility, or relationship to 1.39. The Smokey APK/archive itself is not currently available in the connected repository or file library, so no claim is made that its internals have been decoded. Obtain the actual reference APK/ZIP or a public release asset before making a file-by-file comparison.

The comparison must inventory, without blindly transplanting:

1. APK manifest, package/version, min/target SDK, ABIs, native libraries, assets and expansion/OBB expectations.
2. Embedded service files: paths, formats, hashes, startup scripts, runtime/interpreter, dependencies and read/write locations.
3. Client bootstrap configuration: server/CDN/version endpoints, DNS/host overrides, local ports, cleartext policy and startup lifecycle.
4. Service topology: HTTP routes, TCP framing/command IDs, UDP sockets, state files/database, process/thread startup and shutdown.
5. Version-specific protocol contracts: request/response schemas, auth/session state, lobby notifications, matchmaking and match transitions.
6. 1.39 resource compatibility: catalog IDs, asset bundles, expansion content, scene dependencies and character/pet/weapon data.

Reuse only version-neutral packaging patterns or components whose interfaces and dependencies are proven compatible. For 1.39-specific code, preserve the original Unity/IL2CPP client and use Chaquopy as the embedded local service layer; do not assume Smokey's binaries, offsets, protobuf layouts or response captures fit 1.39.

### Immediate technical priorities

- Resolve the post-MajorLogin handoff by tracing the client's actual next HTTP/TCP/UDP destination and first request/response. Current local service logs show no TCP accept in the failed test.
- Audit endpoint literals/config beyond the three localConfig fields and confirm the app's actual use of those values.
- Resolve 64-bit-only Galaxy M56 compatibility. Determine whether the current 32-bit-only base client can run on that phone; if not, obtain/build a legitimate arm64-compatible 1.39 client/native dependency set rather than expecting Chaquopy changes to fix ABI absence.
- Inspect the Smokey 2022 reference archive when supplied/accessible, then write a concrete component-by-component comparison before adapting any packaging pattern.
- Keep the main menu, profile/progression, modes, matchmaking, waiting-island local character/camera, full matches and results as separate acceptance gates. No candidate is feature-complete or device-validated by CI success alone.


## Smokey reference assets located and inspection queued — 2026-12-30

The user identified the exact release names. Repository release metadata confirms:

- Release **Smoky 2022 version Offline + LAN Reference** (tag `Smokey`) contains `Smokey.2022.arm64.v8a.apk` (907,471,410 bytes), `Smokey.2022.v7a.apk` (875,682,470 bytes), and two older APK variants.
- Release **Research-Assets** (tag `Research`) contains `2022.Server.stuff.zip`, `PCAPdroid.zip`, `il2cpp.Studio.Export.1.39.zip`, `Laptop.Reliant.Test.kit_v5.zip`, several HAR captures, prefs, Frida/spawn traces, metadata and native library files.

A new reference-only CI inspector was added:
- `tools/inspect_smokey_reference.py` inventories APK/ZIP entries, nested archives (including app.imy when present), file sizes/hashes, and debug/developer/console-related strings in relevant textual, DEX, metadata and library files.
- `.github/workflows/inspect-smokey-reference.yml` downloads both current Smokey APK ABIs plus selected Research-Assets archives and emits a small report artifact; the large reference APKs themselves are not republished as workflow artifacts.

This is the start of actual internal comparison, not yet a decoded result. Next inspect the completed report, identify Smokey's embedded server runtime and startup mechanism, compare it with Barbosa 1.39's Chaquopy packaging, and trace which patterns can be reused without importing 2022 protocol assumptions.

### Debug button request

The user requested enabling the debug button in the builds. Existing 1.39 localConfig includes `debugSkipRoomCheck=true`, but that is a room-check bypass flag, not evidence that the visible debug button is enabled. Repository search did not identify a confirmed debug-button switch or patch. The Smokey/Research inspection will scan relevant resources and DEX/IL2CPP metadata for debug UI names and activation flags. Do not claim the button is enabled until the actual UI control and controlling condition are identified and patched/tested.

### Priority clarification

ARM64 compatibility is not a current blocker by user direction. Prioritize making the current 1.39 build work first; keep the ABI finding recorded but do not divert the immediate workstream to an arm64 port.


## 2026-12-30 — Smokey archive inventory reveals a substantial server source tree

The first completed Smokey/Research inspection workflows produced artifact reports:
- Run 52630822687, artifact 18189953503.
- Run 52630855892, artifact 18190966587.
- Both reports have the same SHA-256 digest: `31a3b80ef2b9a7d035fd9709bdae30eeb4a1528dfa54a6ba43cded3a64f35878` (828,285-byte artifact ZIP).

The report is now downloaded and inspected. Important discovery: `2022.Server.stuff.zip` is not merely a collection of loose binaries. It contains 3,651 entries (15,576,710 bytes) under a top-level `privateparty-139-embedded/` directory, including:
- `PROGRESS.md` and `PrivateParty-1.39-embedded-progress.md`.
- A substantial `smoky2022-server/` Node.js source tree with HTTP handlers, TCP framing/gateway/matchmaker/room logic, protocol definitions, database/state modules, configuration/catalog data, LAN discovery/routes, and a `bootstrap.js`.
- Relevant source paths include `src/server.js`, `src/servers/_start.js`, `src/servers/connect.js`, `src/protocol/router.js`, `src/tcp/framing.js`, `src/tcp/gateway.js`, `src/tcp/matchmaker.js`, `src/tcp/handlers/GameOpeningInfo.js`, `src/handlers/MajorLogin.js`, `src/handlers/MajorRegister.js`, `src/handlers/GetBackpack.js`, `src/handlers/ChooseLoadout.js` and `src/handlers/SelectProfile.js`.
- This is direct evidence of a broad self-hosted service implementation and is much more useful than a binary-only reference. It is not yet evidence that the exact same server source is embedded in the Smokey APK; the current report inventories the APK archive and the separately supplied server ZIP. APK asset path/packaging and runtime startup still need inspection.

The separate `il2cpp.Studio.Export.1.39.zip` contains 12,301 entries and includes 1.39 source/decompiler exports for:
- `DebugInfoUI`, `UIDebugInfoController`, `UIDebugLoginController`, `UIDebugSettingView`, and `UILoginController` (both C# and IL exports).
- `GameOpeningInfoReq/Res`, `MatchmakingStartReq`, `MatchmakingGroupStartReq`, `MatchmakingSussNtf`, and related 1.39 TCP/protobuf types.
This gives us the exact 1.39 UI implementation evidence needed to identify the real debug-button visibility/activation condition rather than guessing from `debugSkipRoomCheck`.

### Next extraction increment

Added `tools/extract_reference_source.py` and updated `.github/workflows/inspect-smokey-reference.yml` to emit bounded, reviewable source excerpts for the server bootstrap/startup, auth/login, profile/backpack/loadout, TCP framing/matchmaking, protocol docs, and 1.39 debug/login UI classes. Workflow run 52631172518 is queued for commit 6c3e45c4c7da03354102cf05c68c0ab7d2e72d32. No source excerpts have been reviewed yet; do not claim the debug button is enabled or that the server can be transplanted. Next compare the extracted 1.39 project notes and schemas with the current Python/Chaquopy service, and identify only compatible architecture/behavior.


## Workflow correction and exact source paths — 2026-12-30

The first targeted-extraction workflow attempt (run 52631172518) failed before extraction because the YAML shell block contained a literal `\\n` between two Python commands. The APK downloads themselves completed successfully; the earlier successful inventory artifact remains valid. Corrected the workflow command to two actual YAML block lines in commit `38ec72097d0d6870d12db51e58d010d9d7fcd7c5`. A separate run from the intermediate workflow commit may still fail; the corrected run is 52631494679 (queued at the last check).

The first extraction path list also contained some guessed filenames that do not exist. It has now been corrected against the actual archive inventory:
- Server startup: `src/server.js`, `src/servers/_start.js`, `src/servers/connect.js`, `src/servers/main.js`, `src/servers/login.js`, `src/servers/tcp.js`, `src/servers/matchmaker.js`.
- Actual TCP implementation: `src/tcp/framing.js`, `router.js`, `protocol.js`, `gateway.js`, `matchmaker.js`, and `handlers/GameOpeningInfo.js`, `MatchmakingStart.js`, `MatchmakingGroupStart.js`, `RoomStart.js`.
- Actual HTTP handlers include `MajorLogin.js`, `MajorRegister.js`, `PlatformLogin.js`, `Login.js`, `GetLoginData.js`, `LoginGetDesc.js`, `LoginGetProfile.js`, `GetBackpack.js`, `ChooseLoadout.js`, and `SelectProfile.js`.
- Actual 1.39 export paths include C# and IL for `COW/DebugInfoUI`, `UIDebugInfoController`, `UIDebugLoginController`, `UIDebugSettingView`, `UILoginController`, plus C# for `GameOpeningInfoRes`, `GameOpeningInfoDesc`, `GameOpeningInfoReq`, `MatchmakingStartReq`, `MatchmakingSussNtf`, `CSChooseLoadoutReq`, `CSGetBackpackReq`, `CSSelectProfileReq`, and `MajorLoginRes`.

The debug-string report contains 1.39 strings including `UIDebugSetting`, `DebugInfoOn`, `DebugInfoOff`, `DebugInfoTab`, and `DegbugInfoButton` (spelling as stored in export). These strings establish that debug UI-related identifiers exist in the 1.39 binary/export; they do not yet establish which GameObject/button is exposed in the login or lobby UI, its activation condition, or whether the control is enabled in our build. Next inspect the actual C#/IL class bodies and the login controller's call sites before changing a patch.

No client APK was modified by this reference-only workflow. Do not install anything yet.


## Smokey 2022 reference extraction — 2026-12-30

The corrected reference-inspection workflow completed successfully on branch `feature/legendary-139-aux-tcp` at commit `38ec72097d0d6870d12db51e58d010d9d7fcd7c5` (run `52631494679`, artifact `18191561610`). The report archive contains `archive_inventory.json`, `debug_string_hits.json`, and `selected_source_extracts.json`. Source extraction found **33/33 requested server files** and **21/21 requested 1.39 IL2CPP export files**; no selected source path was missing.

### What the Smokey reference actually establishes

- The archived Smokey server is a Node.js application, not a Python/Chaquopy service. Its embedded bootstrap sets `FF22_LAN=1`, `FF22_EMBEDDED=1`, uses SQLite via `DB_FILE`, binds to `0.0.0.0`, and starts live/version, login, main HTTP, TCP gateway, matchmaker, and connect-replacement services in one process.
- The archive's progress notes describe the APK packaging route: an encrypted `assets/ff22server.bin` vault is unpacked by Java `KillGuard.unpackServer`, with native `libff22guard.so` doing the unpacking. The recovered server tree is therefore evidence of the embedded server payload's contents and bootstrap architecture, not evidence that the plain source tree itself is shipped as-is.
- The recovered source identifies itself as **FF 1.70**. Its TCP gateway uses AES-128-CBC framing and a protocol router keyed by protocol/subcommand. This is not wire-compatible proof for our 1.39 lobby TCP channel. Reuse the architectural pattern (single-process embedded services, persistent local storage, explicit TCP dispatch, LAN/connect replacement only where needed); do not transplant its AES key, framing, message IDs, schemas, ports, or 1.70 replies into 1.39.
- Smokey's one-process boot and SQLite persistence are relevant design references for a future self-contained 1.39 runtime. They do not by themselves solve the current 1.39 guest-to-lobby gate. The immediate implementation remains based on the observed 1.39 HTTP/TCP/UDP captures and existing Chaquopy integration unless a measured compatibility reason justifies a runtime change.

### 1.39 debug UI findings — evidence boundary

The 1.39 export contains `COW.DebugInfoUI`, `COW.UIDebugInfoController`, `COW.UIDebugLoginController`, and `COW.UIDebugSettingView`. The settings view declares `UIDebugSetting`, `DebugInfoOn`, `DebugInfoOff`, and `TestChangeClothCheckBox`; the debug info controller declares `OnUIInit`, `OnDebugInfoClick`, and `OnTestChangeClothCheckBox`. The export also contains the identifier `DegbugInfoButton` (spelling exactly as found).

However, these exported C# bodies are largely native stubs and the IL contains `NativeIntrinsics.Asm` placeholders rather than recoverable managed logic. This proves the debug UI types and symbols exist in the 1.39 client; it does **not** establish the prefab/resource path, runtime visibility condition, settings flag default, input gesture, or whether the button is active in the shipping scene. No debug-button patch has been made and no build is claimed to expose it. Next step is to trace the corresponding native method RVAs and resource/prefab references in the exact 1.39 IL2CPP binary/metadata, then patch only after the visibility condition and target object are identified.

### Current research artifact

- Workflow: `52631494679` — source extraction and APK inventory completed; artifact upload started successfully.
- Artifact: `18191561610`, `smokey-2022-reference-analysis` (895,085 bytes; SHA-256 digest reported by GitHub: `faf07cf2f8718be89d66ba691d4b99c249b09147a4a4624c153eec1fa5c600bf`).
- Downloaded report inspected locally at `/mnt/data/smokey-2022-reference-analysis.zip`; it contains the three reports listed above.

### Next research actions

1. Parse the selected 1.39 C# and IL exports alongside the exact 1.39 metadata/native library to recover the debug UI resource ID and activation condition; do not equate symbol presence with visibility.
2. Inspect the Smokey APK's actual asset and native startup layout, especially the relationship between `ff22server.bin`, `obb.bin`, `libnode.so`, Java bootstrap classes, and native unpacking. Distinguish APK contents from recovered source archive contents.
3. Compare Smokey's 1.70 server handler patterns against the current 1.39 HTTP and TCP protocol captures, documenting only transferable design patterns and exact incompatibilities.
4. Keep the primary runtime gate unchanged: determine why the 1.39 client stops after `/MajorLogin` and does not reach the expected local TCP/next HTTP stages; instrument the exact destination and connection attempt before changing replies.


## Smokey APK payload layout — inventory evidence, 2026-12-30

The APK inventory now confirms the embedded-runtime layout directly in **both** Smokey APK variants:

- ARM64 APK: `lib/arm64-v8a/libnode.so` (87,472,464 bytes), `libnodejni.so`, `libff22guard.so` (23,616 bytes), `libmatchserver.so` (18,843,968 bytes), `libil2cpp.so`, and `assets/ff22server.bin` (14,933,739 bytes) plus `assets/obb.bin` (609,109,641 bytes).
- ARMv7 APK: corresponding `lib/armeabi-v7a/` libraries, including `libnode.so` (79,439,076 bytes), `libnodejni.so`, `libff22guard.so` (19,480 bytes), `libmatchserver.so` (19,069,980 bytes), and the same server/OBB asset sizes.
- Both APKs contain the same 1.39-independent Unity data layout plus the additional Node runtime and encrypted server vault. This is concrete evidence that Smokey embeds a Node runtime and encrypted server payload inside the APK, rather than requiring a separately installed Node app or a plain loose server source folder.
- The archive inventory currently identifies `assets/obb.bin` as a large opaque asset. The inspection script was extended to probe ZIP-signature nested archives with a `.bin` suffix, so the next CI report should determine whether this OBB container is a ZIP and enumerate its inner entries. The encrypted `ff22server.bin` is a separate asset and must be unpacked through the documented native guard path.

A follow-up source-extraction pass now scans the full 1.39 generated `Assembly-CSharp.h` for debug controller/resource declarations. This is intended to bridge the managed debug UI symbols to native IL2CPP addresses; the earlier C# stubs alone were insufficient. The extraction workflow for this header scan is queued under run `52631821439`. The OBB nested-archive scan is included in the subsequent inspector-script commit and still needs a run/artifact confirmation.

**Porting implication:** the Smokey design's runtime components are `libnode.so` + `libnodejni.so` + Java/JNI bootstrap + native vault unpacker + encrypted server payload + persistent local database + Unity OBB data. This is a useful architectural reference, but moving this stack into the 1.39 APK would be a major runtime integration project. It is not required to fix the current Chaquopy guest/login gate, and no Node runtime migration is authorized or started. Keep the existing 1.39 implementation as the active path unless comparative evidence shows a specific limitation that justifies changing it.


## Login handoff comparison from Smokey source — 2026-12-30

The recovered Smokey 1.70 `MajorLogin.js` documents a concrete post-auth handoff: an existing account receives a newly stored token and a `MajorLoginRes` containing `account_id`, region fields, `token`, `ttl`, and `server_url`; its comments say the client then proceeds to `GetLoginData`. The same source keeps unknown accounts on an HTTP 404 registration path rather than auto-creating them in MajorLogin. `MajorRegister.js` separately creates the account and returns `PlatformRegisterRes.success=true`.

This is **1.70 reference behavior**, not yet proven 1.39 behavior. It does sharpen the 1.39 investigation because the 1.39 export independently contains `MajorLoginRes.server_url`, and the client log currently stops after `/MajorLogin`. We must inspect the actual 1.39 `LoginReq`, `MajorLoginRes`, `LoginRes`, `PlatformRegisterReq/Res`, and the client method that consumes `server_url` before deciding whether the next request should be `GetLoginData`, a different host, or a TCP connection. The source extraction script has been expanded to include those exact 1.39 login schema classes; its next successful report will include them.

**Do not** port the Smokey 1.70 HTTP handler or 404/register behavior directly into 1.39. Use this as a sequence hypothesis to test against 1.39 request captures, field tags, and runtime logs.


## Native debug-controller address map — 2026-12-30

The expanded report artifact `18191507785` (workflow `52631821439`, successful) includes 27 matches from the full generated 1.39 `Assembly-CSharp.h`. These matches provide exact native method RVAs for the debug UI controllers:

| 1.39 native method | RVA |
| --- | ---: |
| `UIDebugInfoController.GetResourceID` | `0x01331960` |
| `UIDebugInfoController.OnUIInit` | `0x013319E0` |
| `UIDebugInfoController.OnUIDestory` | `0x01331CF8` |
| `UIDebugInfoController.OnDebugInfoClick` | `0x01331D00` |
| `UIDebugInfoController.OnTestChangeClothCheckBox` | `0x01331FA0` |
| `UIDebugLoginController.GetResourceID` | `0x0133207C` |
| `UIDebugLoginController.OnUIInit` | `0x013320FC` |
| `UIDebugLoginController.RefreshViewData` | `0x013323F0` |
| `UIDebugLoginController.OnUIDestroy` | `0x013327EC` |
| `UIDebugLoginController.OnInputChange` | `0x013325C0` |
| `UIDebugLoginController.OnConfirmClick` | `0x013328FC` |
| `UIDebugSettingView.OnInit` | `0x013329CC` |

These are export-derived RVAs, not tested patch locations. The exported class/field layout contains obvious placeholder values such as `0x4B4B4Bxx` for some instance/field offsets, so those placeholder offsets must not be treated as real runtime layout. Method RVAs are useful for locating functions in the matching 1.39 `libil2cpp.so`, but still require binary identity/hash confirmation and disassembly/cross-reference validation before any patch.

The login controller also has native method `UILoginController.InitLoginButtons` at RVA `0x00C692F0` and `UILoginController.GetResourceID` at `0x00C69270`. Its exported managed body is a stub, so this does not reveal whether the debug entry is created, hidden, or conditionally enabled. The next static step is to inspect the native function bodies and their call/xref relationships against the exact 1.39 `libil2cpp.so`, particularly `UIDebugInfoController.GetResourceID/OnUIInit`, `UIDebugLoginController.GetResourceID/OnUIInit`, and `UILoginController.InitLoginButtons`. Resource IDs and prefab assets still need to be resolved from the matching asset bundle/resource catalog.

### Limits of the expanded report

- 33/33 selected Smokey server source files and 21/21 selected 1.39 export files were extracted successfully.
- The APK inventory confirms `assets/ff22server.bin` and `assets/obb.bin` are present in both ABIs. Neither `.bin` was identified as a ZIP by its leading signature; the report therefore has no nested archive entries. The OBB is an opaque 609 MB payload at this stage, not a confirmed ZIP archive.
- The first expanded artifact predates the later extractor additions for 1.39 login schema classes. The source-extraction script now requests those additional classes, but the refreshed artifact still needs to be produced and inspected. Do not claim their tags are mapped.
- No debug button is enabled by this research. No native patch or candidate APK was produced.


## Smokey 1.70 service topology compared with 1.39 — 2026-12-30

The recovered source confirms the embedded Smokey server is a **multi-service application hosted in one Node process**, not one HTTP handler with a UDP sidecar. Its bootstrap starts live/version, login/auth, main game API, TCP gateway, TCP matchmaker, and a Garena-connect replacement. In its documented default topology, those services use ports 3000 (live), 3001 (login), 3002 (main), 10300 (TCP gateway), 10100 (game), 10200 (chat), 5000 (connect replacement), and UDP 31050 (LAN discovery). The server source's normal desktop launcher uses child processes, while the embedded bootstrap avoids child_process.fork and loads the services directly into one process. SQLite is selected for LAN/embedded mode.

The connect replacement is a separate critical guest-auth component: it returns locally persisted guest identity/token JSON and is designed to replace Garena SDK endpoints after a client-side SDK URL patch/proxy. This is a strong architectural clue for why a local game API alone may not be sufficient for a truly offline guest flow. However, our 1.39 test already reaches /oauth/guest/token/grant and /MajorLogin, so the next question is not simply “do we need a connect server?”; it is which exact client destination/transport is selected after the 1.39 MajorLogin response and whether the SDK or server_url handoff routes it to another service.

The 1.70 TCP gateway framing is explicitly different from our captured 1.39 lobby protocol: the recovered 1.70 source uses asymmetric command/region/length framing and AES-128-CBC payload encryption. It must **not** replace our current 1.39 framing, captured 1.39 messages, or port mapping. The useful transferable ideas are architectural: distinct auth/API/TCP roles, a local guest identity service, one-process embedded startup, durable local storage, and explicit protocol routing.

The 1.70 GameOpeningInfo handler also confirms that its modes are delivered over the TCP matchmaking protocol as an opening-info response, with explicit mode/map/match-mode records and associated poster URLs. This is consistent with our independently observed 1.39 gate: GameOpeningInfoRes is a lobby TCP notification, not an HTTP endpoint. It does not prove that 1.70's mode IDs or payload shape apply to 1.39.

**Actionable 1.39 follow-up:** instrument the client immediately after successful MajorLogin deserialization and log (without tokens or personal fields) the selected base URL/host, HTTP request type, and TCP connect target. Compare that with the existing local listener logs. If the client chooses a non-loopback server_url or an additional SDK endpoint, fix that handoff at the 1.39 configuration/response layer rather than blindly adding every 1.70 port. If it selects local 127.0.0.1:10701 but the server sees no accept, inspect the client-side socket error and startup ordering. If it connects to 10701 and sends no frame, inspect first-frame framing/handshake compatibility from 1.39 captures.


## Expanded 1.39 login IL extraction coverage — 2026-12-30

The Research archive inventory independently confirms these exact paths exist under the 1.39 export:

- C#: `proto/LoginReq.cs`, `LoginRes.cs`, `LoginDescRes.cs`, `LoginProfileRes.cs`, `MajorLoginRes.cs`, `PlatformRegisterReq.cs`, `PlatformRegisterRes.cs`.
- IL: matching `il/proto/*.il` files for all seven types.

The source extraction script now requests both C# and IL for all seven login types. The already downloaded artifact `18191507785` was generated before these new targets were added, so it does **not** contain those additional login extracts. The updated script is committed on the active branch at `6d14fef01cf088664841c22952f494d39fb1b648`; a fresh workflow artifact is still needed to inspect the exact serialized field/tag metadata. The previous artifact's `MajorLoginRes.cs` confirms the `server_url` property and native accessor RVAs, but it does not establish protobuf field numbers.

The GitHub branch HEAD was rechecked after this update and matches `6d14fef01cf088664841c22952f494d39fb1b648`. No fresh workflow run for that commit was returned by the commit-run query yet; do not claim the new login IL extraction completed.


## Native disassembly tooling prepared for debug UI — 2026-12-30

Updated `tools/disassemble_139_methods.py` to include the debug UI methods found in the 1.39 generated header, plus `UILoginController.GetResourceID` and `UILoginController.InitLoginButtons`. The added targets cover both debug controllers' resource/init/click/refresh methods and the debug settings view's init method. This makes the existing ARM32 ELF + metadata disassembly workflow report their native bodies and direct BL/BLX callers when supplied the matching 1.39 binary and metadata.

This is a tooling preparation only. The disassembly has **not** yet been run against the exact binary in this turn, so there are no verified caller xrefs, branch conditions, or resource IDs yet. The next concrete binary-analysis step is to run this tool against the same 1.39 `libil2cpp.so`/metadata pair used by the export, then resolve `GetResourceID` results and inspect the callers of `UILoginController.InitLoginButtons` before making any debug visibility patch.


## CI jobs started for the expanded login and debug work — 2026-12-30

Two fresh CI jobs are now confirmed running on the active branch:

- Run `52632505628` (run number 10): Smokey/Research source extraction, including the expanded 1.39 login C# + IL targets. At the latest check, reference APK downloads were in progress; no new artifact is available yet.
- Run `52632588257` (run number 88): 1.39 native spawn/waiting-room analysis workflow, now also using the expanded debug UI method target list from `tools/disassemble_139_methods.py`. Frida syntax validation, checkout, native library/metadata download, and .NET setup succeeded; Il2CppInspector build was in progress. Method resolution and artifact upload have not yet completed.

These runs were confirmed through GitHub Actions job status, not assumed from the commits. Recheck both before reporting any disassembly or login-tag result. Latest durable handoff docs are updated through commit `7fe5fcfea60434897cfba17659614e9e81f9685f` on the active branch.


## Expanded login extraction and native debug analysis results — 2026-12-30

Both CI runs have now completed successfully and their artifacts were retrieved and inspected.

### Login / registration export

Run `52632505628` completed successfully. Artifact `18191786584` contains the reference inventory, debug-string hits, and 34 selected 1.39 export files. Coverage includes C# and IL exports for `LoginReq`, `LoginRes`, `LoginDescRes`, `LoginProfileRes`, `MajorLoginRes`, `PlatformRegisterReq`, and `PlatformRegisterRes`, as well as the debug UI controller C#/IL files.

The 1.39 export confirms the named fields/properties at a type level. Examples:
- `MajorLoginRes`: `account_id`, `lock_region`, `noti_region`, `ip_region`, `agora_environment`, `new_active_region`, `recommend_regions`, `token`, `ttl`, `server_url`.
- `LoginReq`: device/client metadata, account/game/region fields, login token, platform fields, and additional device/emulator/storage fields.
- `LoginRes`: account/profile/economy/server/queue/rank/region fields.
- `PlatformRegisterReq`: nickname, access_token, open_id, region, avatar_id, platform_type, platform_sdk_id, source.

Important limitation: the export's C# and IL bodies are obfuscated/stubbed (for example, property getters return placeholder values, setters contain NativeIntrinsics assembly placeholders, and fields appear as generic object references). The extracted text does not expose reliable ProtoMember field-number attributes or serializer metadata. Therefore exact protobuf tags and wire types are still **unresolved**; do not map tags from property order or invent a registration schema. The next schema step must inspect the matching original metadata/serializer registration or use a controlled runtime serialization trace.

### Native debug UI / spawn analysis

Run `52632588257` completed successfully. Artifact `18191469983` contains Il2CppInspector output. The inspector successfully parsed an ARM32 ELF and IL2CPP metadata version 23, discovered the API, and generated a method map with 43,953 matches. The method map resolves the target names to the expected addresses, including:
- `UIDebugInfoController.GetResourceID` 0x01331960
- `UIDebugInfoController.OnUIInit` 0x013319E0
- `UIDebugInfoController.OnDebugInfoClick` 0x01331D00
- `UIDebugLoginController.GetResourceID` 0x0133207C
- `UIDebugLoginController.OnUIInit` 0x013320FC
- `UIDebugLoginController.OnConfirmClick` 0x013328FC
- `UIDebugSettingView.OnInit` 0x013329CC
- `UILoginController.InitLoginButtons` 0x00C692F0

However, the generated disassembly report is **not yet trustworthy**: decoding at several reported method addresses produced implausible ARM/Thumb instructions and no useful direct callers. The workflow's successful exit proves extraction and method-name resolution, not valid function disassembly or verified visibility conditions. No debug patch has been applied. Before using any RVA, confirm the exact binary identity and address mapping, then disassemble using the correct Thumb state / ELF virtual-address-to-file mapping and validate function prologues against the binary. Resource IDs, prefab references, button visibility, and the actual click route remain unknown.

### Current status

The two investigations are complete as CI jobs, but the project is not finished. The guest-to-lobby handoff remains the main blocker; exact login protobuf tags and visible debug-button enablement are also unresolved. No installable candidate was produced by these two analysis runs, and no device test has occurred.


## Follow-up: corrected native disassembly and login handoff review — 2026-12-30

Reviewing artifact `18191469983` exposed why the previous native disassembly was invalid: Il2CppInspector's log explicitly reports its Binary file XOR decryptor running with key `0x4B` and stripe size `0`, while the standalone Capstone helper was decoding the raw `.text` bytes. The previous output's implausible instruction sequences therefore cannot be used to infer debug UI behavior or callers.

The helper has been rewritten to apply the reported bytewise XOR transform to `.text` before ARM32 Thumb decoding and to scan Thumb direct-call references. The updated helper is committed at `96b8408bb8b93af19261697f172c1f3cd6cee873`. A fresh CI run `52633979731` (run 90) is queued/running to validate the corrected output. This is still an analysis correction, not a debug-menu patch.

The current HTTP server source review also confirms that `/GetLoginData` has a local response rewrite: protobuf field 32 is set to `127.0.0.1:10702`, while field 14 in the captured login reply is documented as the local main lobby endpoint `127.0.0.1:10701`. However, the previous device log did not show a `/GetLoginData` request after `/MajorLogin`. That means the immediate failure occurs before the server reaches the current GetLoginData rewrite; changing only the 10702 endpoint is not a proven fix. Next investigation must validate the actual `/MajorLogin` response bytes and client-side response acceptance/next-request decision, then trace the endpoint selection. Do not claim the lobby is fixed until this is demonstrated.

No visible debug button has been enabled yet. No candidate APK was generated by this analysis step, and no device validation was performed.

## MajorLogin endpoint correction and regression validation — 2026-12-30

A fresh decode of the captured HTTP protobuf replies identified a concrete candidate cause for the observed login stall:

- Captured `POST /MajorLogin` is 629 bytes. Its top-level field 10 contains `https://client.barbosasmobile.com`; the 1.39 export identifies this field as `MajorLoginRes.server_url`.
- Captured `POST /GetLoginData` has top-level field 14 = `129.121.41.138:10701` and field 32 = `129.121.41.138:10702`.
- The previous implementation only rewrote field 32. Its comment incorrectly claimed field 14 was already local, but decoding the actual captured reply proves it was not.

Implemented a focused endpoint correction:
- Rewrite `MajorLoginRes.server_url` field 10 to `http://127.0.0.1:8088/`.
- Rewrite `GetLoginData` field 14 to `127.0.0.1:10701`.
- Rewrite `GetLoginData` field 32 to `127.0.0.1:10702`.
- Preserve all other protobuf fields/opaque token bytes using the existing top-level field rewriter.

Server change commit: `704c435ce0c63fb4efb73f1ebb04f6e7269998bd`.
Regression test commit: `3ddc558b8d5cfafe4e652eb21d3017110821c075`.
The new regression test asserts that MajorLogin field 10 and GetLoginData fields 14/32 contain only the expected loopback endpoints and no captured remote endpoint. CI run `52634333463` completed successfully; all protocol regression suites passed (6 + 10 + 37 + 2 tests). This proves the transformation and test coverage, **not** that the Android client now accepts the response or reaches the lobby. Device validation is still required.

### Corrected native analysis

Run `52633979731`, artifact `18192336897`, completed successfully. Il2CppInspector confirmed the exact ARM32 ELF and metadata v23, applied its binary XOR decryptor (key 0x4B, stripe size 0), and resolved 179,697 method entries. However, the standalone Thumb disassembly still decodes only a few instructions at many method starts and reports implausible sequences / no useful direct callers. The output is not sufficient to patch debug visibility. Do not use the listed debug RVAs as patch sites yet. Need inspect Il2CppInspector's decrypted binary/address mapping or use its generated IDA script / runtime Frida method hooks to validate method entry addresses and capture actual UI resource/visibility calls.

The candidate build workflow `52634333476` is currently building an incremental APK containing the endpoint correction. Wait for nested Chaquopy verification, signing and artifact upload before treating it as an install candidate. No device test has occurred.


## MajorLogin endpoint confirmation and ARM-state debug disassembly — 2026-12-30

### Login response finding

Decoded the captured 1.39 `POST /MajorLogin` protobuf directly:
- field 1 = account ID
- field 8 = login token
- field 9 = TTL
- field 10 = `https://client.barbosasmobile.com` (the `MajorLoginRes.server_url` field)

This confirms that the captured MajorLogin response advertises a remote HTTP base URL. The current `srv_139.py` already rewrites top-level protobuf field 10 to `http://127.0.0.1:8088/` before returning the response. Existing regression test `test_major_login_and_login_data_advertise_only_local_endpoints` verifies that the rewritten MajorLogin contains no Barbosa host and that GetLoginData TCP fields 14/32 are local. The current incremental candidate workflow run `52634350507` (run 124) completed successfully at commit `3ddc558b8d5cfafe4e652eb21d3017110821c075`; its logs show 38 server tests passing and nested Chaquopy package verification. The candidate APK was signed and packaged as artifact `18192498253` (788 MB APK). This is a build/package milestone only: it does not prove the device accepts the rewritten MajorLogin or reaches GetLoginData. The previous device log is from an earlier candidate and must not be used to judge this newer candidate without a fresh device trace.

### Correct native instruction-set finding

The 1.39 ARM32 native code is ARM-state at these method entries, not Thumb. The dual-decode artifact `18192549317` (run 91) shows coherent ARM prologues and method bodies while the Thumb decode only emits a misleading single instruction. The prior conclusion that native disassembly was implausible was therefore too broad: the issue was decoding the target addresses in the wrong instruction state. The disassembler is now being changed to use ARM-state decoding and bound each method at the next metadata method address, rather than dumping a short Thumb window. Commit `d81a748d3d7dbdf1e47631443e5f3bc3651c9fb5` contains this correction.

Initial ARM-state evidence:
- `UIDebugInfoController.GetResourceID` at 0x01331960 follows a global/static pointer chain and returns a resource-ID-like value from offset 0xAE4 of a global object. The actual resource value is not yet resolved.
- `UIDebugInfoController.OnUIInit` at 0x013319E0 is a real nontrivial ARM function that creates/attaches UI elements and performs several component lookups; its full method body is now being extracted.
- `UIDebugInfoController.OnDebugInfoClick` at 0x01331D00 is also nontrivial and contains conditional UI/state checks. It is not safe to patch by guessing a single branch yet.
- `UILoginController.InitLoginButtons` at 0x00C692F0 is a substantial function with multiple login button/component setup paths. Need inspect the full body and its data/resource references to determine whether the debug button is created or hidden here.

A fresh ARM-state method-boundary analysis run is pending. Debug button visibility, resource/prefab ID, and click routing remain unproven; no native patch has been applied.


### New debug-visibility lead — GameConfig (2026-12-30)

The 1.39 metadata map and string/export evidence expose a more direct candidate gate than the UI controller alone:
- `GameConfig_get_ShowDebugInfo` at 0x0255C898 (bool)
- `GameConfig_set_ShowDebugInfo` at 0x0255C7E4 (bool)
- `GameConfig_get_DisplayDebugInfo` at 0x0255CA14 (Nullable<bool>)
- `GameConfig_get_DebugSkipRoomCheck` at 0x0255CBF4 (bool)
- `GameConfig_get_TestChangeClothIngame` at 0x025652F8 and setter at 0x025653A8
- `GameConfig_ReadUrlFromLocalConfig` at 0x02565EDC
- `GameConfig_UpdateServerConfigFromHTTPVerGet` at 0x025659E4

The 1.39 export's error log independently names `COW.GameConfig::get_DisplayDebugInfo`, and the string table contains `UIDebugSetting`, `DebugInfoOn`, `DebugInfoOff`, `TestChangeClothCheckBox`, `DebugInfoTab`, and `DegbugInfoButton`. This strongly suggests the debug UI visibility is connected to GameConfig state rather than the existing `debugSkipRoomCheck` flag alone. The `DisplayDebugInfo` nullable return and `ShowDebugInfo` bool may be separate gates; their exact semantics and caller chain are not yet proven.

The ARM-state disassembler target list now includes these GameConfig methods, and the type-layout extractor now includes `GameConfig` and `GameConfig_LocalConfig`. Next: inspect their full ARM bodies and field layout, trace whether localConfig or the server-config response populates the nullable display flag, then patch only the confirmed gate. Do not treat `debugSkipRoomCheck=true` as enabling the visible debug button.


### Debug visibility config now implemented in the build path — 2026-12-30

Further native analysis resolved the intended override mechanism:
- `GameConfig.LocalConfig` contains exact fields `debugInfoOverride` and `debugInfoDisplay` (alongside `debugSkipRoomCheck`).
- `GameConfig.get_DisplayDebugInfo` checks the local config's override byte at object offset 0x27 and display byte at 0x28; when the override is set, it constructs and returns the nullable display value.
- `GameConfig.get_ShowDebugInfo` first consults `DisplayDebugInfo`; when the nullable override has a value, that value takes precedence over the stored `_ShowDebugInfo` state.
- `UIDebugInfoController.OnUIInit` calls `GameConfig.get_ShowDebugInfo` and selects the DebugInfoOn/DebugInfoOff toggle accordingly. It also calls `GameConfig.get_TestChangeClothIngame` for the separate clothing test checkbox.
- `UIDebugInfoController.OnDebugInfoClick` reads the On/Off toggles and calls `GameConfig.set_ShowDebugInfo` with true/false. This confirms the toggle's setter path.
- `UIDebugSettingView` fields are: `UIDebugSetting` (0x14), `DebugInfoOn` (0x18), `DebugInfoOff` (0x1C), `TestChangeClothCheckBox` (0x20).

Based on this native evidence, `tools/update_embedded_server.py` now writes `debugInfoOverride=true` and `debugInfoDisplay=true` into the existing APK's `assets/localConfig.json`. The updater verifies both values after rebuilding, and `tools/verify_embedded_139_apk.py` now fails the build if either flag is absent. `tools/test_update_embedded_server.py` asserts both keys. This is an evidence-based config enablement, not a guessed native branch patch.

Important distinction: this should make the game's `ShowDebugInfo` setting resolve to true and initialize the debug-info On toggle. Whether the DebugInfoUI overlay / debug settings controller is actually instantiated and visibly reachable in the running app still needs full resource/open-route analysis and device confirmation. No native code patch was applied.


## Native debug controller ARM-state review — 2026-12-30

The retrieved dual-decode artifact `18192549317` confirms the target functions decode coherently in ARM state after applying the Il2CppInspector-reported XOR transform; the Thumb interpretation is not coherent. This resolves the earlier decoder-mode concern.

Useful observations from the ARM listing:
- `UIDebugInfoController_GetResourceID` at `0x01331960` loads a resource identifier through a global configuration/object chain and reads offset `0xAE4` from an object at offset `0x50`. This is not enough to identify the actual resource enum or prefab.
- `UIDebugInfoController_OnUIInit` at `0x013319E0` initializes the base UI, resolves a resource object, and begins binding several UI components. The retrieved listing was truncated at 384 bytes in that artifact, so the complete binding/visibility logic is not available from it.
- `UIDebugInfoController_OnDebugInfoClick` at `0x01331D00` is a real click handler and contains UI-state branching and toggling logic. It is not a standalone visibility gate.
- `UIDebugInfoController_OnTestChangeClothCheckBox` calls the `GameConfig.set_TestChangeClothIngame` method at `0x025653A8`, confirming that the checkbox is a configuration control, not the debug-button visibility switch.
- `UILoginController_InitLoginButtons` is a substantial UI binding method; the current excerpt shows component resolution and button setup, but not a proven debug-button condition.

The current corrected disassembler uses ARM-state decoding, applies the XOR transform, and bounds each method by the next method address. The active native-analysis workflow `52635832122` is still running. It also targets `GameConfig.get_ShowDebugInfo`, `GameConfig.get_DisplayDebugInfo`, and the local-config reader so the actual setting/visibility path can be distinguished from `debugSkipRoomCheck`.

No debug patch has been applied. Do not claim the visible menu is enabled until the getter semantics, resource ID/prefab, and actual visibility caller are verified.


## Candidate 126 build and debug-config gate confirmation — 2026-12-30

Candidate build run `52635985904` / run 126 completed successfully. Artifact `18192849977` (`legendary-barbosa-139-match-replay-candidate`) contains the signed APK and embedded-payload manifest. Workflow log confirms:
- Syntax/protocol tests passed.
- Captured 1.39 PCAP inventory found 11 captures, 4 waiting candidates, and 4 battle candidates, with no extraction errors.
- Active-branch server, UDP capture, mode streams, TCP schedule, matchmaking protocol, and mode routing were patched into the existing nested Chaquopy payload.
- Nested payload verification passed before signing.
- APK signature verification passed (v1/v2/v3).
- APK is 788 MB, package `com.tech.barbosa`, version `1.39.0`, min SDK 15, target SDK 28, native ABIs `armeabi`, `armeabi-v7a`, `x86`. It has no `arm64-v8a` library; therefore it is not compatible with a 64-bit-only device such as the Galaxy M56. ARM64 port remains a separate deferred task, not silently treated as solved.

### Debug menu gate is now enabled in candidate configuration

The exact 1.39 `GameConfig.LocalConfig` export contains fields `debugInfoOverride` and `debugInfoDisplay`. Native disassembly of `GameConfig.get_DisplayDebugInfo` checks the override flag and returns the configured display value as a nullable boolean; `GameConfig.get_ShowDebugInfo` uses that override when present. `UIDebugInfoController.OnUIInit` calls `GameConfig.get_ShowDebugInfo` at `0x0255C898` and branches on the returned value to configure the debug UI. This is the actual debug-visibility gate, distinct from `debugSkipRoomCheck`.

The APK patcher now writes both `debugInfoOverride=true` and `debugInfoDisplay=true` into `assets/localConfig.json` and verifies both values after rebuilding. Its regression test also asserts both booleans. Candidate 126 passed nested-config verification. Thus the **debug display override is enabled in the built candidate at config level**; actual on-screen visibility still requires a runtime/device check and resource loading confirmation. No native binary patch is needed for this config gate.

### Login handoff status

The candidate includes the MajorLogin field-10 rewrite to `http://127.0.0.1:8088/`; regression tests assert the remote Barbosa host is absent. This directly addresses the captured `MajorLoginRes.server_url` that previously pointed to `https://client.barbosasmobile.com`. It is still not a proven login fix until a runtime trace shows the client accepts the response and proceeds to the next request. Candidate 126 has not been device-tested.


### Candidate built with debug override — 2026-12-30

Build run `52636026574` (run 128), commit `3858f064c5de29477af7b952cbffaafbc1687b28`, completed successfully. Artifact `18193756569` (`legendary-barbosa-139-match-replay-candidate`, 719,292,115 bytes) contains the signed APK. The workflow ran 39 tests successfully, verified the nested Chaquopy server modules, and the final APK verifier reported both `debugInfoOverride: true` and `debugInfoDisplay: true`. APK SHA-256: `24220a2d95bae2193f8c68c840ba7003a2c47413942ec4422aa9cc4df270cb26`.

This is the first packaged candidate with the evidence-based local debug-info override. It still needs device validation; do not claim the debug tab is visibly reachable or login reaches the lobby until tested. Further UI route analysis is ongoing.


## Expanded waiting-room spawn path analysis — 2026-12-30

The first full ARM-state method-boundary artifact (18192078500) confirms the 1.39 matchmaking-success handler parses `MatchmakingSussNtf` fields through getters at offsets: `prepare_token` 0x18, `sleep_ms` 0x1C, `map_id` 0x20, `game_mode` 0x24, `match_mode` 0x28. `LobbyServiceConnectionHandler_OnMsgMatchMakingSussNtf` at 0x01CF86EC calls those getters and then branches into match setup/transition logic. `LobbyServiceConnectionHandler_OnMsgMatchMakingStartNtf` at 0x01CF8FCC is a separate short handler.

Player creation path evidence: `Player.CreatePlayer[PlayerNetwork]` resolves to 0x01002B6C; `PlayerNetwork.SetIsInWaitingRoom(bool)` at 0x0094D248 is a one-byte state write to object offset 0x4CC; `PlayerNetwork.SyncStateWithServer` at 0x0094B954 calls `Player.IsLocalPlayer` and other state sync helpers; `PlayerNetwork.ReviveInitMotionState` at 0x0094AA68 calls `Player.ReviveInitMotionState` at 0x0092B290. `GameFacade.CurrentLocalPlayer` is 0x015F6198. These are method-level facts, not proof that the waiting-island character is spawned in the current candidate.

Expanded the next analysis target set to include `GameFacade.LoadMPWaitingGame`, `IsNoWaitingRoomGame`, local-player lookup methods, `ArenaPlayerManager.CreatePlayers`, `PlayerNetwork.InitProperties/OnUpdate`, and Unity local-client spawn callbacks. New native workflow run 52636419231 / run 102 is active. The purpose is to trace the missing transition from matchmaking success to local player creation and identify which branch/required data can leave the waiting island without a character.

No spawn patch has been applied. Preserve protocol and method evidence; do not patch a random player-create call until the expanded method chain is reviewed.


### Settings-page debug entry discovered — 2026-12-30

The 1.39 exported `UISettingView` class has explicit fields named `DebugInfoTab` and `DegbugInfoButton` (original spelling), alongside other settings tabs. This confirms the debug settings entry is part of the normal settings view, not a separate invented overlay. The `UIDebugInfoController` is the panel controller; its `OnUIInit` binds the On/Off toggles and the test-clothing checkbox. The next ARM analysis now targets `UISettingView.OnInit`, `UISettingController.OnUIInit`, and `UISettingController.OnTopTabClick` to determine the exact tab visibility and open route. The local config override is already enabled in the signed candidate, but the settings-page route is not yet confirmed.


### LocalConfig layout independently confirms the debug override bytes

The generated 1.39 type layout now resolves nested `GameConfig.LocalConfig` exactly:
- `debugInfoOverride` — bool at object offset `0x27`
- `debugInfoDisplay` — bool at object offset `0x28`
- `debugSkipRoomCheck` — bool at object offset `0x29`

These offsets match the native `GameConfig.get_DisplayDebugInfo` code, which checks the override byte at 0x27 and reads the display byte at 0x28. This independently confirms that the two JSON keys we now set are the intended local-config override fields, not guessed names. The debug-info setting should therefore resolve to true in the candidate.


### Settings UI type layout confirms the debug panel is integrated

Generated type layout for 1.39 now confirms:
- `UISettingView.DebugInfoTab` is a `GameObject` at offset `0x158`.
- `UISettingView.DegbugInfoButton` (original spelling) is a `UIToggleButton` at offset `0x15C`.
- `UISettingController.m_debuginfoController` is a `UIDebugInfoController` field at offset `0x68`.
- `UIDebugInfoController` inherits `UIBaseController`, whose generic `OpenChildController<T>` method is available.

This confirms the debug page is a child controller owned by the normal settings controller, not an unrelated standalone UI. The pending ARM trace of `UISettingController.OnUIInit`, `UISettingController.OnTopTabClick`, and `UISettingView.OnInit` should reveal whether the local ShowDebugInfo override activates the tab and how the child controller is opened.


### HTTP login route regression coverage expanded — 2026-12-30

The current server test workflow run `52636815397` (run 352) passed 40 tests. This includes route-level handler tests that invoke the real `H._handle` for `/MajorLogin` and `/GetLoginData`, verifying the returned MajorLogin field 10 is the local HTTP base and GetLoginData fields 14/32 are the local main/aux TCP endpoints. This complements the helper-level protobuf tests. The signed candidate run 128 predates the latest GetLoginData route-test-only addition, but its runtime source is unchanged; the additional 40-test run validates the current server source.


### Settings controller disassembly needs inline-pool-aware traversal

The first full-length ARM-state extraction reached `UISettingController.OnUIInit` but Capstone stopped at an inline literal/data pool around 0x01974174, before the later tab/controller setup blocks. The method metadata gives the full body range 0x01973FF4–0x01976B1C; the early output is not enough to conclude that the debug child is absent. The disassembler now enables ARM skip-data with a four-byte skip callback so it can resume at aligned code after literal pools. Fresh run 106 will include the added `_OnUIInit_m__E` and `_OnUIInit_m__F` callbacks and the longer method window.


Correction to closure target interpretation: the resolved `UISettingController._OnUIInit_m__E` calls `GameSettingData.SetHighFPSSetting`, and `_OnUIInit_m__F` toggles the `HighFPS_off` view field. These two callbacks are high-FPS settings logic, not the debug-tab click route. They remain in the method report only as surrounding context. The debug route still needs to be located in the full `OnUIInit` body or another UI event binding.


## 1.39 spawn-path separation: NPC manager vs actual network player — 2026-12-30

The expanded ARM-state artifact `18194840472` resolves several previously missing methods:
- `GameFacade.LoadMPWaitingGame` at `0x015F9470`
- `GameFacade.IsNoWaitingRoomGame` at `0x015FA2B0`
- `GameFacade.GetLocalPlayerOrObServer` at `0x015F6858`
- `GameFacade.GetLocalPlayerOrObserverTarget` at `0x015F6F0C`
- `ArenaPlayerManager.CreatePlayers` at `0x01EFA650`
- Unity networking callbacks `ClientScene.OnLocalClientObjectSpawn` at `0x00EE7ED8` and `ClientScene.OnObjectSpawnFinished` at `0x00EE6870`.

Important correction: `ArenaPlayerManager.CreatePlayers` is not the main local-player spawn routine. Its disassembly obtains the arena NPC suit list, iterates its entries, and ends by calling `ArenaNPCPlayer.CreatePlayer` (`0x01EF93D4`). It appears to populate arena NPCs, not the user's normal network-controlled character. Do not mistake this function for the missing waiting-island avatar fix.

The likely normal player path is Unity's network object pipeline: `ClientScene.OnObjectSpawn`, `OnLocalClientObjectSpawn`, `OnObjectSpawnFinished`, `ClientScene.AddPlayer` / `InternalAddPlayer`, and `NetworkIdentity.SetLocalPlayer`. `GameFacade.CurrentLocalPlayer` is a distinct lookup used by the local-player getters. The current trace now includes these methods plus `NetworkIdentity.isLocalPlayer` and local-player ownership setters. This narrows the next check to whether the waiting-room server stream actually causes a network identity to be spawned and assigned as the local player, rather than whether the NPC manager is populated.

Additional observation: `GameFacade.IsNoWaitingRoomGame` returns true only when the current game-mode field at object offset `0x5C` equals `0x65` (decimal 101). This is a mode-specific no-waiting-room branch; it is not a universal spawn toggle. The current matchmaking-success handler stores the decoded game mode and other notification values into the game context. We must preserve the correct mode value and test the resulting branch.

No spawn code or protocol has been patched yet. Next analysis run adds the exact Unity networking ownership/spawn methods and maps their callers. The key runtime evidence remains whether the server sends the relevant object-spawn/add-player sequence and whether the client marks the spawned identity local.


Correction to the inline-pool fix: enabling Capstone skip-data alone did not resume the long `UISettingController.OnUIInit` method after its embedded literal pool; the report still stopped at 0x019741A8. The next correction is control-flow-aware ARM disassembly: follow direct conditional/unconditional branch targets as separate basic blocks, stop at unconditional branches/returns, and avoid decoding unreachable literal-pool bytes. The new helper is committed at `a25d0b6bd27cc32c11eb8b7490eb796daf78879c`; fresh run 108 will validate it. Do not treat the previous skip-data artifact as complete.


Additional narrowing from the first complete `UISettingController.OnTopTabClick` method: it handles the standard settings tab button offsets (including 0x140, 0x144, 0x148, 0x14C, 0x154, and 0x164) but does not read the debug button at 0x15C or DebugInfoTab object at 0x158. Therefore the debug entry is not handled by this generic top-tab method; its open/visibility path must be in `OnUIInit` or a separate event/child-controller binding.


## Unity network-spawn disassembly expansion — 2026-12-30

The next analysis target list now explicitly includes `ClientScene.OnObjectSpawn`, `ClientScene.AddPlayer` overloads, `InternalAddPlayer`, `NetworkIdentity.SetLocalPlayer` / `SetNotLocalPlayer`, `isLocalPlayer`, and NetworkServer player-assignment methods. This corrects the earlier gap where method names appeared in the investigation notes but were not actually selected for disassembly. Source commit: `def252669495731bdfb80dd8249d2ac0950a0959`; CI run 109 (`52638363194`) is resolving the expanded list.

Server-path review also confirms the current match flow is staged: a TCP cmd=3 match-start request selects a captured mode-specific TCP notification schedule; that request records the pending mode by client IP. A subsequent UDP hello or cmd=100 selects the matching embedded UDP stream. PvP starts with the waiting-island stream and advances to battle only after the waiting stream replay completes; PvE uses its direct stream. This describes the server's current replay logic, not proof that the client successfully spawns the local avatar. The next correlation must map actual UDP replay records to the Unity network spawn/ownership callbacks and verify whether a local player identity is assigned.


## Disassembler correction and MajorLogin fail-closed guard — 2026-12-30

Review of spawn-analysis artifact `18194106776` exposed a tooling defect: the ARM control-flow walker stopped at the first PC-relative `ldr`, treating a normal literal-pool load as a method exit. That left large spawn methods represented by only their prologue and prevented meaningful call-chain analysis. The premature stop was removed in commit `898b0c1ede5a4ae30d9208581756f636eaa4ed12`; a fresh native-analysis run `52639057298` is rebuilding the artifact. Earlier zero direct-call xref counts from artifact `18194106776` are therefore not evidence that the methods are disconnected.

A separate login hardening change now fails closed: if `/MajorLogin` cannot rewrite `MajorLoginRes.server_url` field 10 to the local HTTP endpoint, the handler returns HTTP 502 instead of silently returning the captured response with a possible public endpoint. Regression test added in commit `918ba49bfbc57c5df7395043ba3df0bc37d2f7ae`; protocol test run `52639157226` completed successfully. Candidate build run `52639157132` is packaging this change, but no runtime login success is implied.


## Captured waiting-stream inventory — 2026-12-30

Inspected generated capture artifact `139-mode-capture-data` (`18194326520`) at raw UDP-record level. Classic BR waiting stream contains 4,681 records over 32,734 ms; Clash Squad waiting contains 2,349 over 32,386 ms. Their battle streams contain 47,798 records over 414,767 ms and 33,553 over 455,778 ms respectively. Both waiting captures include cmd 100 as the initial match packet and then many repeated cmd 1001 / 500 / 1000 / 1011 records, plus smaller groups including 104 and 105. These are observed numeric command IDs only; payloads are not yet decoded into Unity object-spawn semantics. This confirms the embedded replay has substantial waiting-room traffic, but it does not prove it includes the correct local-player spawn/ownership event. Correlation is pending the corrected full-method disassembly and protocol decoding.


## Character-spawn implementation entry point identified — corrected metadata reading — 2026-12-30

The corrected full-method disassembly artifact `18195565234` and its IL2CPP metadata identify the actual generic spawn-payload method as **`ClientScene_ApplySpawnPayload` at `0x00EE27BC`**, with signature `ApplySpawnPayload(NetworkIdentity, Vector3, Byte[], NetworkInstanceId, GameObject)`. This was previously misattributed to `PlayerSetup_CmdCreateChar`; that attribution was wrong and is corrected here.

The separate `PlayerSetup` chain is also relevant: `PlayerSetup_OnStartLocalPlayer` is at `0x01B61688` and calls `PlayerSetup_CallCmdCreateChar` at `0x01B61748`. `PlayerSetup_CmdCreateChar` at `0x01B619F0` has signature `CmdCreateChar(String, UInt32)` and its first instruction branches to `PlayerSetup_CallRpcCreateChar` at `0x01B619F4`; it is not the ApplySpawnPayload routine. The next disassembly pass adds the ClientScene payload method and the PlayerSetup command/RPC wrappers, including `PlayerSetup_RpcCreateChar`, `InvokeCmdCmdCreateChar`, `InvokeRpcRpcCreateChar`, and `UMAFinished` (commit `699faeb731eb0735c073753789a443ed82cf2b47`).

`ClientScene_OnLocalClientObjectSpawn` calls `NetworkScene_GetNetworkIdentity` (`0x00EE5194`) and branches into a follow-up handler when a matching identity is found; `ClientScene_OnObjectSpawnFinished` also contains ownership-check logic. The next task is to inspect `ClientScene_ApplySpawnPayload` and `ClientScene_CheckForOwner`, then map their expected network message payloads to decrypted captured UDP structures. No spawn patch has been applied, and no local-avatar spawn success is claimed.


## Decrypted UDP command inventory and runtime trace correction — 2026-12-30

Analyzer workflow `52640130621` completed successfully and produced artifact `18194234669`. It extracted the 16-byte match secret from each mode's TCP matchmaking notification and successfully TEA-decrypted/checksummed all selected captured UDP commands across BR, Clash Squad, and PvE: zero decode errors in every phase. In the PvP waiting captures, cmd 101 is present near the initial handshake; cmd 104 and cmd 105 recur heavily (Classic BR: 1,000 and 350 packets; Clash Squad: 60 and 32). Their payloads mostly do not parse as protobuf, so these IDs remain opaque game-message candidates rather than confirmed player-spawn commands. The report emits only lengths, hashes, command counts, and safe protobuf shapes; no payload bytes or token values.

The Frida probe is now being corrected to match the actual binary instruction state: 1.39 methods disassemble as ARM-state, so hooks must use aligned raw RVAs, not Thumb-bit-adjusted addresses. It now traces `ClientScene.ApplySpawnPayload`, `CheckForOwner`, `OnOwnerMessage`, `NetworkIdentity.SetLocalPlayer`, `OnStartClient` / `OnStartAuthority`, and the `PlayerSetup` Cmd/Rpc character-creation chain. The probe also tracks all 98 UDP command IDs observed in the retained captures, allowing runtime handler registrations to identify which message handlers correspond to cmd 104/105 and other waiting traffic. Commits `ca9b1cfd1d9d2ca9582316699c83a1c41cd829a7` and `f77e4e024e62863093bf9b9c2ac32d4b7aab861f` contain these probe changes; CI syntax validation is pending.


## Confirmed Unity local-player ownership chain — 2026-12-30

Full disassembly artifact `18195960807` resolves the critical client-side sequence:

- `ClientScene_ApplySpawnPayload` (`0x00EE27BC`) validates the supplied `NetworkIdentity`, applies the spawn transform, registers the object through `ClientScene_SetLocalObject`, and, when the scene is ready, invokes `NetworkIdentity_OnStartClient` followed by `ClientScene_CheckForOwner`.
- `ClientScene_OnObjectSpawnFinished` likewise calls `NetworkIdentity_OnStartClient` and then `ClientScene_CheckForOwner` for the spawned identity.
- `ClientScene_CheckForOwner` (`0x00EE3240`) compares the identity's owner/controller information against the client's local-player controller list. On a match it calls `NetworkIdentity_SetLocalPlayer` (`0x00EEC710`) and then `ClientScene_InternalAddPlayer` (`0x00EDBDE0`).
- `ClientScene_OnOwnerMessage` (`0x00EEBF80`) is an alternate ownership path: it resolves the referenced `NetworkInstanceId` with `NetworkScene_GetNetworkIdentity`; when found it calls `NetworkIdentity_SetLocalPlayer` and `ClientScene_InternalAddPlayer`.
- `NetworkIdentity_SetLocalPlayer` sets `isLocalPlayer` at object offset `0x2C`, stores the player-controller ID at `0x38`, and dispatches local-player callbacks. `PlayerSetup_OnStartLocalPlayer` (`0x01B61688`) is one such callback; it starts the `PlayerSetup` CmdCreateChar path. `PlayerSetup_RpcCreateChar` (`0x01B61C70`) is the character-creation RPC, and `PlayerSetup_UMAFinished` (`0x01B61FEC`) is a later avatar-generation callback.

This establishes the prerequisite chain: a valid spawned identity plus matching owner/controller assignment (or a resolvable owner message) is required before the PlayerSetup local-player character creation callback can run. The current captured UDP replay has not yet been mapped to these exact Unity messages, so the missing owner/spawn event is still a hypothesis to verify—not a patch target yet. The updated Frida probe now records these callbacks and all observed UDP handler registrations, with ARM-state-correct hook addresses.


## Unity UNet system-message registration map and Smokey reuse scope — 2026-12-30 (corrected IDs)

The full native disassembly of ClientScene.RegisterSystemHandlers (0x00EE00B0) confirms that 1.39 registers Unity UNet system-message handlers using these numeric IDs. Names are cross-checked against Unity's legacy HLAPI message table; numeric IDs are loaded directly before NetworkClient.RegisterHandlerSafe:

- 1 ObjectDestroy
- 2 Rpc
- 3 ObjectSpawn
- 4 Owner
- 7 SyncEvent
- 8 UpdateVars
- 9 SyncList
- 10 ObjectSpawnScene
- 12 SpawnFinished
- 13 ObjectHide
- 15 LocalClientAuthority
- 40 Animation
- 41 AnimationParameters

Correction: the previous note incorrectly assigned names to IDs 4, 7, 8, 10, 12, 13 and 15. The correct legacy table identifies 4 as Owner, directly relevant to local-player ownership. Some IDs are registered twice for distinct local/remote-client paths. These are Unity UNet system-message IDs, not the game's UDP command IDs 104/105. Do not equate them or assume one-to-one packet mapping. The Frida probe records registration IDs and handler delegate pointers; next correlate incoming Spawn (3), Owner (4), SpawnFinished (12), and Rpc (2) callbacks with NetworkIdentity and PlayerSetup hooks.

The user's clarified strategy is to keep 1.39's original visual/client identity (2019 lobby, cloudy pink-blue skybox, UI/font, first Clash Squad, Zombie PvE) and convert/reuse functional server logic from Smokey 2022 wherever protocol-compatible. This does not authorize replacing the 1.39 client or importing 2022 protocol IDs/framing. The existing branch remains the 1.39 runtime path. A new reference extraction pass includes Smokey's TCP matchmaker/room/CS modules, profile/auth/rank persistence, inventory/store, Gacha, rewards, daily ranking, Fire Pass quest, and match-history handlers. These are candidates for domain-logic reuse only after their 2022 message schemas are mapped to 1.39's captured/exported protocol.

The source archive inventory contains no obvious standalone bot/NPC implementation file by name. Bot-match behavior must be located by searching the actual room/match source and capture/native behavior; it is not assumed to be a drop-in module. The next deliverable remains the 1.39 waiting-island local-player trace, then a PC-kit persistence test, then bot match lifecycle—using Smokey's state and room lifecycle logic where compatible.


## Smokey functional modules mapped for conversion — 2026-12-30

Expanded the CI source-extraction scope beyond login/mode selection to include the Smokey 2022 modules that contain reusable domain behavior: TCP matchmaker, room lifecycle and CS advanced settings; fleet routing; match settlement; SQLite account/profile/rank/level persistence; economy/wallet/backpack; store purchases; Luck Royale/Gacha; daily attendance, activity, Elite Pass, mail and match-history handlers. These are being inspected as logic references, not copied wholesale. The 1.70 protocol definitions, ports, cryptographic framing and item IDs remain version-specific and are not imported into the 1.39 client path.

The first source pass shows Smokey's Node matchmaker is a human-player queue with configurable minimum-player and timeout thresholds, while custom-room start reuses the same match token/fleet helpers and pushes a MatchmakingSussNtf to each member. This is a useful lifecycle pattern for 1.39 mode/match handling. However, a standalone bot/NPC implementation has not been found in the Node source archive; bot simulation may live in the embedded native match-server binary or the game client. We must inspect that separately before claiming Smokey supplies a directly portable bot engine.

For the 1.39 waiting-island gate, the key correction is now explicit: Unity UNet system message ID 4 is Owner (not UpdateVars), and ID 3 is ObjectSpawn. The disassembly confirms both are registered in ClientScene.RegisterSystemHandlers. The next trace must prove whether incoming Owner(4) and ObjectSpawn(3) reach the client and whether they cause SetLocalPlayer -> InternalAddPlayer -> PlayerSetup.OnStartLocalPlayer. This remains the immediate priority; account persistence and bot match are the next milestones, not parallel distractions.


## Exact Owner/Spawn wire-schema extraction queued — 2026-12-30

A further metadata pass found the concrete Unity message types that were missing from the earlier method set: `OwnerMessage.Deserialize` at `0x00F3616C`, `OwnerMessage.Serialize` at `0x00F361AC`, `ObjectSpawnMessage.Deserialize` at `0x00F35DD4`, and `ObjectSpawnMessage.Serialize` at `0x00F35EB8`. The 1.39 `ClientScene.OnOwnerMessage(NetworkMessage)` handler is at `0x00EEBF80`; `ClientScene.OnObjectSpawn(NetworkMessage)` is at `0x00EE371C`. The next disassembly job now includes these serializers/deserializers plus `NetworkReader.ReadNetworkId` and `ReadInt16` so we can recover the exact field order and byte layout rather than guess from generic Unity documentation (commit `79989c7cc39cff1d666a9af6950cadd5678630a1`). This is the direct route toward Claude's requested checkable Owner/Spawn message result. No fabricated reply bytes are being supplied before this analysis.


## Smokey bot engine confirmed in native match-server — 2026-12-30

The native string scan of both Smokey 2022 APK ABIs completed successfully (artifact `18198679888`). This resolves the earlier uncertainty: bot logic is not in the Node.js matchmaker/room source; it is inside the embedded Go `libmatchserver.so`. Its retained Go strings include `MATCH_BOT: filled the opponent with a bot`, `MATCH_BOT: no players found`, `cmd=101 BOT ...`, and source paths `libmadoka/match-server/message/training.go` and `libmadoka/match-server/training.go`. It also contains training-mode command/spawn strings. So the suggested Smokey bot-engine reuse is a real lead, not rubbish—but its 1.70 wire protocol and internal entity model still need conversion to 1.39.

Next targeted step: extract the native match-server from the Smokey APK and use Go's build-info/pclntab tooling (`go version -m`, `go tool nm`, and selected `go tool objdump`) to recover bot/match/training function names and call paths. This is relevant to milestone 3, but the immediate milestone 1 remains 1.39's exact OwnerMessage/ObjectSpawnMessage serializer schema and runtime local-player trace. No 1.70 bot command IDs are being transplanted into 1.39.


## Cross-version cmd=101 bot-spawn lead — hypothesis only — 2026-12-30

The Smokey native match-server string scan surfaced `cmd=101 BOT ...` and `MATCH_BOT` entity-spawn/fallback messages. Separately, the 1.39 decrypted BR waiting capture contains 50 cmd=101 records (and the Clash Squad waiting capture contains 6), with large payloads around 560–586 bytes. This is an interesting possible cross-version match: cmd 101 may carry player/bot entity records in both clients. It is **not confirmed** that the 1.39 cmd=101 handler has the same schema or semantics as Smokey 1.70. The next comparison will use Smokey's `cmd_map.json`/`udp_cmds.txt`, the 1.39 runtime `NetworkMessageDispatcher` registration trace, and the exact 1.39 payload handler. No command payload is copied between versions until the schema is proven.


## 1.39 OwnerMessage wire schema decoded — 2026-12-30

The new disassembly artifact `18199259683` resolves the Owner message body exactly at the field level:

- `OwnerMessage.Deserialize` (`0x00F3616C`) reads two `NetworkReader.ReadPackedUInt32` values in order.
- The first is stored as `netId` at message-object offset `0x08` (`NetworkInstanceId`).
- The second is stored as a 16-bit `playerControllerId` at message-object offset `0x0C`.
- `OwnerMessage.Serialize` (`0x00F361AC`) writes those same two values in the same order through `NetworkWriter.WritePackedUInt32`.
- The system message ID is `4` (`Owner`), registered by `ClientScene.RegisterSystemHandlers`.

Therefore the logical Owner(4) payload is **packedUInt32(netId) followed by packedUInt32(playerControllerId)**. The exact packed integer byte encoding is the next tiny disassembly target (`ReadPackedUInt32` / `WritePackedUInt32`), and the runtime Frida probe now logs the parsed netId/controller pair without exposing raw buffers. `ObjectSpawnMessage.Deserialize` also confirms its first field is a packed netId at object offset `0x08`; the remaining spawn fields are still being mapped. This is a real protocol milestone, but no match reply bytes are invented without the actual runtime netId/controller values and packed encoding.


## 1.39 ObjectSpawnMessage fields decoded — 2026-12-30

The same artifact `18199259683` also resolves the ObjectSpawn message layout from its serializer/deserializer call targets:

1. `netId`: packed UInt32, stored at message-object offset `0x08`.
2. `assetId`: `NetworkHash128` (16 bytes), offset `0x0C`.
3. `position`: `Vector3` (three floats), offset `0x1C`.
4. `payload`: length-prefixed byte array via `ReadBytesAndSize`, pointer at offset `0x28`.
5. `rotation`: `Quaternion` (16 bytes), offset `0x2C`; the deserializer reads it when at least 16 bytes remain, while the serializer writes it.

This is now enough to recognize a real Unity ObjectSpawn message structurally once its enclosing transport frame is located. The Frida probe has been extended to log parsed spawn netId, position and payload length, without dumping the payload. The Owner(4) message separately supplies the local controller assignment. Expected successful order is therefore spawn/register identity -> OnStartClient -> owner assignment/CheckForOwner -> SetLocalPlayer -> InternalAddPlayer -> PlayerSetup.OnStartLocalPlayer. Still need packed-UInt32 byte encoding and capture/runtime correlation before constructing a server reply.


## PlayerSetup requires a client Command -> server RPC round-trip — 2026-12-30

The recovered 1.39 PlayerSetup methods show that ownership alone is not the whole character spawn:

- `PlayerSetup.OnStartLocalPlayer` (`0x01B61688`) obtains the local player's saved-character string and avatar ID, then calls `PlayerSetup.CallCmdCreateChar` (`0x01B61748`).
- `CallCmdCreateChar` checks client/server state and serializes the string plus UInt32 avatar ID before calling Unity `NetworkBehaviour.SendCommandInternal` (`0x00EF4C7C`).
- The server-side generated command entry is `PlayerSetup.CmdCreateChar` (`0x01B619F0`); its body routes to the generated RPC-send wrapper.
- `PlayerSetup.CallRpcCreateChar` (`0x01B619F4`) sends the same saved-character string and avatar ID via `NetworkBehaviour.SendRPCInternal` (`0x00EF5180`).
- The client receives `PlayerSetup.RpcCreateChar` (`0x01B61C70`), after which `PlayerSetup.UMAFinished` (`0x01B61FEC`) handles the later avatar-generation completion path.

This means a valid match server must support more than ObjectSpawn(3) and Owner(4): it must accept the PlayerSetup CmdCreateChar command and return RpcCreateChar, with the exact Unity command/RPC hash and payload encoding. The next native pass now includes `SendCommandInternal`, `SendRPCInternal`, the command-name hash helpers, and `String.GetHashCode` to recover that wire contract. The runtime probe already watches OnStartLocalPlayer, RpcCreateChar and UMAFinished. Do not patch only the Owner packet and call the avatar spawn fixed.


## ARM conditional-branch decoder correction — 2026-12-30

The packed-UInt32 disassembly exposed one more analysis-tool issue: Capstone names ARM conditional branches such as BLS/BLE/BLT with mnemonics beginning `bl`, and the walker incorrectly treated them as calls instead of following their branch targets. Fixed in commit `ef42ecf272609043b9b919b5baebc38d78b66dbb`: only exact `bl`/`blx` mnemonics are now treated as calls. The previous `ReadPackedUInt32` output omitted a conditional block, so its final decode path is not yet accepted. A fresh disassembly is required before publishing the complete packed-integer encoding. The writer-side code already shows the prefix families, but the decoder must be cross-checked against them.


## Smokey command map confirms cmd=101 is PlayerJoin — 1.39 capture correlation strengthened — 2026-12-30

The extracted Smokey 1.70 `protocol/udp_cmds.txt` identifies the opening game commands explicitly: `100 = RUDP_JOIN_MATCH`, `101 = RUDP_PLAYER_JOIN`, `102 = RUDP_PLAYER_QUIT`, `103 = RUDP_MATCH_END`. It also names `150 = RUDP_NOTIFY_AI_INFO`, `238 = RUDP_SYNC_AI_SKILL`, and `239 = RUDP_SYNC_AI_DEATHEXPLOSION`. The native Go match-server logs `cmd=101 BOT ...` when creating/filling a bot entity, so bot creation is carried through the normal PlayerJoin command path, not a separate bot-only command.

This strengthens the 1.39 correlation: its captured BR waiting stream contains exactly 50 cmd=101 records; CS waiting contains 6. BR battle contains 50, CS battle 10. Both modes also have cmd=100 match-join records, and BR battle includes cmd=102 player-quit records. The 1.39 captures show no 238/239, while cmd=150 appears only twice in BR battle. This is compelling evidence that 1.39 cmd=101 is likely the same PlayerJoin family, but its payload schema and bot flag still need verification against the 1.39 client handler. The next analysis correlates the `NetworkMessageDispatcher.RegisterHandler` call sites and cmd=101 runtime delegate to the 1.39 PlayerJoin message type. We can then use Smokey's bot roster/fill behavior as a logic reference while encoding the actual 1.39 message.


## Smokey Go bot engine functions recovered from stripped .gopclntab — 2026-12-30

The initial GoReSym attempt failed because this Smokey binary reports Go 1.27.0 and the external parser returned `no valid pclntab found`. This was not a loss of metadata: both ARM64 and ARMv7 ELF files retain a `.gopclntab` section. A direct test using Go's own `debug/elf` + `debug/gosym` standard-library parser recovered 17,129 function entries from the ARM64 binary, including source file paths and line numbers. The CI helper `tools/go_pclntab_dump.go` now automates that route.

The recovered native match-server inventory confirms full bot simulation modules, not just bot placeholders:

- BR: `spawnBRBots`, `sendBRBotJoinsTo`, `sendBRBotEquipsTo`, `stepBRBots`, `relayBRBots`, `brBotLootTarget`, `findBRBotTarget`, pathing/locomotion, combat movement, vehicles, gloo, skills, drops and retirement (`br_bots.go`, `br_bot_loot.go`, `br_bot_styles.go`, `br_bot_drop.go`, `br_world_nav.go`).
- Clash Squad: `spawnCSBots`, `sendCSBotJoinsTo`, `sendCSBotEquipsTo`, `stepCSBots`, `relayCSBots`, round reset, equipment, death loot, route assignment, locomotion, combat and gloo (`cs_bots.go`).
- Training: `initTrainingBots`, `sendTrainingBotJoinsTo`, `stepTrainingBots`, training pathing/aiming/combat (`training_bots.go`).
- Match lifecycle/results: `PlayerJoin` serializer (`message/playerjoin.go`), `JoinMatchFinished`, `computeMatchRankPoints`, `publishResult`, `writeLocalResult` (`results.go`).

This confirms Smokey 2022 contains reusable BR, CS and training bot behavior. The fastest viable conversion is now clearer: reuse its roster/fill, bot state machine, navigation/combat and result/progression logic as references; reimplement the network output through 1.39's actual `PlayerJoin`/entity messages and captured command schemas. Do not drop the 1.70 native binary or command map directly into the 1.39 build. The 1.39 `cmd=101` PlayerJoin-family correlation remains strong but still requires 1.39 handler/schema confirmation.


## 1.39 packed UInt32 byte encoding and Owner body helper — 2026-12-30

The corrected ARM disassembly confirms the exact packed-UInt32 format used by OwnerMessage:

- `0x00..0xF0`: one literal byte.
- `0xF1..0x8EF`: two bytes: prefix `0xF1 + ((value - 0xF0) >> 8)`, then the low byte of `value - 0xF0`.
- `0x8F0..0x18EF`: `F9`, then the low/high bytes of `value - 0x8F0`.
- `0x18F0..0xFFFFFF`: `FA`, then three little-endian value bytes.
- `0x1000000..0xFFFFFFFF`: `FB`, then four little-endian value bytes.

Added `tools/unet_139_wire.py` with encoder/decoder and `encode_owner_message_body(net_id, player_controller_id)`. Added boundary-vector and Owner body tests in `tools/test_unet_139_wire.py`; the protocol workflow now runs them. Example only: `Owner(4)` body for `netId=1`, `playerControllerId=0` is `01 00`. That is the serialized body, not the complete transport frame; the outer frame still must be mapped. Negative Int16 controller IDs are sign-extended to UInt32 for writing and truncated back to Int16 on read.

The Frida probe now watches `PlayerSetup.CallCmdCreateChar` and `CallRpcCreateChar`, logs packed UInt32 values written during those calls, logs the command/RPC method names and channel, and records incoming `NetworkServer.OnCommandMessage` / `ClientScene.OnRPCMessage`. This will reveal the actual command hash and client/server round-trip when the probe is run against a 1.39 client. Saved-player contents remain unlogged.


## 1.39 PlayerJoin handler identified in the client — 2026-12-30

The exact 1.39 IL2CPP metadata contains a game-specific handler named `RobotClient_GameBase.OnMsgPlayerJoin` at `0x0240234C`, with message type `i_u0080u0080tuP`. The same class exposes `OnMsgJoinMatchRes` (`0x02402158`), `OnMsgPlayerDead` (`0x0240259C`), `OnMsgBattleStart` (`0x024026B0`), and `OnMsgMatchEnd` (`0x024027F8`). This is much stronger than inferring PlayerJoin solely from Smokey: 1.39 itself has a dedicated PlayerJoin handler. The 1.39 capture's 50 BR / 6 CS cmd=101 waiting records now have a concrete client-side handler candidate.

The disassembler and type-layout extractor now include these five methods and their obfuscated message classes. Frida now hooks them alongside `NetworkMessageDispatcher.RegisterHandler`, so the next device trace can correlate exact RUDP command registration -> handler invocation -> message object. The exact numeric command mapping is still to be confirmed from registration call sites/runtime; do not yet state that cmd 101 is definitively the PlayerJoin handler. This is the direct bridge between Smokey's `RUDP_PLAYER_JOIN`/bot-fill logic and 1.39's own message pipeline.


## 1.39 RUDP registration/send path added to trace — 2026-12-30

The 1.39 metadata also exposes `RobotClient_GameBase.Send(UInt32, UDPClientMessageBase, Byte)` at `0x02401E60`, plus `Start` (`0x02401354`), `OnConnected` and `OnDisconnected`. The disassembler now includes the GameBase constructor/start/send/lifecycle methods, where the cmd-to-handler registrations are expected to be initialized. Frida now logs outgoing RUDP command numbers and flags, and connection lifecycle events, in addition to the five receive handlers. This should let us verify the exact cmd=101 -> `OnMsgPlayerJoin` mapping and observe whether the local server's response causes the client to construct/own the local identity.


## Go pclntab extraction CI verified for both Smokey ABIs — 2026-12-30

The CI artifact `18200517903` confirms the new standard-library parser works on both embedded match-server libraries: ARM64 recovered 17,129 Go function entries; ARMv7 recovered 17,258. Both expose 105 source-file paths, including the full `libmadoka/match-server` tree. The report includes function address ranges, names, source files and line numbers, so the bot/CS/training/result routines can be selected reproducibly without the ELF symbol table. The extracted binaries are retained only inside the research artifact; no native 1.70 code has been inserted into the 1.39 APK.


## Caution on the RobotClient PlayerJoin handler — 2026-12-30

The new `RobotClient_GameBase.OnMsgPlayerJoin` disassembly shows that its final action calls `StressTestMatch.AddPlayer`, and it only reaches that path when a `StressTestMatch` object is present. This may be an internal stress-test/robot-client handler rather than the normal live match player's spawn path. It remains a useful candidate for mapping cmd=101 and understanding the message object, but it is **not yet accepted as the production local-player spawn handler**. The type-layout pass now also extracts `RobotClient_GameBase`, `RobotClient`, `StressTestMatch`, and the nested PlayerJoin message types to establish whether this code is optional test infrastructure. Keep the primary spawn proof anchored on Unity ObjectSpawn(3) + Owner(4) + NetworkIdentity.SetLocalPlayer + PlayerSetup.OnStartLocalPlayer.


## RobotClient test-network registration table recovered — 2026-12-30

`RobotClient_GameBase.Start` (`0x02401354`) statically registers message IDs `100`, `103`, `101`, `107`, and `110` through the generic `NetworkClient.RegisterHandler` instance at `0x01BACCA8`. The third registration is ID `101`, and the class has `OnMsgPlayerJoin` at `0x0240234C`, making the cmd=101/PlayerJoin correlation plausible. However, `OnMsgPlayerJoin` only forwards the decoded player ID and position to an optional `StressTestMatch` object; if that object is absent, it returns without normal player creation. This strongly suggests the RobotClient path is test/stress instrumentation, not proof of the production game client's spawn path. Frida now hooks the exact generic registration call so we can see whether this subsystem is active at runtime. Continue to prioritize the Unity UNet ObjectSpawn/Owner -> local player -> PlayerSetup chain for actual avatar creation.


## 1.39 custom RUDP dispatcher separated from Unity UNet — 2026-12-30

The metadata distinguishes two layers that must not be mixed:

- Unity HLAPI system messages: `ClientScene.RegisterSystemHandlers` registers IDs such as ObjectSpawn(3), Owner(4), Rpc(2), and SpawnFinished(12).
- Game-specific RUDP commands: `NetworkMessageDispatcher.GetCmdType(UInt32)` (`0x021FA254`) maps a command number to its message type, and `NetworkMessageDispatcher.Invoke(UInt32, Object)` (`0x021FA324`) dispatches the decoded object. Generic registration entry points are `NetworkClient_1.RegisterHandler` (`0x01BACCA8`) and `NetworkMessageDispatcher.RegisterHandler` (`0x01BACD10`).

This is the correct route to prove the cmd=101 PlayerJoin mapping: trace the custom RUDP registration (command -> delegate/message type), then `GetCmdType` and `Invoke`, separately from Unity's system message IDs. Frida now hooks all three custom dispatcher stages and logs command numbers/type pointers. The RobotClient registration table is only a stress-test candidate; the custom dispatcher is the broader production message path under investigation. The type-layout and disassembly passes now include `NetworkMessageDispatcher`, `NetworkClient_1`, and Unity `NetworkMessageHandlers` for this distinction.


## 1.39 cmd=101 PlayerJoin message type layout identified — 2026-12-30

The 1.39 message class `i_u0080u0080tuP` is confirmed as the parameter type of `RobotClient_GameBase.OnMsgPlayerJoin`. It derives from `UDPClientMessageBase` and contains three top-level fields: `x_ya_u0080F` at offset `0x08`, a UInt32 at `0x0C`, and `NaLeUvx` at `0x10`. The nested `x_ya_u0080F` contains a 64-bit player identifier, UInt32, string name, a three-int `My_x_u0081o` structure, another nested structure, lists, flags and additional metadata. `NaLeUvx` contains multiple UInt32s, lists of UInt32s, and strings—likely player equipment/appearance state. This is the actual 1.39 RUDP PlayerJoin object, not the Unity UNet ObjectSpawn message.

The exact serializer/deserializer entry points are now added to the native disassembly pass: `i_u0080u0080tuP.Serialize/UnSerialize`, `x_ya_u0080F.Serialize/UnSerialize`, `NaLeUvx.Serialize/UnSerialize`, and `My_x_u0081o.Serialize/UnSerialize`. Their field order and primitive encoding will let us compare 1.39's cmd=101 payload with Smokey's 1.70 `RUDP_PLAYER_JOIN` and adapt bot player records without importing 1.70 bytes. The production dispatcher mapping still needs confirmation through the call-site xrefs/runtime hook; the RobotClient registration candidate is stress-test-only.


## 1.39 PlayerJoin nested field layout cross-checked against native serializers — 2026-12-30

The spawn-method inspection workflow produced artifact `18202925144` (workflow `52657445654`, source commit `8ca2be5894b94d4672213e9163592f67473d8d61`). Its exact 1.39 Il2CppInspector type declarations and ARM32 disassembly independently confirm the nested PlayerJoin structure:

- `i_u0080u0080tuP`: `x_ya_u0080F` at +0x08, UInt32 at +0x0C, `NaLeUvx` at +0x10.
- `x_ya_u0080F`: UInt64 player identifier (+0x08), UInt32 (+0x10), string (+0x14), `My_x_u0081o` (+0x18), `klifV_T` (+0x1C), bool/byte flags (+0x20..0x22), list (+0x24), then additional byte/UInt32/UInt16/bool/string metadata through +0x58.
- `My_x_u0081o` is exactly three Int32 fields at +0x08, +0x0C and +0x10. Its native Serialize/UnSerialize routines read/write those three values in that order.
- `NaLeUvx` contains two leading UInt32s, two UInt32 lists, further UInt32/string fields, a bool, another UInt32 list and trailing fields through +0x54. Its full serializer/deserializer is present in the artifact; semantic meanings and every wire field's exact order still need a dedicated extraction pass.

The top-level serializer/deserializer and nested serializers call the 1.39 `UDPClientMessageBase` primitive readers/writers (ReadInt32, ReadUInt32, ReadUInt64, ReadString, ReadBoolean, and corresponding writer virtuals). This is now a concrete type-and-method map, but not yet a complete byte-for-byte PlayerJoin encoder: virtual dispatch slots and the exact field sequence for the larger nested records still need to be resolved. Do not synthesize a cmd=101 payload from field offsets alone.

The production-vs-stress-test distinction remains: `RobotClient_GameBase.OnMsgPlayerJoin` consumes this message type but routes to optional `StressTestMatch.AddPlayer`; it is not accepted as the live gameplay spawn callback. The latest current branch HEAD at this checkpoint is `bb5fa157f117833fffa9f55a1991f0cd0d70a1a6`; protocol regression workflow `52657475339` (run 439) completed successfully on that exact HEAD. Spawn-inspection artifact `18202925144` was produced from its immediately preceding inspection commit, not the latest HEAD. No device-side spawn result is claimed.

Next: resolve the serializer virtual slots against `UDPClientMessageBase`'s method table, produce an ordered field/type wire schema for all four nested classes, then correlate the custom RUDP dispatcher registration and live handler before implementing any bot/player record. Keep Unity HLAPI ObjectSpawn(3)/Owner(4) and game-specific RUDP cmd=101 as separate protocol layers.


## Product direction reaffirmed: convert/reuse Smokey logic for the 1.39 experience — 2026-12-30

The target is explicitly a playable, first-install 1.39 offline restoration, not a broken-feature port or a ground-up rewrite. Preserve 1.39's identity (cloudy/pink-blue waiting-island skybox, older UI/font/main menu, first-era Clash Squad and Zombie PvE / Death Uprising route) while using Smokey 2022 as the implementation/behavior reference wherever compatible. Reuse its proven server-side logic and workflows conceptually, then adapt message schemas, state, assets and client integration to 1.39. Do not copy 1.70 packets/native binaries blindly, and do not replace 1.39 presentation with 2022's brighter modern presentation.

Smokey research already recovered the Go match-server source map for both ABIs (17,129 ARM64 and 17,258 ARMv7 function entries; 105 source paths), including BR bot fill/joins/equipment/AI/pathing/combat/loot/retirement, CS bot/round/equipment/combat routines, training bot routines, and result/rank settlement. Its command map labels 100 JOIN_MATCH, 101 PLAYER_JOIN, 102 PLAYER_QUIT, 103 MATCH_END, plus later AI commands. This is a valuable conversion map, not a completed 1.39 implementation. The 1.39 cmd=101 candidate remains subject to live registration/handler confirmation; the RobotClient handler is not accepted as the production spawn route.

Priority stays on the critical path, in this order:
1. Make first-install guest registration/login and persistent local profile work (nickname, avatar, currency/inventory/equipment state).
2. Make the 1.39 waiting-island local character spawn and camera ownership work; prove the callback chain in trace, not just a packet guess.
3. Start a BR match with Smokey-derived bot roster/AI behavior translated through verified 1.39 message types; finish death/placement/results and return to lobby.
4. Bring up CS round flow and bot teams using the same compatibility discipline.
5. Restore profile progression/rewards/missions/currency and collection/gacha/incubator/weapon skins as real persisted account state, not UI-only stubs.
6. Preserve and restore the separate Zombie PvE / Death Uprising mode. Training is a useful optional later addition, not a reason to delay the unique 1.39 modes.

Claude's three suggested checks are accepted only as milestone shapes (spawn trace, saved new-account state, bot match with results). Its request for exact packet bytes is not an instruction to invent them: only publish bytes after the 1.39 serializer and framing are proven. A PC test kit may validate the local server during development, but the intended final runtime remains standalone/offline with no PC server dependency.

No user installation is requested at this stage. No new device-side feature is claimed by this direction update.


## Smokey bot/result function entry points extracted for both ABIs — 2026-12-30

Downloaded and inspected the successful Smokey reference-analysis artifact `18201925932` (workflow run `52655502619`). The report contains the embedded ARM64 and ARMv7 `libmatchserver.so` files and the Go pclntab function maps. This provides reproducible function RVAs and source-file/line mappings even though `go tool nm` returned no useful symbols. The following are Go function entry RVAs from the embedded libraries, not process runtime addresses; add the library load base only when doing runtime instrumentation.

| Smokey subsystem | ARM64 RVA | ARMv7 RVA | Source |
|---|---:|---:|---|
| PlayerJoin serializer | 0x00AE36C0 | 0x00AFB39C | message/playerjoin.go:162 |
| BR bot spawn/fill | 0x00B006C0 | 0x00B2791C | br_bots.go:320 |
| BR bot joins to clients | 0x00B014B0 | 0x00B28B30 | br_bots.go:480 |
| BR bot equipment sync | 0x00B016C0 | 0x00B28D34 | br_bots.go:496 |
| BR bot movement/AI tick | 0x00B0A9F0 | 0x00B34BCC | br_bots.go:1942 |
| BR bot relay | 0x00B0FDA0 | 0x00B3C94C | br_bots.go:2808 |
| BR bot target selection | 0x00B0A720 | 0x00B34818 | br_bots.go:1841 |
| BR loot + death loot | 0x00B040A0 / 0x00B04C90 | 0x00B2BC40 / 0x00B2CB24 | br_bots.go:876 / 964 |
| CS bot spawn | 0x00B18B00 | 0x00B48EF0 | cs_bots.go:137 |
| CS bot round equipment | 0x00B19300 | 0x00B498B4 | cs_bots.go:234 |
| CS bot joins/equipment sync | 0x00B19FB0 / 0x00B1A1E0 | 0x00B4A824 / 0x00B4AA58 | cs_bots.go:378 / 400 |
| CS round reset | 0x00B1A8E0 | 0x00B4B0B8 | cs_bots.go:430 |
| CS bot AI tick/relay | 0x00B1E2D0 / 0x00B21780 | 0x00B4FA8C / 0x00B54BC4 | cs_bots.go:961 / 1458 |
| Rank-point calculation | 0x00B4AE00 | 0x00B8A138 | results.go:55/56 |
| Match result publication | 0x00B4AF10 | 0x00B8A2A8 | results.go:82 |
| Local result persistence | 0x00B4B9F0 | 0x00B8B4F0 | results.go:180 |
| Training bot initialization | 0x00B59840 | 0x00B9D4E8 | training_bots.go:423 |
| Training bot AI tick | 0x00B5C710 | 0x00BA0FD8 | training_bots.go:925 |

Additional conversion-relevant functions were resolved in both ABIs: `prepareBRBotsForPlane`, `equipBRBotWeapon`, `setBotPathGoal`, `steerAlongBotPath`, `sendCSBotEquipsTo`, `resetCSBotsForNextRoundWithSnapshot`, `assignCSBotRoundRoute`, `csBotCombatMovement`, `trainingFindPath`, `stepTrainingBotLocomotion`, and `trainingBotCombatMovement`. The ARM64/ARMv7 entry RVAs differ as expected; do not reuse one ABI's offsets in the other.

This is a meaningful conversion map: prioritize the common data/state algorithms and lifecycle (spawn roster -> PlayerJoin + equipment -> movement/combat -> death/retirement -> result/rank persistence), while translating every network-facing serializer/command through verified 1.39 wire definitions. Smokey's function names and line maps are evidence of implementation areas, not proof that its 1.70 payloads are accepted by 1.39. The actual Go source text is not present in this artifact; only symbols/addresses and the native binaries are available here. No direct binary transplant is planned.

Next focused comparison: extract the 1.70 `message.PlayerJoin` field schema and serializer behavior from its native code, then compare field-by-field with the 1.39 `i_u0080u0080tuP` nested records and `UDPClientMessageBase` primitive virtuals. Keep the local-player Unity spawn/camera proof as the gate before declaring the waiting-island milestone complete.


## First-gate priority reset: guest login and 1.39 mode list — 2026-12-30

The user's clarified priority is the first-install experience before match restoration: fix the login/network-error path and reach the real 1.39 main menu with the intended mode list. An unmodified APK or a candidate that only launches into a network error is not a milestone pass.

First gate acceptance: (1) clean install starts the integrated offline candidate; (2) guest registration/login succeeds locally without external connectivity; (3) first nickname/profile persists across force-stop/relaunch; (4) the 1.39 menu exposes and routes Classic BR, Ranked BR if present in the original 1.39 menu, Clash Squad, and Zombie PvE / Death Uprising; (5) PvP selection routes to the waiting-island flow while Zombie PvE routes directly into its own mode. A menu button alone is not enough—each route must be accepted by the client. The current router has verified metadata tuples for Classic BR (1,1,1), Clash Squad (1,15,1), and Zombie PvE (6,101,1); Ranked remains unverified and must not be guessed.

Important correction: Training is not present in the 1.39 target and is not a required mode. Remove it from all 1.39 product/acceptance priorities; Smokey training bot functions remain research references only. The 1.39 mode list and its original visual presentation take precedence.

Current evidence boundary: srv_139.py has local HTTP/TCP/UDP endpoint rewrites and nickname/profile scaffolding, but its OAuth path still replays captured token strings with adjusted expiry fields. That does not prove a fresh guest identity or accepted login. HTTP responses are still largely selected by path and do not yet validate the actual request body/sequence. The next active investigation is therefore the first-install HTTP/OAuth -> MajorLogin -> GetLoginData chain: identify the exact failing request/response and client rejection point, then replace static identity replay with durable per-install local guest state. After the login/menu gate passes, continue with the existing waiting-island spawn/camera gate, then BR/CS match flow and Zombie PvE. No device pass is claimed in this update.


## Gate 1 implementation — durable guest account and dynamic login responses (2026-12-30)

Implemented directly in the 1.39 server path:

- Added `docs/server/guest_accounts.py` and packaged it into `assets/chaquopy/app.imy` via `docs/server/build_139.py`.
- `GuestAccountStore` persists an `account` object in the same per-install `privateparty-profile.json` file used by the existing profile/name/equipment/inventory state. It creates a random UID, 32-character open ID, 64-character access token, 64-character refresh token, 15-day access expiry and 30-day refresh expiry. Repeated grants are idempotent; expired credentials rotate while retaining the account UID/open ID.
- `POST /oauth/guest/token/grant` now returns a generated JSON grant response. `GET`/`POST /oauth/token/inspect` reads a bearer token, query token or JSON/form token and accepts only the stored unexpired access token; invalid tokens receive a JSON 401 response.
- Removed `refresh_oauth_response` and removed both captured OAuth route fixtures from the runtime lookup maps. No captured access/refresh token is returned by these routes.
- `/MajorLogin` now requires a local account, rewrites response UID field 1, replaces captured session JWT field 8 with a per-account locally generated HS256 session JWT, and redirects server URL field 10 to the local HTTP service.
- `/GetLoginData` rewrites the UID at top-level field 1 and the known nested UID in field 35, and always rewrites nickname field 4 from local profile state. An empty first-install nickname is intentional so the original client can show its own name-creation screen.
- Existing `PlatformRegister` saves the chosen nickname through the same profile file. `GuestAccountStore.save_profile(purchases=...)` can persist purchase state in that file; the PC smoke test exercises this store operation. The actual 1.39 in-game purchase HTTP route/request schema is not yet mapped, so do not claim live purchase buttons are wired.

### PC verification

`tools/test_139_guest_login.py` exercises grant -> inspect valid token -> reject unknown token -> MajorLogin account/session generation -> nickname and purchase-state save -> instantiate a fresh store to simulate relaunch. It prints the account JSON with credentials redacted. Latest protocol CI run #462 passed: 42 server regression tests, 5 UNet wire tests, 2 analyzer tests, Python compilation, and the guest-login smoke script all succeeded.

### Remaining Gate 1 proof

No device login pass is claimed. The generated local HS256 session JWT has the captured 1.39 claim shape but uses a per-install local signing secret; whether the client accepts it (or expects a server-specific signature) must be verified on device. Also verify the real client request token placement and exact first-install HTTP order, name creation, and that the original 1.39 menu/mode list appears. The purchase storage helper is not a substitute for a verified in-game purchase endpoint.

### APK CI

The 1.39 build workflow now packages `guest_accounts.py`, uploads the signed candidate as a workflow artifact, and treats optional release-asset/status-push failures as non-fatal. Earlier build runs reached signing but release upload returned HTTP 404; new artifact-enabled build runs #19 and #20 are pending at the time of this note. Check workflow status/artifacts before claiming an APK is ready.


## Gate 1 HTTP contract hardening — observed client form shape (2026-12-30)

The OAuth endpoints now accept the observed 1.39 HTTP request shape, not just direct store calls:

- POST /oauth/guest/token/grant parses application/x-www-form-urlencoded with uid, password, response_type=token, and client_type=2.
- Empty uid, literal uid=new, and a legacy numeric UID hint are accepted as input hints only. None is adopted. The server always creates a fresh local numeric UID and open ID.
- Grant JSON is limited to the client-facing fields: code, uid, open_id, access_token, refresh_token, expiry_time, refresh_expiry_time, and expires_in.
- GET /oauth/token/inspect?token=<access_token> accepts the exact token query parameter, checks only the locally stored unexpired token, and returns expiry_time, uid, open_id, main_active_platform, app_id, platform, create_time, and scope. Unknown tokens return JSON HTTP 401.
- Added HTTP-level tests for empty UID, new UID, legacy UID hint, bad response_type, valid/invalid inspect, MajorLogin, and GetLoginData's fresh UID/nested UID/empty first-install nickname followed by saved nickname.
- Latest protocol CI run #472 passed: 43 auxiliary/server tests, 5 UNet tests, 2 analyzer tests, compile checks, and guest-account grant/inspect/MajorLogin/relaunch smoke test.

Training is not a 1.39 mode and is explicitly excluded from the 1.39 mode list/acceptance scope.

Next: finish the current signed candidate APK CI, then trace the actual 1.39 first-install request order and client acceptance of local session JWT. Once the first menu is reached, map the 1.39 visible mode list and mode-selection request paths from the original client/captured TCP streams; do not import Smokey's Training mode into the 1.39 UI.


## 1.39 GameOpeningInfo mode-list extraction (2026-12-30)

Added an analyzer workflow for the captured TCP GameOpeningInfoRes notifications. The response contains a mode-name list in field 3 with three repeated entries, observed identically in two notifications:

- candidate mode ID 1 — `MODO CLASSICO` (Classic Mode / Classic BR)
- candidate mode ID 15 — `Contra Squad` (Clash Squad)
- candidate mode ID 101 — `Revolta Mortal` (the Zombie PvE route)

These IDs align with the separately verified request/notification metadata tuples: (1,1,1), (1,15,1), and (6,101,1). This is strong captured evidence for the three 1.39 menu mode entries. The analyzer deliberately labels the field mapping as candidates until the 1.39 ValueMember/runtime probe confirms the exact protobuf property tags. The two captured GameOpeningInfo notifications repeat the same three labels. No separate Training or Ranked entry appears in this captured list; do not add Training. Ranked BR may still be a sub-selection of Classic, but a separate ranked menu entry is not established.

New regression test: `tools/test_139_game_opening_replay.py`; the mode-stream workflow now emits `game_opening_mode_candidates.json` with the stream artifact.


## Incremental APK packaging fix and candidate #148 (2026-12-30)

A post-build embedded-module audit caught a critical packaging gap: the first incremental candidate (run #144) replaced alpha_srv.py but did not embed guest_accounts.py, even though srv_139.py imports it. That APK must not be used. Fixed tools/update_embedded_server.py to copy guest_accounts.py into assets/chaquopy/app.imy, added it to the mandatory REQUIRED module list in tools/verify_embedded_139_apk.py, passed --guest-accounts in update-139-aux-tcp.yml, and added a packaging regression test.

Candidate run #148 passed all steps: active-branch data generation, incremental APK patch, nested app.imy verification, zipalign, APK signing, signature verification, and artifact upload. Embedded manifest explicitly lists guest_accounts.py (7,319 bytes; SHA-256 470b419141376ec63bed1f67c9f1e83c82fa9034c68e59b7eb3a6c15bfa21028). Artifact ID 18209660010, artifact ZIP SHA-256 64705ab07a12e5c07489a7c5742bf1b0bcf864f317c8ae35edb9633b57e6f784. Signed APK SHA-256 a9da06bce269b3c2184d03811a7e88920c43c04e9564bc1875762aba97b9698b; 788 MiB. APK package com.tech.barbosa, version 1.39.0; v1/v2/v3 signature verification passed.

Important compatibility limit: the original 1.39 native payload exposes only armeabi, armeabi-v7a and x86; no arm64-v8a. A 64-bit-only Android device cannot load this APK's native game libraries. Do not try it on a 64-bit-only M56. Device validation requires a 32-bit-compatible Android device (Pad 6 compatibility should be checked rather than assumed).

Protocol CI run #478 passed 43 server tests, 2 incremental APK updater tests, 5 UNet tests, 2 analyzer tests, Python compile checks and the guest-login persistence smoke test. A separate new mode-label regression test initially failed because its frame magic literal was double-escaped; fixed in commit 22e26661a8a434e192f103bc30af964f7812683e. Await the post-fix test run before claiming that new test is green.


## 1.39 mode request → TCP notification pairing (2026-12-30)

The new safe TCP schedule summary was generated and validated in mode-stream workflow #190 (artifact ID 18209541031). It proves each of the three visible menu mode IDs has a matching client request and a matching server GameMatchmakingSuccess notification with the expected metadata:

| Mode ID | Captured menu label | Metadata (map, game, match) | Success notification delay | Notification bytes | Scheduled frames |
|---:|---|---|---:|---:|---:|
| 1 | MODO CLASSICO | (1, 1, 1) | 15,256 ms | 777 | 22 (1 ACK, 20 status, 1 notification) |
| 15 | Contra Squad | (1, 15, 1) | 72,995 ms | 772 | 32 (1 ACK, 30 status, 1 notification) |
| 101 | Revolta Mortal | (6, 101, 1) | 73,045 ms | 775 | 32 (1 ACK, 30 status, 1 notification) |

This confirms route pairing for Classic BR, Clash Squad and Zombie PvE; the corresponding UDP data uses PvP waiting-island/battle for IDs 1 and 15, and direct PvE for 101. The current schedule replays the captured original timings, so CS and Zombie may wait about 73 seconds before the success notification. That is not yet the desired quick-match behavior. Next matchmaking work should determine which status frames/timing can safely be compressed after the login/menu gate; do not blindly change these delays without checking the client's status handler.


## Retained lobby HAR login sequence findings (2026-12-30)

HAR analysis workflow #7 produced artifact 18208427991 with 72 HTTP entries. Its captured post-auth lobby sequence begins:

1. POST /MajorLogin — 762-byte request, 629-byte protobuf response (fields include UID, session data and server URL).
2. POST /GetLoginData — 762-byte request, 296-byte protobuf response (top-level UID, nickname and nested profile fields).
3. POST /LoginGetDesc — language request, large descriptor response.
4. GET /LoginGetProfile.
5. POST /LoginGetSplash.
6. POST /LoginGetBroadcast.

The retained HAR does not contain /oauth/guest/token/grant or /oauth/token/inspect, so it cannot independently confirm the OAuth form/query request order. Those routes are currently tested against the client shape supplied in the handoff, but actual client invocation still needs a clean first-install trace. HAR resources reference 1.39.5, while the rebuilt base APK identifies as 1.39.0; treat these HTTP shapes as close protocol evidence, not exact-build proof. Updated the HTTP tests to send 762-byte MajorLogin/GetLoginData bodies plus Authorization header, while still using synthetic body bytes because the captured protobuf contents are not required by these server handlers.


## First-install name registration HTTP test (2026-12-30)

The GetLoginData first-install regression now goes through the local PlatformRegister HTTP handler instead of calling save_local_profile directly. The test sends a protobuf-shaped PlatformRegisterReq with nickname in field 1 and avatar ID in field 5, checks the success response, then issues another 762-byte GetLoginData request and verifies the saved nickname is returned. Latest protocol CI #493 passed: 43 server tests (including grant/inspect/MajorLogin/GetLoginData/PlatformRegister), 2 APK updater tests, 5 UNet tests, 2 analyzer tests, and the GameOpeningInfo mode-label regression.

This proves the local handler and shared account/profile file work together. It does not prove that the original 1.39 client calls this exact HTTP path: the retained lobby HAR has no PlatformRegister entry, and the server source still marks the exact command path as device-trace pending. Do not claim client-side name creation is fully proven yet.


## MajorLogin JWT claim-schema alignment (2026-12-30)

Compared the captured 1.39 MajorLogin field-8 JWT payload by key/type (no token value copied). The observed claim set includes apk_signature, avatar_id, banner_id, client_version, clothes, exp, head_pic, iat, jti, lms, nickname, pp, skin_color and uid; it does not include open_id. The local account keeps open_id in its account record and OAuth grant/inspect responses, while the MajorLogin JWT carries the client session identity.

The local generator previously omitted head_pic and used client_version 1.39.5 even though the rebuilt base APK reports 1.39.0. Updated it to include head_pic (profile value or 902000004 default) and use client_version 1.39.0. The guest-login smoke test now checks both claims; CI run #497 passed. The 1.39.0 claim choice aligns with the actual base APK but still needs client acceptance testing; the retained HAR references 1.39.5 resources.


## OAuth JSON shape cross-check against captured 1.39 responses (2026-12-30)

Compared the captured POST /oauth/guest/token/grant and GET /oauth/token/inspect response JSON schemas (field names/types only; credential values never printed). The captured grant includes the expected code/UID/OpenID/access/refresh/expiry fields plus token_type, main_active_platform, platform, create_time and scope. Captured inspect includes the requested expiry/UID/OpenID/platform/app_id/create_time/scope fields plus login_type and login_platform. The local account store already persists these metadata fields; the response builders now return the complete observed sets instead of the shorter subset. Regression tests assert the exact captured key sets. The generated access/refresh tokens remain opaque random tokens, not captured JWTs.


## Latest full OAuth candidate APK — run #155 (2026-12-30)

The current runtime source (full captured OAuth grant/inspect fields, 1.39.0 MajorLogin JWT claim set including head_pic, 762-byte MajorLogin/GetLoginData requests, local account store, and mode replay modules) was built successfully in incremental candidate run #155, commit cb81b9f279abb12cd1718dea897fbb2a884da396. Artifact ID 18209366490, artifact ZIP SHA-256 fa1ed231b03b6de22fd0839b009d31554d618ce6c3f4694c828db39c2f8bc0c0. APK SHA-256 ddabe0ead0604970c0fb7438d7d6ca7bb4c45ce1f6af4951a5ba01ce401d691b; APK size 788M. Signing verified v1, v2 and v3. Embedded manifest confirms guest_accounts.py (7,522 bytes; SHA-256 b2dd612d412bf4f2ee19aefd498f8e260099918c01659a3f7ba889cc029c89ef).

Run #157 subsequently failed before patching because the build139 release asset was absent. This was a base-source acquisition failure, not a source/test failure. The incremental workflow now prefers the latest successful build-139 workflow artifact and falls back to the release asset; run #159 validates that recovery path. Candidate #155 remains the latest complete artifact with all current runtime code changes.


## Runtime fixture token sanitization (2026-12-30)

A further audit found that although the server removed captured OAuth routes from its runtime maps, the raw generated `replies_data.py` still embedded their captured JSON and the captured MajorLogin field-8 JWT template. Fixed this at build time with `tools/build_139_replies_data.py`:

- Filters every `/oauth/*` route from the generated runtime DATA module (raw `docs/server/replies.json` remains unchanged as research evidence).
- Clears the captured JWT payload in `POST /MajorLogin` field 8 while preserving the empty protobuf field, so the runtime handler replaces it with the per-account local HS256 token.
- Fails closed if any JWT-like `eyJ` string remains in the runtime HTTP fixture payloads.
- Both base and incremental APK workflows now use this generator; protocol CI tests the filtering and field clearing.

Protocol CI #521 passed 43 server tests, 2 APK updater tests, 1 runtime reply-builder sanitization test, 1 GameOpeningInfo mode-label test, 5 UNet wire tests, 2 analyzer tests, compilation and guest-login smoke test. This is the first CI proof that captured OAuth access/refresh tokens and the captured MajorLogin JWT are absent from the generated runtime HTTP reply module. Candidate #155 is superseded for distribution; use the next successful incremental artifact containing this sanitizer.


## First fully sanitized candidate APK — run #169 (2026-12-30)

Incremental candidate #169 completed successfully from commit 1c73075862f1d0ac938244cdc586a68c6cfe4158. Artifact ID 18209691818 (`legendary-barbosa-139-match-replay-candidate`), artifact ZIP SHA-256 1efeba142c5372776c063d16da3d4f3158361a923aa4ba1587042ed3f26e9cf8. APK SHA-256 960e44532dcf5a6cbf70e11a669c2e281e2dee49e3a916a33b072c2f266eec3a; size 788M. v1, v2 and v3 APK signatures verified. Embedded manifest includes guest_accounts.py (7,522 bytes; SHA-256 b2dd612d412bf4f2ee19aefd498f8e260099918c01659a3f7ba889cc029c89ef) and sanitized replies_data.py (166,910 bytes; SHA-256 0ad7ebcf38ce9215ec707fe722d3a4c56afb4dae2e5be4466e43ef0e1639ba02). Build log confirms exactly two OAuth fixtures filtered and MajorLogin field-8 JWT payload cleared before runtime packaging. The candidate has native ABIs armeabi, armeabi-v7a and x86 only; no arm64-v8a.

This is a modified, signed, locally self-contained candidate, not a device-verified login pass. Remaining device gates: (1) prove the real 1.39.0 client invokes grant/inspect with the assumed form/query shape; retained HAR omits those OAuth calls, (2) prove client accepts the locally signed HS256 MajorLogin token, (3) confirm the exact PlatformRegister endpoint path, and (4) observe name-creation screen → lobby → three captured mode labels. A 64-bit-only device cannot run this APK; use only 32-bit-compatible hardware. The original M56 is not compatible with the present 32-bit-only game payload.


## Latest branch verification (2026-12-30)

Latest protocol CI run #525 passed on branch HEAD d698e0c126eac64dc047d4684c8e4373d79dc12d. This includes the current server, OAuth schema, JWT claim, PlatformRegister credential-binding, runtime fixture sanitizer, APK updater and mode-label tests. The latest complete sanitized APK remains run #169 / artifact 18209691818; subsequent branch changes are documentation/workflow/analysis only, not runtime server changes. Native string/type scan run #147 is still in progress to resolve the PlatformRegister path and GetLoginData response type details.


## PlatformRegister native request type evidence (2026-12-30)

Il2CppInspector metadata for the 1.39 client identifies `PlatformRegisterReq` with ordered properties: nickname, access_token, open_id, region, avatar_id, platform_type, platform_sdk_id, source; `PlatformRegisterRes` exposes success and reason. The local parser now reads nickname/access_token/open_id/avatar_id, and the handler accepts registration only when the access token is a current stored guest token and the supplied open_id matches that account. The full request-shaped PC test passes and verifies an unknown token cannot save a nickname. The type dump shows property order but not explicit ProtoMember tag integers, so field-number mapping remains an inference pending metadata/runtime confirmation. The endpoint path `/PlatformRegister` is also still pending confirmation; the retained lobby HAR did not contain that request. The new native string scan is running to search for the endpoint literal.


## Device feedback — run #174 on Xiaomi Pad 6 (2026-12-30)

The user tested the run #174 candidate after a clean install and confirmed Guest → Start reaches the main screen. Local guest grant and MajorLogin are served. The server logs needs_nickname=True, but the game skips name creation. SelectProfile ran five times with saved=True. External-network-off launch shows an in-app network error. Lobby and waiting-island replay the captured NeymarBBJr Barbosa actions; Clash Squad and Zombie replay locked-camera scenes without HUD/controls/map. Attendance repeats day 2 after restart, currency changes without user action, Adam is the only character, backpack logs local_items=0, Barbosa announcements remain, and /Purchase returns an empty body.

The user's log summary reports ~9,600 lines, all HTTP requests to 127.0.0.1:8088, no errors/rejects, and empty UNKNOWN replies for /Purchase, /pay/options/get, /pay/rebate/options/get, /GetInstallmentItems, /GetPlatformFriends, /GetPlatformFriendIDs, /GetDailyRankingReward, /GetFreshActivityInfo, /GetEPSubscriptionBonusStatus and /GetBingoRewardsInfo. Raw srv139.log was not attached in a retrievable form in this chat; these are user-reported observations, not an independent parse.

Nickname finding: needs_nickname is a local Python boolean derived from the saved nickname and logged only; it is not sent in MajorLogin. Current GetLoginData rewrites nickname field 4 to blank on first install, but the device skips the creation UI. Exact metadata identifies UIModelLogin.RequestPlatformRegister(String nickname, UInt32 avatar_id), PropID_LoginRetNewUser=4, PropID_LoginRetOK=2 and PropID_RegisterSuccess=256. The 4 is a candidate client result/property ID, not yet a confirmed protobuf field number or response byte. The request route/transport and callback transition remain unverified. Do not patch a guessed field. Trace the login-result branch and generic HttpManager.RequestPost<T> call, then verify the actual PlatformRegister request and response.

Offline finding: the local HTTP log contains no external HTTP request. A native pre-login status check is a candidate: tools/patches/barbosa_skip_serverstatus.json isolates UIModelLogin_RequestServerStatus at RVA 0xF53BE4. Causality is unproven. The current HTTP log does not cover OS connectivity checks, DNS, or additional TCP discovery services (8012, 6674, 13006, 8006, 11006, 12006). Compare online/offline logcat and trace the server-status method and outbound socket attempts before applying a fix.

State boundary: OAuth grant/inspect, MajorLogin identity/session rewrites, GetLoginData identity rewrite, SelectProfile selected-profile persistence, ChooseLoadout equipment persistence, and GetBackpack generated response are local/dynamic. However, the saved account currently has no owned items/currency seed and the local backpack is therefore empty. LoginGetDesc/splash/broadcast, friend/mail/clan/attendance/catalog responses and TCP lobby/mode schedules remain captured/static or replayed. PurchaseGacha remains static; /Purchase and listed payment/activity/friend/ranking/subscription/bingo/installment routes are empty. Attendance must read saved claim day/date; wallet must read saved currencies; gacha/purchase must debit currency, add owned rewards, update counters and persist atomically; profile/friend/mail/announcement fields must be local-account scoped. The captured NeymarBBJr lobby/waiting-island movement must be replaced by local identity and a real locally owned controllable PlayerJoin/ObjectSpawn/camera path.

Graphics: exact 1.39 gates are ShowHighFrameOption 0x0126F3F8, HasHighFPSSetting 0x0126F268, ShowShadowOption 0x0126F4EC, IsHighFramerate 0x0126F0AC, IsHDGraphics 0x0126F648, GetGraphicQuality 0x0126EE40, SetQuality 0x0126E884 and GameFacade.SetFrameRate 0x015FA1AC. EHighFPS On=0/Off=1; EShowShadow On=0/Off=1. No Pad 6 gate return values are available. UI visibility can potentially be enabled separately from actual device rendering capability; capture return values before changing either.

Next steps: (1) retrieve raw srv139.log and paired logcat; (2) trace new-user login result and actual registration command/response; (3) isolate RequestServerStatus/offline failure; (4) replace captured lobby identity with a local controllable player; (5) implement saved attendance/wallet/gacha/purchase state; (6) probe Pad 6 graphics gates. Run #174 remains the latest successful APK build and does not yet pass nickname creation, fully offline operation, persistent progression, local-player spawn or playable match acceptance.


## Exact new-user signal and graphics gate findings — 2026-12-30

1. New User trigger: UIModelLogin.RequestLogin sends a MajorLoginRes HTTP POST. ProcessMiddleLoginRes passes nonzero errors to ProcessLoginError. At ProcessLoginError RVA 0x00F58AA8, the 0x194 (HTTP 404) branch at 0x00F58F7C invokes virtual UIBaseModel.NotifyDataChanged with property ID 4 (PropID_LoginRetNewUser). UILoginController_OnDataChanged (0x00C6D968) and UIChangeNamePopupWindowController_OnDataChanged (0x01756A98) handle property 4 and enter the name-creation path. First-install /MajorLogin must return HTTP 404; a 200 response with blank nickname does not signal new user. LoginRes.nickname is protobuf field #4 (ProtoMember generator 0x0042FA60), key 0x22, and explicit empty encoding 22 00; it is not the new-user signal. No code patch applied.
2. Offline candidate: UIModelLogin_RequestServerStatus at 0x00F53BE4 calls HttpManager.RequestGet<ServerStatusInfo> at 0x00F541C8. This is managed HTTP, not direct native TCP. barbosa_skip_serverstatus.json suppresses this GET. Device outcome remains unknown. Existing patch spec uses OG.Reference.apk; it must be adapted to a run #174-derived base for a true one-variable test. No APK built; user device test/logcat required.
3. Graphics: HasHighFPSSetting checks PlayerPrefs key HighFPS; ShowHighFrameOption reads whitelist bShowHighFramerateUI; IsHighFramerate uses saved HighFPS + Quality==3 when key exists, otherwise whitelist bEnableHighFramerateDefault; ShowShadowOption returns true if PlayerPrefs ShowShadow exists, otherwise whitelist bEnableRTShadow; GetShadowSetting defaults to Off=1 when unset; IsHDGraphics reads bEnableHDGraphics. The whitelist matches device model, OS, CPU, GPU and RAM range and selects a best row. Exact Pad 6 booleans need current PlayerPrefs + matched row or runtime trace. A Pad 6 row can be added/matched, but UI flags do not prove actual rendering performance.

Corrected workflow run #17 succeeded (52723312042, commit d696057dd225efcfb3d35110a582119fa00df25a). No APK build started; #174 remains latest successful APK. Purchase/account changes remain deferred until after the three investigation gates.


## Run #177 Pad 6 registration failure + confirmed PlatformRegister schema — 2026-12-30

### Device result supplied by user (Xiaomi Pad 6, run #177 candidate)

- Updated/installed integrated run #177 build.
- Logged out of an existing account, selected Guest, tapped Start Game.
- The “Create your identity” name-creation screen appeared. Suggested names and randomizer worked.
- Tapping Create with either a typed name or suggested name repeatedly resulted in an unavailable/already-exists style outcome, randomized the name again, and stayed on the name-creation screen. It never reached the main screen.
- This confirms the first-login HTTP-404 → New User UI path on device. It does **not** confirm successful registration.

### Confirmed request schema from exact 1.39 ARM custom-attribute generators

Evidence: analysis workflow run #19, ID `52738303444`, source commit `823f63f76ced9bc19c87cc9b52cc6961f9cf6f88`, artifact ID `18235467099`, SHA-256 `9449666e419497f3c97a0d1a4da999f46a5d01659981fe8de2cf9a5d5e7f043e`, file `139-login-graphics-disassembly.txt`. Each ProtoMember generator loads its field number into `r1` immediately before calling the ProtoMember attribute constructor.

`PlatformRegisterReq` (TypeDefIndex 5062) fields:
1. `nickname` — string, wire type 2, tag byte `0x0A`.
2. `access_token` — string, wire type 2, tag byte `0x12`.
3. `open_id` — string, wire type 2, tag byte `0x1A`.
4. `region` — string, wire type 2, tag byte `0x22`.
5. `avatar_id` — uint32, wire type 0, tag byte `0x28`.
6. `platform_type` — uint32, wire type 0, tag byte `0x30`.
7. `platform_sdk_id` — uint32, wire type 0, tag byte `0x38`.
8. `source` — `proto.EAccount.DownloadType` enum, wire type 0, tag byte `0x40`.

The body is a serialized `PlatformRegisterReq` protobuf message in the HTTP POST body. Strings are length-delimited; uint32/enum values are varints. No outer length prefix is indicated by the client request path. The observed 118–123-byte body size is plausible for these populated fields, but an actual captured body is still needed to verify the exact values and all fields on the Pad 6.

### Confirmed response schema

`PlatformRegisterRes` (TypeDefIndex 5063):
- field 1: `success`, bool, wire type 0, tag `0x08`.
- field 2: `reason`, string, wire type 2, tag `0x12`.

A minimal success response is `08 01`. An optional reason is encoded as `12 <length> <UTF-8 bytes>`.

The existing server response builder `build_platform_register_response(True)` emits `08 01`; its field encoding matches the confirmed schema. The existing request parser's field-number mapping (1–8 above) also matches the confirmed schema. Therefore the field-number assumptions in the current server code are no longer guesses.

### Client request and post-registration path

- `UIModelLogin.RequestPlatformRegister` at RVA `0x00F56F20` constructs `PlatformRegisterReq`, populates nickname, access token, open ID, region, avatar ID, platform type, platform SDK ID and source, then calls the closed generic `HttpManager.RequestPost<PlatformRegisterRes>` at `0x01BACA40` (MethodInfo `0x02E08FA4`).
- Callback `UIModelLogin_RequestPlatformRegister_c_AnonStorey2___m__0` at RVA `0x00F605BC` receives `HttpErrorCode` and response object. The HTTP-success branch (error code zero) dispatches `PropID_RegisterSuccess = 0x100`, logs the callback-success path, and calls `UIModelLogin.RequestLogin` again at RVA `0x00F54744`.
- Therefore registration success is not the end of login: the client explicitly expects a follow-up `/MajorLogin` request, after which the ordinary login-success flow should proceed to the main game UI.
- The `PlatformRegisterRes.success` and `reason` getters exist at `0x024E9770` and `0x024E9780`. The getter-xref scan in analysis run #20 (ID `52739276021`, artifact ID `18236955707`) found zero direct call sites for either getter. The registration callback's visible success branch is keyed on `HttpErrorCode == 0`; do not assume it explicitly branches on the response `success` property without further proof. Inline field access or HttpManager deserialization/error behavior remains to be checked.
- The name-create click handler is `UIChangeNamePopupWindowController.OnConfirmClick` at RVA `0x01755F18`; further UI retry/randomizer path analysis is retained in run #21 (ID `52739568550`, artifact ID `18235823934`).

### Highest-priority server mismatch to verify

The current server source `docs/server/srv_139.py` handles POST `/PlatformRegister` only. The user relayed Claude's observation that the device/server log reports `/MajorRegister` as `UNKNOWN` with an empty reply. If that exact path appears in the raw server log, this is a direct route mismatch: the current handler is never entered, so neither the confirmed request parser nor the `08 01` response builder runs. The unknown-route fallback returns an empty body. This is the leading explanation for the failed name creation, not a field-number mismatch.

Do not implement a registration handler/alias until the exact request path and response/error behavior are confirmed from the actual run #177 server log or a fresh isolated trace. The existing `/PlatformRegister` handler and parser have not been changed in this investigation.

### Build / scope status

- No new APK was built after run #177.
- No registration handler, route alias, response, or graphics code was changed.
- Purchase/account/economy work remains deferred.
- Task status: first-login 404 path is device-confirmed; registration is still broken and under investigation; request/response field numbers are now code-confirmed.


### HighFPS three-key SharedPreferences test candidate (2026-12-31)

User approved the pragmatic three-key test instead of waiting for the static UserKey source mapping. In `docs/server/srv_139.py`, added a narrowly scoped probe that writes Int32 `0` under:

- `HighFPS`
- `<uid>HighFPS` (UID from the local guest account used by MajorLogin)
- `<open_id>HighFPS`

The probe uses the Unity Android PlayerPrefs SharedPreferences file: `<package>.v2.playerprefs` (for this app, `com.dts.freefireth.v2.playerprefs`), mode PRIVATE, and logs stage, file, exact key, write value, readback, and commit result. This storage path is supported by Unity's official PlayerPrefs documentation: Android uses `/data/data/pkg-name/shared_prefs/pkg-name.v2.playerprefs.xml` and SharedPreferences API. At boot, if the persisted guest account already exists, all three candidates are written; on a first-ever boot before guest identity exists, only bare `HighFPS` can be written then, and UID/OpenID candidates are written on each successful HTTP MajorLogin. A 404 first-login/name-creation response is not treated as successful MajorLogin.

Added a fake-SharedPreferences regression test in `tools/test_srv139_aux_tcp.py`; it verifies the exact three keys, Int32 value 0, Unity preference filename, and readback logs. The existing protocol test workflow run #543 (ID 52859235212) passed; its AuxiliaryTcpTests suite ran 44 tests including the new HighFPS probe test. The build workflow was triggered by the server change as run #32 (ID 52859202594), source commit `b3697b401db2e08541df51fb5c1136323c1aa179`; at checkpoint time it was still in progress at manifest rebuild. No artifact SHA-256 is available until the signed APK artifact is uploaded and downloaded for hashing.

No FPS overlay was added. No unrelated server, login, mode, or graphics logic was intentionally changed. The static UserKey UID/OpenID question remains unresolved; this build is a controlled black-box preference-key experiment, not a claim that any candidate is the true key. Next: wait for run #32, verify artifact upload/signature, download the APK artifact, compute SHA-256, and report it. Then the user tests feel on device and identifies which candidate works, if any.


## Match runtime packaging repair — 2026-12-31

### Device feedback and preserved FPS item
- User reports run #33 feels smooth / approximately 60 FPS on Xiaomi Pad 6.
- HighFPS three-key write remains unchanged.
- High FPS and Shadow settings toggles remain hidden. This is an open investigation: the effective PlayerPrefs key read by the game is still unproven, and whether the settings visibility gate can be unhidden remains unresolved. Do not change the preference probe or graphics/UI gates during match-data packaging work.

### Why run #33 lacked match data
- The build step in `.github/workflows/build-139.yml` generated only `replies_data.py` and passed that one generated data module to `docs/server/build_139.py`.
- The transplant script wrote only `alpha_srv.py`, `replies_data.py`, and `guest_accounts.py` into `assets/chaquopy/app.imy`.
- Separate extraction workflows generated data in temporary CI workspaces, but the main APK build did not run those extractors or consume their outputs. The mode-capture workflow's artifact also did not supply the exact module names imported by the server; the TCP schedule workflow uploaded only a summary.
- Consequently, the embedded server could not import `mode_streams_data`, `udp_capture_data`, or `mode_tcp_schedule_data`. In addition, the optional `mode_routing` and `matchmaking_protocol` helpers were not transplanted, disabling those runtime helpers.

### Packaging fix committed; CI verification pending
- `docs/server/build_139.py` now accepts and embeds the five runtime modules in the Chaquopy app archive:
  - `mode_streams_data.py`
  - `udp_capture_data.py`
  - `mode_tcp_schedule_data.py`
  - `mode_routing.py`
  - `matchmaking_protocol.py`
- The main build workflow now downloads the Research `PCAPdroid.zip`, generates the mode-indexed UDP module, legacy UDP capture module, and per-mode TCP schedules, validates the schedules, then passes all five modules into the APK transplant.
- Added `tools/verify_139_apk_runtime_modules.py`. It opens the built APK, lists the embedded app.imy files, imports the embedded server and modules from that exact archive, and asserts all three mode IDs (1, 15, 101) loaded for TCP schedules and mode-indexed UDP streams, with routing helpers available.
- Build workflow commit: `08591655350e956c9d0fec7bacf51d39d8a3df89`.
- Earlier implementation commits: `d92e83bb7ce92933259bd0520c6aa094f8986cb6`, `213acbdfc7d5d30b11639a774599324719d61619`, `7cab52a6aa5fdb238866693dccfe45c2e48bafc3`, `a89e3683635386818adb399a239b500c196ee3f2`.
- No install candidate is approved yet. Wait for the build run and require the APK-inspection/import verification step to pass before asking the user to install.
- Exact next action: inspect the build triggered by commit `08591655350e956c9d0fec7bacf51d39d8a3df89`; review its prep, transplant verification, signing, and artifact steps. If successful, report the run number, artifact name, exact embedded Python file list, and runtime import assertions. If failed, inspect logs and fix only the concrete packaging failure.


### Latest build poll — run #39 (2026-12-31)
- Run ID: `52865056962`; source commit: `5bfe738d5124d49c6ebeb59b6836225b1602a2ef`.
- Status at checkpoint: in progress. Tool install and download of the Barbosa base + Chaquopy hybrid completed; manifest rebuild is still running. Data extraction, APK transplant verification, signing and artifact upload have not yet run.
- Follow-up correction: the Research PCAPdroid release download in the prep step now receives `GH_TOKEN: ${{ github.token }}`. The workflow path filter also includes the APK verifier and the two static mode-routing dependencies.
- Artifact name expected from the workflow naming rule is `Barbosa139-srv-39`, but it does not exist yet and must not be represented as available until the run uploads it.
- Do not install run #33 or any candidate until run #39 passes the `Verify` step and the output confirms the embedded file list plus successful import of `alpha_srv`.


## Run #39 approved + Zombie PvE slice 1 contract — 2026-12-31

### Run #39 installation decision (supersedes the earlier hold)

User accepted the per-file-size gap as non-blocking because the embedded-archive import test is the decisive runtime packaging evidence. Run #39 is **cleared for installation**; do not create or trigger another APK build for this decision.

- Workflow run: #39 / ID `52865056962`
- Source commit: `5bfe738d5124d49c6ebeb59b6836225b1602a2ef`
- Workflow conclusion: success. Build, embedded-module verifier, signing, artifact upload and release publish succeeded. A later status-publishing push was rejected non-fast-forward but was continue-on-error and did not invalidate the candidate.
- Artifact: `Barbosa139-srv-39`, artifact ID `18288577673`
- APK release asset: `Barbosa139-srv.apk`
- APK SHA-256: `90a8d4fd0e45054c9cc01dfc7dd996cb100ff0c5f899a29d329cacbbc51b776b`
- Embedded `app.imy` filenames verified: `alpha_srv.py`, `guest_accounts.py`, `matchmaking_protocol.py`, `mode_routing.py`, `mode_streams_data.py`, `mode_tcp_schedule_data.py`, `replies_data.py`, `udp_capture_data.py`.
- Exact verifier output:
  - `Embedded alpha_srv import: OK`
  - `MODE_TCP_SCHEDULES_IMPORT_ERROR: None`
  - `Loaded TCP schedule modes: 1, 15, 101`
  - `Loaded mode-indexed UDP stream modes: 1, 15, 101`
  - `Mode routing and matchmaking protocol imports: OK`
- Individual embedded file sizes were not printed. This is accepted as non-blocking; no new build is needed. Installation is now user-authorized.

### Slice 1 — Revolta Mortal / Zombie PvE / Normal

**Definition of done:** From the 1.39 main menu, selecting mode 101 (Revolta Mortal) on Normal starts a locally authoritative, playable PvE match in about 3 seconds, creates the user's own character with the saved profile appearance, runs killable zombie waves, spawns a final boss, resolves either victory or defeat, shows the 1.39 results screen, and returns to the lobby. The route is direct PvE, not the PvP waiting-island/battle replay.

#### Server state model (Smokey 2022 lifecycle principles, expressed in 1.39 terms)

Use a per-match authoritative state record, keyed by a generated local match ID and bound to the local guest profile:
- `phase`: `queued -> starting -> active -> boss -> won|lost -> results -> lobby`
- `mode`: 101; `map_id=6`; `match_mode=1`; `difficulty=normal`
- `player`: saved UID/open ID, nickname, avatar ID, saved-character/appearance string, equipped loadout snapshot, current/max health, alive flag, owned network identity/controller
- `wave_index`, wave definitions/spawn queue, live enemy IDs, per-enemy type/position/current-max HP/alive state
- `boss_spawned`, boss identity/type/current-max HP/alive state
- `terminal_reason`: `boss_defeated` or `player_health_zero`; set once
- `result_sent` and `settled`: idempotency guards so duplicate damage/death/end messages cannot award or settle twice.

Borrow from Smokey's match logic the authoritative room/match lifecycle, roster/entity bookkeeping, health/alive transitions, phase gates, one-time terminal settlement and result persistence. Smokey 2022 is a **state-rule reference only**: its 1.70 packet IDs, framing, serializers, entity IDs, assets and native match-server are not to be copied into the 1.39 runtime. The recovered Smokey bot source map establishes spawn/step/combat/retirement and result-settlement areas, but is not proof of a ready-made Zombie boss implementation.

#### Checkable slice requirements

| Gate | Server state change required | Client-facing 1.39 message/result expected | Pass condition |
|---|---|---|---|
| Match starts in ~3 seconds | On accepted mode-101 request, create a fresh match record, set `phase=starting`, bind the client/profile and transition to `active`. | Captured 1.39 TCP cmd=3 ACK/status sequence followed by the captured MatchmakingSussNtf envelope, with metadata `map_id=6, game_mode=101, match_mode=1`, local UDP endpoint and valid 16-byte match secret; then the captured direct-PvE UDP welcome/stream handshake. | Stopwatch from the client's accepted match request to the client entering the PvE scene is <= about 3,000 ms. Preserve the 1.39 envelope/field layout; shorten captured wait timing only after proving the client accepts the status sequence. Current captured mode-101 notification delay is about 73,045 ms, so the current replay schedule does **not** meet this gate. |
| Own character spawns with saved look | Load the durable local profile snapshot; allocate a unique netId and playerControllerId; create one player entity owned by this client; retain avatar ID, nickname, saved-character string and equipment snapshot. | 1.39 Unity HLAPI ObjectSpawn system message ID 3 with netId/assetId/position/payload/rotation; Owner system message ID 4 with packed netId then packed playerControllerId; SpawnFinished ID 12 when the spawn batch is complete. The ownership chain must reach SetLocalPlayer -> InternalAddPlayer -> PlayerSetup.OnStartLocalPlayer. Accept the client's PlayerSetup CmdCreateChar (saved-character string + avatar ID) and return the matching RpcCreateChar. | Device trace proves the local identity is owned, OnStartLocalPlayer and UMAFinished complete, camera follows the local avatar, and visible appearance matches the saved profile/loadout. A captured remote-player replay is not a pass. |
| Zombie waves spawn and are killable | Maintain wave index and spawn queue; create each enemy with unique identity, position, health and alive state; process client hit/damage requests authoritatively; decrement enemy HP; mark dead once HP reaches zero; advance only when the current wave has no living enemies or pending spawns. | Use the actual 1.39 mode-101 `zbi.pcap` direct-PvE UDP message families and their 1.39 deserializers/handlers for enemy creation, state/position, damage and death. Client must receive spawn/state updates and the corresponding death/kill notification so the enemy appears, reacts and can be eliminated. | At least one full configured normal-difficulty wave can be spawned and every enemy can be damaged/killed; server and client alive counts agree; next wave begins only after the previous wave is cleared. |
| Boss appears at the end | After the final normal wave is cleared, set `phase=boss`, `boss_spawned=true`; create a distinct boss entity with its own netId, HP and alive state. | The matching 1.39 captured/decoded PvE entity-spawn and state-update message family; the client must render the boss as a distinct target with a health/state representation. | Boss appears only after all normal waves are cleared, is targetable and its health changes when hit. |
| Win: boss defeated | On authoritative boss HP <= 0, mark boss dead, set `phase=won`, `terminal_reason=boss_defeated`; freeze further combat mutations and settle exactly once. | 1.39 match-end/result message handled by the client's `RobotClient_GameBase.OnMsgMatchEnd`-family equivalent / verified production handler, with a victory result payload; then the client's normal results-to-lobby transition. | Victory results appear, no later damage changes the settled result, and continuing from results returns to the lobby. |
| Lose: player health reaches 0 | On authoritative player HP <= 0, mark player dead, set `phase=lost`, `terminal_reason=player_health_zero`; freeze combat and settle exactly once. | 1.39 player-death notification handled by the client's `OnMsgPlayerDead`-family equivalent, followed by the same match-end/result envelope with defeat outcome; then results-to-lobby transition. | Defeat results appear, no further player actions alter the terminal state, and continuing from results returns to the lobby. |

#### Wire-evidence boundary — do not invent packets

Already verified 1.39 facts:
- Mode 101 is `Revolta Mortal`; route metadata is `(map_id=6, game_mode=101, match_mode=1)`.
- Mode 101 uses a direct-PvE UDP stream from `zbi.pcap`, not PvP waiting-island then battle streams.
- The captured TCP schedule contains 1 ACK, 30 status frames and 1 success notification; the captured success notification currently arrives at about 73,045 ms.
- The 1.39 server cmd=3 notification parser verifies nested metadata fields 6/7/8, endpoint, opaque token and 16-byte secret.
- Unity ObjectSpawn(3), Owner(4) and SpawnFinished(12) are system-message IDs; ObjectSpawn and Owner field layouts are mapped. Owner body is packedUInt32(netId), packedUInt32(playerControllerId).
- PlayerSetup's local character creation is a CmdCreateChar -> RpcCreateChar round-trip carrying saved-character string and avatar ID.
- 1.39 exposes `OnMsgPlayerDead`, `OnMsgBattleStart` and `OnMsgMatchEnd` methods, but the production RUDP registration IDs, all PvE wave/boss/damage message IDs and the exact result serializer/field tags are not yet established.

Therefore the table specifies the required client message families and outcomes, not fabricated bytes. Before implementing the wave/boss/result senders, map each message family from the 1.39 capture and exact client serializers/deserializers; distinguish custom RUDP command IDs from Unity HLAPI system IDs. The existing mode-101 direct stream is capture evidence, not yet a dynamic authoritative wave simulation.

#### Validation gates before calling Slice 1 complete

1. Unit tests for every state transition, normal difficulty wave order, damage/HP boundaries, boss gating, both terminal outcomes and duplicate-message/idempotency behavior.
2. Golden-wire tests generated from 1.39 capture/serializer evidence for match-start, spawn/owner, PvE enemy state/damage/death and result messages. No 1.70 bytes.
3. Integration test proving the server starts mode 101 and all state changes emit the mapped client messages in order.
4. Device acceptance on run #39: match starts within about 3 seconds; saved-look local player is controllable and camera-owned; zombies spawn and die from attacks; boss appears after final wave; separately test boss-kill victory and player-health-zero defeat; both show results and return to lobby; no PC/external service required.
5. Only after these gates pass is Zombie PvE Slice 1 complete. No new APK build until the slice implementation reaches its agreed finish line and its PC/wire checks pass.

### Open mode and feature backlog (not implemented / not accepted)

| Backlog item | Status | Notes |
|---|---|---|
| Full original 1.39 mode inventory | OPEN | Reconcile all original menu/opening-info entries and route each through verified 1.39 metadata; do not infer hidden modes. |
| Classic BR / mode 1 | OPEN | Captured route exists; local owned player, bots, match lifecycle, death/placement/results and return to lobby remain incomplete. |
| Zombie PvE / Revolta Mortal / mode 101 beyond Slice 1 | OPEN | Slice 1 is the first target; further difficulties, full progression and replayability remain later work. |
| Ranked BR | OPEN | No separate Ranked entry is established in the retained 1.39 opening-info capture; determine whether it is a Classic sub-selection or separate route before implementing. |
| Clash Squad / Contra Squad / mode 15 | OPEN | Captured route exists; local player spawn/camera, teams, rounds, bots, round settlement and results remain incomplete. |
| Big Head | OPEN | Original 1.39 availability, mode metadata, client handlers and capture evidence must be verified before implementation. |
| Custom Rooms | OPEN — LATER | Defer until the normal match lifecycle and mode routes are stable; later adapt Smokey room lifecycle rules to 1.39 messages. |
| Other original 1.39 modes/events | OPEN | Inventory from 1.39 UI/opening-info/captures first; no speculative menu buttons or guessed IDs. |

### Immediate next technical work (no APK build)

1. User may install the already-approved run #39 APK and report mode-101 behavior/logcat/server log. Do not trigger another build.
2. Map the 1.39 `zbi.pcap` direct-PvE command inventory to client message registrations and serializers/deserializers; identify enemy spawn, movement/state, damage, death, wave and boss/result families.
3. Recover the production PlayerJoin/ownership path and exact PlayerSetup Cmd/Rpc hash/transport so the local saved-look avatar is created, not replayed.
4. Design the server-side match state and unit-test the Slice 1 lifecycle without changing APK packaging.
5. Reduce mode-101 match-start delay to <=3 seconds only after validating the 1.39 client accepts the compressed captured ACK/status sequence.
6. Implement and test dynamic wave/boss/damage/result messages only after their exact 1.39 wire contracts are proven.
7. Keep HighFPS three-key write unchanged; High FPS and Shadow toggles remain separate open items.


## 2026-12-31 — Correction: Smokey is not a Zombie PvE reference

This correction supersedes the earlier Slice 1 wording that attributed general authoritative match-state/lifecycle rules to Smokey 2022 for Revolta Mortal.

- Smokey has no Zombie PvE / Revolta Mortal mode and no boss implementation. Its bot logic is relevant only to its BR and Clash Squad contexts. It must not be used to infer Zombie wave, enemy, boss, damage, death, or PvE settlement rules.
- Training is Smokey-only and is excluded from the original 1.39 feature scope.
- For 1.39 Revolta Mortal (mode 101), use the direct PvE `zbi.pcap` capture as evidence for the actual message sequence, direction, cadence and timing. Recorded capture inventory: 38,030 packets over approximately 913 seconds. Numeric command IDs remain semantically unmapped until correlated with 1.39 registrations and serializers.
- Use the original 1.39 client classes—including `PVEAISpawnPoint` and `AISpawnInfo`—to recover the PvE spawn/state data model and its actual method/field behavior. Follow references, callers, serializers/deserializers and state transitions in the 1.39 build. Class names alone do not prove a complete runtime lifecycle.
- The quoted correction did not include the class addresses. Do not invent RVAs: resolve and record the exact 1.39 addresses, fields, methods and cross-references from the generated metadata/disassembly before relying on them.
- The Slice 1 state machine and acceptance checklist remain a proposed implementation contract only. Their PvE semantics must now be justified by 1.39 evidence, not Smokey. Keep the wire contract grounded in 1.39 capture/client code; do not copy Smokey/1.70 packets or Training behavior.

### Revised next research order

1. Resolve `PVEAISpawnPoint` and `AISpawnInfo` in the exact 1.39 metadata; record TypeDef/field/method identities and method RVAs.
2. Trace their constructors, spawn selection, AI creation, update/state, health/damage/death and wave/boss callers. Separate directly observed behavior from inferred design.
3. Correlate each relevant 1.39 method/serializer with `zbi.pcap` command IDs and packet timing. Decode only where the client code or capture supports the mapping.
4. Establish whether the capture contains normal-wave, boss, player-death and result sequences; identify gaps explicitly rather than filling them from Smokey.
5. Revise the Slice 1 state machine only after the 1.39 PvE lifecycle is evidenced. No APK build is authorized by this correction.

### Run #39 device feedback

The user reports that run #39 was tested and confirmed. The exact on-device actions, screens and pass/fail observations have not yet been specified in this checkpoint; do not infer that Zombie PvE gameplay or Slice 1 passed from the word “confirmed” alone.


## 2026-12-31 — Run #39 confirmed install/startup; PvE weapon route investigation

User clarified the run #39 result: install and embedded server startup only. The three “unavailable” log lines are gone; TCP schedules and UDP streams load for modes 1, 15 and 101. The user has NOT entered Revolta Mortal and has NOT tested gameplay. The only PvE interaction was tapping the Zombie menu's weapon option.

That tap caused two observed `POST /ChoosePVEPrimaryWeapon` calls. The server returned `UNKNOWN` / empty replies for both. The checked `docs/server/srv_139.py` has no handler/string for this route. This confirms an unhandled HTTP route, not the request schema or the correct response.

Exact request fields/types, success reply fields/types, matching zbi.pcap event, and the next outbound PvE request after successful selection are all **UNRESOLVED**. They must be traced from exact 1.39 request/response DTO metadata, caller/serializer and callback, then correlated with capture order. Do not guess field tags, response bytes, or next request. No APK build.

Detailed confirmed-vs-unresolved ledger and next evidence steps: `PVE_WEAPON_SELECTION_INVESTIGATION.md`. Scope remains Slice 1 only: Revolta Mortal (mode 101), Normal. Smokey remains excluded as a PvE reference.


## 2026-12-31 — Separate LDPlayer graphics whitelist finding

User reports the same 1.39 build in LDPlayer 64-bit shows High FPS, Shadow and Brightness rows. High FPS visibility confirms the selected row has bShowHighFramerateUI=true. Shadow visibility can come from either an existing ShowShadow PlayerPrefs key or the row's bEnableRTShadow flag. Brightness is not in the DevSpecWhitelistData schema and needs a separate UI-gate trace. Nothing here proves a Pad 6 match.

Run #44 artifact `139-feature-method-decompilation` (ID 18253196056; SHA-256 `2e8231c3ef404573e1ad9ff439d86d332bdebae57a108692f7e05631a5d54112`) confirms the four matcher inputs:
- device model: `SystemInfo.deviceModel`, RVA 0x02314950
- CPU: `SystemInfo.processorType`, RVA 0x02313E98
- GPU: `SystemInfo.graphicsDeviceName`, RVA 0x02314168
- RAM: `SystemInfo.systemMemorySize`, RVA 0x02314048

`SetupSortPriority` (0x01E4BD18) receives exactly those four values. CPU/GPU populated row values are optional case-insensitive equality constraints; a mismatch resets row priority to zero. A configured RAM range changes priority when the current memory value is inside its bounds. Device model participates in the weighted `GetStringCompDistance` comparison; the exact distance routine is now queued as an analysis target. The exact LDPlayer runtime values and winning row are not in evidence, so we cannot attribute the match to one specific field. Keep this separate from weapon selection. See `LDPLAYER_WHITELIST_MATCH_INVESTIGATION.md`.

## 2026-12-31 — Zombie PvE weapon DTO recovery

Run #44 metadata also recovered TypeDefIndex 5233 `CSChoosePVEPrimaryWeaponReq`: `primary_weapon_id` is UInt32 and `group_id` is UInt64. Caller `UIModelPVE.ChoosePVEPrimaryWeapon` is at RVA 0x01564AC0; response callback is at 0x01565B5C. Numeric ProtoMember tags, concrete response DTO, callback success branch, and next request remain open. Analysis targets were added in commits 657809e5 and 9440d6a9; no new analysis run or APK build is claimed. See `PVE_WEAPON_SELECTION_INVESTIGATION.md`.


## 2026-12-31 — Weapon menu clarification and evidence correction

Slice 1 weapon menu is **main weapon only**: three slots total, with fixed bat melee and USP sidearm; MP5 is the default main weapon and other owned main weapons can be selected from Special or Character tabs. Round one starts with the player in a graveyard on the dedicated PvE map. Do not implement a four-selectable-slot system.

Re-audited the actual run #44 artifact (ID 18253196056). It confirms the DTO fields/types and method addresses but does not include the weapon method or ProtoMember generator machine-code bodies. Thus numeric protobuf tags remain unresolved; earlier generator addresses are not the tag values. `ChoosePVEPrimaryWeapon` callback metadata takes `HttpErrorCode` plus generic `Object res`; the concrete response DTO and whether generic success is enough remain unresolved pending callback disassembly.

Account evidence: `CSGetBackpackRes` exposes `selected_items` and `items`; `SelectedItems` includes `pve_primary_weapon_skin`; `CSSharedAvatarData` includes `pvePrimaryWeapon`; UIModelPVE exposes `PrimaryWeapon`, `AvatarDefaultWeapon`, `CurrentAvatarDefaultWeapon`, `AllPVEWeapons`, and `WeaponIsUnlock`. This supports an inference that weapon choices/current default are backed by account/shared-avatar state, but the exact MP5 ID, selected field flow, and `group_id` meaning remain unproven.

See `PVE_WEAPON_SELECTION_INVESTIGATION.md` for the full evidence classification. Next analysis: exact caller/callback + ProtoMember generator disassembly, then trace the Special/Character tab callsites. No build.


## Priority order (2026-12-31)
Make Zombie PvE playable first (Slice 1: Revolta Mortal / Normal). FPS toggle/graphics settings work comes after the PvE slice is playable and validated. Do not start the FPS-toggle implementation ahead of Zombie PvE. Weapon-trace work in this checkpoint remains analysis-only; no APK build.


## 2027-01-01 — Build #55 profile candidate checkpoint

Build #54 was tested on device: the authenticated session UID was 875943804; local-player spawn, camera following and touch controls all work. The remaining match is visibly replay-driven: captured name NeymarBBJr, Hayato, default-looking clothes and vest, MP5/bat/USP, automatic shooting/kills/magazine changes while stationary, then return to main screen. The return trigger is still unknown.

Build #55 changes only command 101's saved-profile fields:
- Nickname from the persisted local profile.
- Avatar ID from the persisted local profile (fallback 102000004, Adam).
- Clothing IDs from persisted equipment.clothes_ids (default [0,0,0,0]).
- UID remains the current authenticated MajorLogin UID.
- QWi remains 16777217; command 107 and 143 remain untouched; Step 1 remains +3000 ms.
- Skin color remains 5; captured skill list remains unchanged because no local skill selection is persisted.

Validation/build:
- Test #592 passed.
- Full Build #55 passed.
- Direct-PvE profile dry-run #40 passed: 1 command 101 rewritten; 22 command 107 and 9 command 143 unchanged; CRC7 and TEA round-trip valid.
- Artifact Barbosa139-srv-55, ID 18389055969, ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337.
- Signed APK SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c.
- Release URL: https://github.com/akshathgaming198028-cell/PrivateParty/releases/download/build139/Barbosa139-srv.apk.

Device validation is pending. Test Build #55 and provide srv139.log. After confirming profile identity, investigate shot/reload/magazine/kill message paths and the match-end cause. No gameplay logic has been added.

## 2027-01-01 — Direct PvE client-input stream decoded (analysis run #42)

### Evidence provenance
- Workflow: Analyze decrypted 1.39 UDP spawn payloads #42, run ID 53109647312, source commit 8d51d73aa18e5941ff0c3b57f08bd66c5dc0ead6, conclusion SUCCESS.
- Artifact: 139-decrypted-udp-payload-structure, ID 18389901547, GitHub artifact SHA-256 8f0bc5c3ffbf6ac265e485abb7e8bb1b21f92390ecbb29c4ca294f05dd232f73.
- The analysis separates the captured direct-PvE client-to-server UDP stream from the server-to-client replay stream. The extracted client stream is research-only and is not wired into the runtime server.
- Direct PvE capture counts: 24,543 client→server packets over 907,871 ms; 38,030 server→client packets over 913,244 ms.

### Observed input and state command counts

| Direction | Command | Known enum/name | Count | What is established |
|---|---:|---|---:|---|
| Client → server | 104 | RUDP_START_FIRE | 263 | Client emits firing-start/action packets. |
| Client → server | 105 | RUDP_STOP_FIRE | 241 | Client emits firing-stop packets. |
| Client → server | 133 | RUDP_START_RELOAD | 40 | Client emits reload-start packets. |
| Client → server | 134 | RUDP_STOP_RELOAD | 38 | Client emits reload-stop packets. |
| Client → server | 253 | RUDP_PVE_TAKE_DAMAGE | 1,589 | Client emits PvE damage reports; exact field meanings/authority still need handler disassembly. |
| Client → server | 248 | RUDP_FULL_AMMO | 6 | Client emits full-ammo-related packets; do not assume this is a server grant. |
| Client → server | 433 | RUDP_REQUESTREVIVE | 2 | Client emits revive requests. |
| Server → client | 207 | RUDP_WEAPON_AMMO_IN_CLIP_SYNC | 114 | Server stream carries magazine/ammo-in-clip state updates. |
| Server → client | 106 | RUDP_TAKE_DAMAGE | 470 | Server stream carries damage events. |
| Server → client | 107 | RUDP_DEAD | 22 | Server stream carries player-death events; this is not the zombie-kill command. |
| Server → client | 419 | RUDP_AI_DEAD | 185 | Server stream carries AI/zombie-death events. |
| Server → client | 431 | RUDP_PVE_ROUND_NOTIFY | 9 | Server stream carries PvE round notifications. |
| Server → client | 432 | RUDP_PVE_PLAYER_DAMAGE | 1,328 | Server stream carries PvE player-damage events. |
| Server → client | 435 | RUDP_NOTIFYREVIVE | 42 | Server stream carries revive notifications. |
| Server → client | 103 | RUDP_MATCH_END | 1 | An explicit match-end command is present. |

Counts are from the one retained direct Zombie PvE capture, not general 1.39 traffic. Command names are the current protocol enum labels used by the analyzer; exact payload field layouts are not yet fully mapped.

### Match termination — important finding
The server→client stream contains exactly one command 103 (RUDP_MATCH_END) at 900,442 ms. The same server→client stream continues with packets through 913,244 ms. Therefore the match-end signal is not merely the end of the captured UDP stream: an explicit match-end packet occurs about 12.8 seconds before the stream's final packet. This strongly identifies command 103 as the relevant end transition; the precise win/loss/result fields and client handler behavior still require disassembly. Do not simply truncate or exhaust the replay and expect the client to infer a result.

### Payload evidence and limits
- Commands 104/105 are 16-byte/14-byte decrypted payloads in sampled events; the common leading four-byte QWi is 01 00 00 01. The remaining bytes are preserved as opaque fields until the 1.39 structs/handlers are disassembled.
- Commands 133/134 are 12-byte decrypted payloads in sampled events. Their trailing fields differ; do not assign weapon IDs, timers or player IDs from byte patterns alone.
- Command 248 samples are 10-byte payloads. Exact fields remain unresolved.
- Command 253 samples are 95-byte payloads. It is frequent (1,589 packets) and is a strong candidate for the client-side PvE damage/hit report path, but exact per-field semantics and validation are not yet established.
- Command 207 samples are 12-byte server→client payloads. The enum identifies clip-ammo synchronization, but the exact weapon ID, clip count, reserve count and player identity offsets still need the receiving handler/serializer.
- Command 103's one sampled payload is 3 bytes (03 02 00 after decryption). This is not enough to label the result as win or loss without the enum/handler evidence.

### Server-authoritative work implied by the capture
The client→server stream supplies input/action reports; the server→client stream supplies authoritative-looking ammo, damage, AI-death, round, revive and match-end updates. A real playable PvE server must stop replaying the captured values and maintain its own per-session state for firing/reload validation, weapon clip/reserve ammo, zombie health/death, player health/death/revive, round progression, and final match result. It must then emit the corresponding 207/106/107/419/431/432/435/103 updates from that state as appropriate.

Not yet proven: whether each 104/105/133/134 input receives a direct acknowledgement, which messages the client requires before updating local visuals, whether 253 is a client hit report or a separate PvE damage notification with additional conditions, and the exact response/replication order. No one-to-one request/response mapping is claimed from counts alone.

### Next exact research step
Disassemble the 1.39 RUDP command dispatch and receive handlers for 103, 104, 105, 106, 107, 133, 134, 207, 248, 253, 419, 431, 432, 433 and 435. Recover serializer field offsets/types and callsites, then correlate those with the packet samples and event timestamps. In parallel, finish the active run #228 spawn/waiting-room method pass. No gameplay logic or APK build is authorized until the handler contracts are mapped.

## 2027-01-01 — Fire/reload/ammo method evidence from exact 1.39 disassembly run #228

Evidence: Inspect 1.39 spawn and waiting-room methods run #228, ID 53109647491, artifact 139-spawn-narrow-method-bodies ID 18388759425, GitHub artifact SHA-256 e2457e72c118483443659f29388cbda3c0f6fd9e97da8e69bc02c457d382f939.

Confirmed outgoing client action paths from ARM disassembly:
- PlayerNetwork.StartFiring at RVA 0x00951D10 calls GameFacade.Send with message ID 0x68 (decimal 104).
- PlayerNetwork.StopFire at RVA 0x00951A48 calls GameFacade.Send with message ID 0x69 (decimal 105).
- PlayerNetwork.OnWeaponReloadStarted(float) at RVA 0x0094E524 calls GameFacade.Send with message ID 0x85 (decimal 133).
- PlayerNetwork.OnWeaponReloadFinished() at RVA 0x00954158 calls GameFacade.Send with message ID 0x86 (decimal 134).

Confirmed receive/replication methods:
- PlayerNetwork.SyncStartFire(byte) at RVA 0x00952FC4.
- PlayerNetwork.SyncStopFire() at RVA 0x0094AC4C.
- PlayerNetwork.SyncStartReload(float) at RVA 0x00954A6C.
- PlayerNetwork.SyncStopReload(HhTcxLg) at RVA 0x0095012C.
These method signatures establish the client-side fire/reload state update paths. They do not establish that every local input requires a distinct acknowledgement; the exact command-dispatch-to-handler mapping is still being resolved.

Ammo-in-clip path:
- PlayerNetwork.SyncWeaponAmmoInClip(YNZT) at RVA 0x0094F808 receives DTO YNZT.
- Exact 1.39 metadata identifies YNZT fields: QWiJtu0081D uint at object offset +0x08; JPtvYsD uint at +0x0C; MEU_ifX uint at +0x10.
- The method reads the two uints at +0x0C and +0x10 and passes them to 0x01609608, metadata name lu0080_Ek_l(uint,uint), which spans 0x01609608–0x016096DC. Thus both values feed the player weapon-ammo state update. Their individual semantic labels (clip vs reserve or another pair) still require the receiving helper/dataflow trace.
- Capture evidence remains: command 207 appears 114 times server→client, with 12-byte decrypted payloads consistent with QWi plus two uint fields.

PvE kill counter:
- Player.OnPlayerPVEKillCountChanged(uint32,uint32) exists at RVA 0x00919940. This proves a two-uint PvE kill-counter update method exists, but does not yet prove which network command invokes it.
- The direct-PvE capture contains 185 server→client command 419 (RUDP_AI_DEAD) events and 22 command 107 (RUDP_DEAD) events. Command 107 is player-death state, not the zombie-kill notification.
- The precise command-419 handler and the connection to Player.OnPlayerPVEKillCountChanged remain unresolved pending the handler-dispatch pass.

No gameplay implementation or APK build was performed. Keep the current replay unchanged until message DTOs, field meanings, dispatch registrations and state transitions are proven.

## 2027-01-01 — Match-end handler and result DTO confirmed (run #229)

Evidence: exact 1.39 narrow disassembly run #229, workflow ID 53110110964, artifact ID 18390260760, GitHub artifact SHA-256 34324efb186bc4ab541a6cc2c866cd729197171519a8f05de2b4b4a5a0e2663f.

- Exact handler: RobotClient.GameBase.OnMsgMatchEnd(GSwbdM_) at RVA 0x024027F8.
- DTO: GSwbdM_ (TypeDefIndex 4616), fields GcgApGW byte at object offset +0x08 and z_NOyuC ushort at +0x0A.
- GSwbdM_.UnSerialize at RVA 0x0224B8A0 reads one byte into +0x08, then one ushort into +0x0A. This matches the captured decrypted command-103 payload of three bytes: 03 02 00.
- The OnMsgMatchEnd body does not read its res argument or either DTO field. It checks the GameBase state at this+0x14, returns if the state is already 2, changes state 1 to 2, dispatches several match-end UI/event callbacks (event IDs passed include 0x64, 0x67, 0x65, 0x6B and 0x6E), then marks the GameBase completion flag at this+0x18.
- This proves the client has an explicit match-end handler and that command 103 is not merely a stream-exhaustion marker. The direct PvE capture's command 103 occurs at 900,442 ms while server packets continue through 913,244 ms.
- The two DTO fields are not interpreted by this handler. Do not label 03/02 as win/loss based on this code. The handler is the explicit terminal transition; result presentation may be populated elsewhere.
- RobotClient.GameBase.OnMsgPlayerDead(yqE_RGM) is at RVA 0x0240259C. It reads the message's +0x08 value and updates the GameBase/player-death path. This is distinct from the AI-death event command 419.

Important boundary: the registration trace still reports delegate targets unresolved for command 103. The exact named handler + matching DTO type/shape is strong handler evidence, but the command-to-delegate registration edge should still be closed before implementing.

Next: inspect the match-end UI event subscribers / result model to learn where win/loss is supplied; resolve registration table pointers for command 103 and 419; map the AI-death and command-253 damage handlers; disassemble ammo helper lu0080_Ek_l(uint,uint). No gameplay logic or APK build yet.


## 2027-01-01 — Latest checkpoint: Build #54 confirmed; Build #55 pending device test

Build #54 device test confirms local ownership, camera follow and responsive touch controls. The captured match profile remains visible (NeymarBBJr/Hayato, captured clothes/vest); recorded fire, ammo, damage and zombie kills continue independently of the user's live inputs. This is expected from the current replay architecture.

Build #55 changes only command-101 profile fields to the persisted local nickname, avatar (Adam fallback 102000004) and clothes. Current session UID, QWi 16777217, commands 107/143 and Step 1 +3000 ms remain unchanged. Test #592, dry-run #40 and full APK Build #55 passed. Artifact ID 18389055969; ZIP SHA-256 6579f47fb4e2e4c2e1ca0d1a8a612999949729a3058f0b8a1b55354239d94337; signed APK SHA-256 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c. Device test pending.

The direct Zombie PvE message map is in `docs/research/139-pve-gameplay-message-map.md`. Inputs: 104/105 fire, 133/134 reload, 253 PvE damage; ammo state: 207; damage feedback: 432; AI death: 419; round: 431; match end: 103. The captured command-103 result is TimeOut (enum 3), and it arrives 12.8 seconds before the stream's final packet. No gameplay logic has been added.

Next: test Build #55 and provide srv139.log. Then design the local authoritative PvE state engine; do not start gameplay implementation until the profile test is confirmed and the user authorizes that phase. Preserve +3000 ms Step 1 and command-101 ownership/QWi invariants.


## 2027-01-01 — PvE serializer follow-up (#232)

Run #232 disassembled the command serializers and ammo helper. Command 104's _C_BTOw_Serialize writes four 32-bit fields (QWi, weapon ID, tick, READY/FIRE state); command 133's Zaf_MKF_Serialize writes QWi, reload-duration float and weapon ID. Command 134's BDVMLj__Serialize writes QWi, int and uint (12 bytes). The captured command-105 payload is 14 bytes, so its last two bytes remain unexplained and must not be treated as padding.

Command 207's PlayerNetwork.SyncWeaponAmmoInClip passes the two DTO uints at +0x0C/+0x10 to _BB_wuZ_lu0080_Ek_l at 0x01609608. Capture samples (weapon 100001, ammo 48) and (weapon 100009, ammo 20) strongly identify these as weapon ID and magazine count; the message has no separate reserve-ammo field. Command 253's serializer is confirmed as hSwTHu007FP_Serialize at 0x02251C4C.

Build #55 profile scope: nickname/avatar/skin colour/clothes only; it leaves skills and weapon-skin pairs unchanged and does not alter the separate PvE main-weapon selection. Bat and USP are fixed; MP5 is the default main weapon. Run #233 is pending to close the production command-handler MethodInfo mapping. No gameplay logic changed.


## 2027-01-01 — Handler registration MethodInfo mapping closed (run #233)

The registration trace now maps command 103's MethodInfo pointer 0x02E00634 to UekDT_u_dyu0080wQUb at code RVA 0x00AC7FA8. Registration callsite 0x00AD8F94; delegate creation 0x00AD8F68. Command 133 maps to UekDT_u_au0081u007FW__F at 0x00AE3644; command 134 maps to UekDT_u__q_YstJ at 0x00AE11F8. The raw runtime delegate function-pointer table remains unresolved, but MethodInfo-to-code mapping confirms the handler identities.

Run #233: workflow ID 53113414574; artifact ID 18390799982; SHA-256 5095484bc936444da1d9638a79ba9ede374323cddf1593f8420b077c812abdd9. Static analysis only; no gameplay logic changed.


## UDP ping / reliable ACK diagnostic checkpoint — 2027-01-01

The 1.39 type metadata confirms C2S_UDP_Ping_Req and S2C_UDP_Ping_Res both carry the same Int32 SendTickCount. The client response callback is UekDT_u.jju_u007FWs(S2C_UDP_Ping_Res) at RVA 0x00AEAFE4; its exact RTT calculation and handler registration constant still need narrow disassembly.

A concrete server gap was found: srv_139.py previously echoed only cmd=2 four-byte heartbeat packets and handled cmd=2 six-byte reliable ACK bitmaps; it had no cmd=3 response branch. A diagnostic source patch now echoes cmd=3 with the same 4-byte SendTickCount, logs client tick/server receive/server echo/server turnaround, logs legacy cmd=2 heartbeat timing, tracks reliable sent/ACKed/pending/expired counts, and logs packets dropped after three retries. Captured cmd=3 replies are suppressed from replay to avoid stale SendTickCount responses. No gameplay state, ammo, match replay deadlines, or timer logic was changed.

Commits:
- 05644f26a3bc896aee721a9acada6455ef65dcd3 — live cmd=3 echo and diagnostic counters/logs.
- bbcd00585d2155ed39306d8720f5786854323a5f — suppress captured stale cmd=3 replies.

Assessment: missing live cmd=3 echo is currently the strongest concrete explanation for 999+ ping. Replay scheduling can create short bursts/CPU contention, but the separate receive loop and average Zombie replay density (~41.7 packets/s) do not by themselves explain the reported ping. Full packet-spacing distribution and device RTT evidence are still needed to rule out burst effects. Server turnaround is not client RTT; the client computes true RTT when it receives the echoed tick.

Protocol test run 53117360131 passed on the first diagnostic commit. Follow-up run 53117480459 is running on the latest source commit bbcd00585d2155ed39306d8720f5786854323a5f. Candidate build runs 53117360123 and 53117480529 / incremental build 53117360121 and 53117480500 are overlapping; use only the newest successful candidate. No device match log has been captured yet, so actual ping/ACK counts are not yet known. Do not begin the ammo candidate until one match log confirms cmd=3 request/echo and final reliable ACK accounting.

Full evidence and log schema: docs/research/139-udp-ping-rtt-ack-diagnostics.md.

## Ping-response APK candidate delivered — 2027-01-01

Incremental build **#201** (run ID 53117480500) succeeded on commit bbcd00585d2155ed39306d8720f5786854323a5f. Artifact: `legendary-barbosa-139-match-replay-candidate`, ID 18393127627. APK: `Barbosa139-match-replay-candidate.apk`. APK SHA-256: `b915281045f8b334d76f1d8c5ed9457fea59bcd29b8c73a694dc053ad7fdaac9`. Direct artifact: https://github.com/akshathgaming198028-cell/PrivateParty/actions/runs/53117480500/artifacts/18393127627

This candidate is based on the known-good Build #55 APK (base SHA 1efb0d2e1340814519f5eb8be797ffe07faf290cef67220238092bf5f1f7dd1c). CI states original client APK entries were copied and only app.imy replaced. Delta is ping cmd=3 echo + server diagnostics and embedded data packaging; no gameplay/ammo/profile changes. Profile and Step 1 +3000 ms remain unchanged. This is the candidate to install for ping testing; no post-fix device match has been run yet.

Run #235 disassembly confirms command-3 response callback UekDT_u_jju_u007FWs at 0x00AEAFE4, registered at callsite 0x00AD8C34. It reads response SendTickCount at +0x08 and passes it to GCommon.PingCounter.PushPingPack(int) at 0x01A8C9B0. Run #236 adds PingCounter internals for exact RTT calculation.

For device validation, compare client cmd=3 send count with count of `UDP PING cmd=3` lines in srv139.log (previous bad match had 87 client sends). Server lines report client tick and server receive/echo/turnaround; server_turnaround_ms is not true client RTT. Read actual ping from the client display/log. Reconcile reliable_sent/acked/pending/expired counts and expiry logs. Ammo remains on hold.


## 2027-01-01 — Device-confirmed UDP ping fix and ammo gate lifted

User tested the correct incremental candidate #201. Device ping now displays approximately 17–18 ms (previously 999+). Device log review reports 95 live command-3 echoes and ~0.1–0.2 ms server-side turnaround. Ping fix is accepted.

Reliable counters are in `srv139.log` at `/sdcard/Android/data/com.tech.barbosa/files/srv139.log` and, where available, `/sdcard/Download/srv139.log`. Search for:
- `UDP ACK cleared=...` (only ACK batches that remove at least one pending sequence are currently logged)
- `UDP RELIABLE expired ...`
- `UDP <stage> replay finished ... reliable_sent=... reliable_acked=... reliable_pending=... reliable_expired=...`

The user reports these counters were not visible in the log they reviewed. This is not evidence of failed ACKs: zero-clear ACKs are intentionally silent, and replay-finished counters appear only when the stream sender reaches its end. If still absent, investigate the full active log and whether the replay finished or failed. Add unconditional ACK-received diagnostics in a later diagnostic-only update if needed.

Correction: tested command-101 profile rewrite shortened decrypted payload 555 -> 554 bytes; encrypted wire length remained 580 bytes and CRC7 changed/validated. Device accepted it. Earlier wording that payload length was preserved was wrong. See `docs/research/139-udp-ping-rtt-ack-diagnostics.md`.

Ammo test is now authorized in principle, but do not decrement on command 104 merely because it is named START_FIRE: the DTO represents a fire-state transition (READY/FIRE), not yet proven one packet per projectile. Before the one-shot candidate, prove the discrete shot event and command-207 payload/encryption/sequence contract. Keep the candidate to one validated shot, one clip decrement, one command-207 send, and suppression only of recorded command-207 updates for that weapon. Keep ping diagnostics and the profile rewrite unchanged. Keep Step 1 at +3000 ms.


## 2027-01-01 — Classic BR join and one-shot evidence pass queued

Added `tools/analyze_139_br_join_and_ammo.py` and extended `.github/workflows/build-139-mode-streams.yml`. The analysis will decrypt Classic BR waiting-island and battle streams using the captured matchmaking secret, count command-101 joins separately and together, parse UID/QWi and the full 1.39 profile layout, compare payload lengths/layout against direct Zombie PvE, and report the command-104/207/253 capture samples for the ammo gate. Research only: this does not alter runtime behavior or build an APK. Workflow artifact will contain `br_join_ammo_analysis.json`.

Ammo implementation remains gated on identifying a real discrete-shot event and validating command-207 response wire semantics. Command 104's four uints are QWi, weapon ID, tick and READY/FIRE state; do not assume FIRE state packet equals one projectile.

BR/ammo capture analyzer committed at `e6498347d5abb2ecdc764ef34a9eb954a8f55ff8`; workflow integration committed at `2c87b5cf411e7c84a0ebd2e7b28acef2afde097e`. Awaiting workflow artifact containing decrypted join comparison and one-shot payload samples.


## 2027-01-01 — Ammo gate: command-207 wire fields confirmed; shot event still unproven

Command 207 YNZT is exactly 12 bytes / three little-endian uint32 values:
- Payload byte offset +0x00: QWi; DTO object offset +0x08.
- Payload byte offset +0x04: weapon ID; DTO object offset +0x0C.
- Payload byte offset +0x08: clip count; DTO object offset +0x10.

The receiver PlayerNetwork.SyncWeaponAmmoInClip(YNZT) RVA 0x0094F808 loads DTO +0x0C and +0x10, then branches to _BB_wuZ.lu0080_Ek_l(uint,uint) RVA 0x01609608. That helper looks up the weapon by the first argument and invokes its virtual ammo-update method with the second. Captured values:
- 00000000 a1860100 30000000 → QWi=0, weapon=100001, clip=48.
- 00000000 a9860100 14000000 → QWi=0, weapon=100009, clip=20.
No reserve field exists in YNZT. Do not assume QWi=16777217 belongs in the server→client 207 payload; captured QWi is zero and routing semantics need to be preserved.

The exact one-bullet event remains unconfirmed. PlayerNetwork.StartFiring 0x00951D10 sends cmd104 state; it does not prove a per-bullet event. PlayerNetwork.UpdateBehavior 0x00951E9C is a per-frame update, not proof of a shot. The active weapon type iM_O has candidate methods from metadata, but their executable bodies and callers still need focused disassembly. A narrow research-only disassembly extension was committed as a91159d17ac2fb8effe66c0a93b5b6ae4d962c99 to target weapon methods and the inventory ammo helper. No APK candidate was built.

User terminology correction: Modo Classico = Classic mode = BR. Treat these as aliases for the same capture/mode in future analysis; do not treat them as separate modes.
