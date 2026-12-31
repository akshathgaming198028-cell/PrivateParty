# PrivateParty 1.39 — Zombie PvE weapon selection investigation

Date: 2026-12-31
Scope: Slice 1 only — Revolta Mortal (mode 101), Normal.
Build policy: no APK build or runtime implementation in this investigation.

## Device observation

**CONFIRMED — user report from run #39:** Run #39 passed installation/server startup checks. The three “unavailable” lines are gone. TCP schedules and UDP streams load for modes 1, 15 and 101. The user has not entered Revolta Mortal and has not tested gameplay. The only PvE menu interaction was tapping the weapon option.

**CONFIRMED — user-reported server log:** The client issued `POST /ChoosePVEPrimaryWeapon` twice after the PvE weapon-menu tap. The current server returned `UNKNOWN` / an empty reply for both requests. This is a real unhandled HTTP route in the local server. It does not, by itself, reveal the protobuf field layout or the client-required response.

## Requested protocol findings

| Question | Status | Evidence / boundary |
|---|---|---|
| Does the route get called from the PvE weapon menu? | CONFIRMED | User's run #39 action + server log: POST `/ChoosePVEPrimaryWeapon` observed twice after tapping the weapon option. |
| Does the current server handle it? | CONFIRMED: NO | User reports UNKNOWN / empty reply twice. Current `docs/server/srv_139.py` has no `ChoosePVEPrimaryWeapon` route string/handler in the checked branch file. |
| Exact 1.39 request fields and types? | UNRESOLVED | Must recover the 1.39 request DTO/ProtoMember metadata and the caller's serialization path. No field tags/types are established by the route name or empty server response. |
| Exact 1.39 success reply fields and types? | UNRESOLVED | Must recover the response DTO and client callback/acceptance logic. Do not return an empty body or guessed success protobuf. |
| Matching `zbi.pcap` message / sequence? | UNRESOLVED | Need identify whether this menu selection is represented in the capture's HTTP traffic, TCP, or custom direct-PvE UDP stream; correlate exact direction, payload and timing. Packet count/command IDs alone do not identify semantics. |
| Next PvE request after accepted weapon selection? | UNRESOLVED | Requires tracing the 1.39 success callback and the next outbound request/callsite, then correlating it with the capture. Do not guess that it is match-start, spawn, or a particular route. |
| Has PvE gameplay passed? | NO — NOT TESTED | User explicitly has not entered Revolta Mortal. Weapon-menu tap is the only PvE interaction. |

## Required evidence collection

1. In exact 1.39 metadata, locate the request and response types referenced by `ChoosePVEPrimaryWeapon`; record TypeDef indices, field names/types/ProtoMember tags and method RVAs.
2. Trace the UI/controller button handler to the request constructor/serializer and the HTTP/transport invocation. Record the actual path, HTTP method, headers and encoded body shape without exposing live tokens.
3. Trace the response callback and its success/error branch. Record all required response fields, defaults, enum values and state changes.
4. Search the 1.39 `zbi.pcap` for the corresponding user-action sequence. Determine whether the weapon-choice request appears there; if absent, explicitly classify it as an HTTP flow not represented by that capture. Do not force-match unrelated UDP IDs.
5. Follow the success callback to the next outbound request or transition. Confirm the next step from both client call graph and capture ordering if captured.
6. Add a golden request/response fixture and route test only after the schema is established. No APK build until the Slice 1 wire and PC gates are met.

## Evidence discipline

- `PVEAISpawnPoint` and `AISpawnInfo` are relevant 1.39 PvE class leads for spawn/state research; their addresses and connected methods still require exact metadata/disassembly verification.
- `zbi.pcap` is the source for observed direct-PvE stream sequencing/timing, not proof that a particular command ID means “weapon selection”.
- Smokey is not a Zombie PvE reference; its BR/CS bot logic and Training behavior are excluded.
- Keep all conclusions scoped to 1.39 Revolta Mortal mode 101, Normal.
- No route behavior, request fields, reply bytes, or next-step request should be invented.

## Current conclusion

The immediate defect is confirmed: the local server does not answer the client's `POST /ChoosePVEPrimaryWeapon` call. The correct fix is blocked on the exact 1.39 request/response contract and the success callback's next transition. This checkpoint records the observed failure without fabricating a reply or claiming a gameplay pass.
