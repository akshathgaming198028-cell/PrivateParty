# Legendary Barbosa 1.39 — local match progress

## Foundation and build method

- The incremental candidate starts from the existing `Barbosa139-srv.apk` release asset.
- It replaces only `assets/chaquopy/app.imy` with the updated embedded server module, preserves the rest of the APK entries, removes stale JAR signatures, then zipaligns and re-signs.
- It does not rebuild the client from the naked `BarbosaReferenceOG.apk`.
- The candidate APK passed the Python regression tests and APK v1/v2/v3 signature verification. It has not yet been device-tested.

## Native architecture coverage

The extracted native payload from the integrated candidate contains `armeabi-v7a` and `x86` IL2CPP libraries, plus metadata version 23. No `arm64-v8a` IL2CPP library is present in this base. The Xiaomi Pad 6 can run the 32-bit ARM build; the 64-bit-only Galaxy M56 cannot run this APK as currently packaged. M56 support therefore needs a separate compatible 64-bit client/native port or another verified Barbosa 1.39 build with arm64 support. This is a device-compatibility gate, separate from restoring match gameplay.

## Captured 1.39 endpoints now routed locally

| Service | Local endpoint | Evidence / behavior |
| --- | --- | --- |
| HTTP API | `127.0.0.1:8088` | Existing embedded HTTP responder |
| Lobby TCP | `127.0.0.1:10701` | Existing captured lobby conversation |
| Auxiliary TCP | `127.0.0.1:10702` | Captured initial hello ACK and short keepalive ACK |
| Match UDP | `127.0.0.1:10112` | Captured HELLO/ACK/WELCOME and heartbeat echo |

The captured login reply already pointed its first TCP endpoint at `127.0.0.1:10701`. Its second TCP endpoint was `129.121.41.138:10702`; the embedded responder now rewrites protobuf field 32 to `127.0.0.1:10702`.

The captured matchmaking-success TCP reply contained `129.121.41.138:10112` inside a nested protobuf message. The responder now rewrites that exact string to `127.0.0.1:10112`, adjusts nested protobuf lengths and the 24-bit TCP frame length, then replays the corrected response.

## Current UDP behavior — deliberately incomplete

The embedded UDP listener currently:
- answers the observed 28-byte HELLO with the captured 14-byte ACK and 40-byte WELCOME;
- echoes the observed 12-byte heartbeat;
- accepts/logs the 14-byte ACK shape;
- logs encrypted command-100 requests without logging their payload.

The 1.39 capture contains command-100 requests of both 780 and 868 bytes. The old PC responder only triggered its stream for the 780-byte form, so it missed the other observed variant. The new embedded listener recognises and logs both, but does not yet send match-state responses.

This is **not yet a playable match server**. Match-state serialization/encryption and reliable packet handling remain unfinished.

## Waiting-island / player-spawn investigation

The 1.39 export identifies a useful client path:

- `MatchGameClient`: owns `m_UDPSession`, receive buffers and `HandleRecvPacket()`.
- `MatchGame.OnSyncReplicationData()`: replication update path.
- `MatchGame.RegisterRepEntity()`: replicated entity registration.
- `MatchGame.GetCameraControllerManager()`: camera-controller access.
- `PlayerData`: includes player identity, team, nickname, last position, last forward vector and the runtime `player` reference.
- `RoomPlayerInfo`: lobby/profile fields such as account ID, nickname, ready state, banner and role; this alone is not proof of a spawned match entity.

The old Frida traces do not show hooks on `MatchGameClient.HandleRecvPacket`, `MatchGame.OnSyncReplicationData` or `MatchGame.RegisterRepEntity`. Therefore they do not establish that match replication reached the entity-registration stage. The 1420-byte player-related buffer is evidence of player data, not proof that a Unity player entity was created or that the camera attached.

## Next implementation gates

1. Reconstruct the 1.39 UDP session-key/encryption and packet-header behavior from the captured protocol and native/runtime evidence.
2. Implement reliable ACK/order handling rather than blind static packet replay.
3. Handle both observed command-100 request variants and produce valid 1.39 match-state responses.
4. Trace the replication path through entity registration, local player creation, camera attachment and movement.
5. Only then validate waiting-island countdown and transition into the full match.

The old waiting-island failure remains a regression test, not the project scope. The overall target remains the full offline game restoration across the agreed modes and maps.
