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


## 2026-12-31 — 1.39 request DTO recovered from run #44 metadata

New evidence source: successful analysis run #44 (ID `52778899594`), artifact `139-feature-method-decompilation` (ID `18253196056`, SHA-256 `2e8231c3ef404573e1ad9ff439d86d332bdebae57a108692f7e05631a5d54112`), generated from exact 1.39 metadata/disassembly.

**CONFIRMED request DTO identity and fields**
- TypeDefIndex 5233: `CSChoosePVEPrimaryWeaponReq`, marked `ProtoContract`.
- `primary_weapon_id`: UInt32; backing field offset `0x08`; getter RVA `0x02575A30`; setter RVA `0x02575A38`; ProtoMember custom-attribute generator at `0x0041B3E8`.
- `group_id`: UInt64; backing field offset `0x10`; getter RVA `0x02575A40`; setter RVA `0x02575A48`; ProtoMember custom-attribute generator at `0x0041B3FC`.
- Caller: `UIModelPVE.ChoosePVEPrimaryWeapon(UInt32 weapon, UInt64 groupid, Boolean showTips, UInt32 httpOption)`, RVA `0x01564AC0–0x01564D4C`.
- Callback: `UIModelPVE+<ChoosePVEPrimaryWeapon>c__AnonStorey0.<>m__0(HttpErrorCode, Object)`, RVA `0x01565B5C–0x01565DB8`.
- Metadata also contains the string literal `PVEPrimaryWeapon` at VA `0x02E14C88`.

**Still unresolved**
- The numeric ProtoMember tags have not yet been decoded from the two custom-attribute generator bodies. Their generator addresses are now included in the analysis target script.
- The callback's response object has not yet been identified as a concrete response DTO; its success/error behavior and required response fields remain unresolved.
- The next outbound request/state transition after an accepted response remains unresolved.
- The request DTO proves the two semantic fields, but does not yet prove exact serialized bytes, HTTP headers, or whether additional transport metadata is added outside the DTO.

Analysis target updates:
- `657809e5cd8a64e1b57b17b75603c142d8e3a70e` adds the whitelist string-distance method to the focused disassembly target set.
- `9440d6a94e8f2c23057893793bc2365d4e1fff2c` adds the PvE weapon caller/callback, request accessors, and ProtoMember generator addresses.
- No new workflow run or APK build is claimed by those target-list commits.

The earlier route observation remains unchanged: the user's run #39 log showed two `POST /ChoosePVEPrimaryWeapon` calls and the local server returned UNKNOWN/empty replies. No gameplay test has occurred.
