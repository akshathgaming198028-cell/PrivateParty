# PrivateParty 1.39 — Continue Here

This is the short handoff pointer for resuming the 1.39 offline restoration after a chat limit or in a new conversation.

## Active source of truth

- Repository: `akshathgaming198028-cell/PrivateParty`
- Active research branch: `feature/legendary-139-aux-tcp`
- Always read the latest branch HEAD; do not switch to stale `main` or `claude-139-plan`.
- Detailed chronological ledger: `docs/server/LOCAL_MATCH_PROGRESS.md`
- Product acceptance scope: `docs/server/139_ACCEPTANCE_SCOPE.md`

The detailed ledger is authoritative for findings, exact commit/run IDs, caveats and next actions. Update it whenever a meaningful implementation, validation or research finding is completed.

## Current project goal

Restore original Barbosa Free Fire 1.39 as a standalone offline game: first-install guest login and persistent chosen nickname; main menu and modes; profile/backpack/cosmetics/gacha with persistence; correct BR/CS waiting-island local-player spawn and camera; full BR/CS match progression; separate Zombie PvE route; bots, results and return to menu. No PC server or external services should be required during normal final runtime.

## Current status — 2026-12-30

- Latest signed candidate was built from commit `6575f7690769fe6fa8e7841c7074b9abbb8b8c58`, workflow `52603572396`, artifact `18179643312`. APK SHA-256: `71ca63b2f9f7d0751551be4071572f18c3c90f11ee9a7f2cde994dd01777ca14`. Package `com.tech.barbosa`, version `1.39.0`, min SDK 15 / target SDK 28, ABIs `armeabi`, `armeabi-v7a`, `x86`.
- Protocol tests passed on latest code commit `2fff49c7d2b3d78594603fc86dbe8df668cfb891` (run `52604373910`). Expanded type-layout extraction for nested skill/pet/profile-slot types is running under workflow `52604373948`.
- No candidate has been validated on a physical device. The signed APK is a diagnostic candidate, not a guest-login/cosmetics/match-ready release. Do not call guest login, billboard display, character spawn, cosmetics, matchmaking or full gameplay working until device evidence exists.
- No install is requested yet: first confirm the registration command/field numbers, finish profile type extraction and review the remaining 8012/6674 and offline-customization blockers.

## Key confirmed research

- Exact 1.39 ARM32 metadata and IL2CPP types have been inspected.
- `UIModelLogin.RequestPlatformRegister(String nickname, UInt32 avatar_id)` and `PlatformRegisterReq/Res` exist.
- Generic typed HTTP requests use shared `HttpManager.RequestPost<T>` at `0x01BACA40`; `GameFacade.SendServerRequest<T>` is at `0x01BA6050`.
- Backpack, gacha draw, profile selection and manual-collection fetch have typed HTTP response mappings.
- A new Frida probe logs safe generic HTTP command names/type flags and login/register/profile stages without request bodies, tokens or nickname text.
- The current `POST /PlatformRegister` local handler is provisional: the route and protobuf field numbers still need runtime confirmation.
- `LoginProfileRes` is now mapped through `CSGetProfileListRes`, `AvatarProfile`, `AvatarSkillSlot`, `CSGetSkillListRes` and `PetInfo`. The retained HAR has five profile records while the current static reply has one minimal profile record. Exact ProtoMember tag numbers still need mapping; do not infer them from property order.
- The client contains the warning `AVATAR CUSTOMIZE IS DISABLED IN OFFLINE VERSION, PLEASE LOGIN!`; investigate the offline customization gate before claiming cosmetics work.
- 8012/6674 discovery and additional match-service ports remain unimplemented locally and require dependency analysis.
- The local billboard value is patched into embedded `assets/localConfig.json` and the version response; client display remains device-unverified.

## Immediate next actions

1. Recheck the latest branch HEAD, candidate build workflow and all checks.
2. Map exact ProtoMember tag numbers for `AvatarProfile` and `PetInfo`; then build a local default profile response without copying account-specific HAR values.
3. Confirm the exact platform-registration route and protobuf field numbers with the safe runtime probe.
4. Investigate the offline avatar customization gate and actual wardrobe/loadout mutation path.
5. Continue mapping 8012/6674 and the later match-service dependencies.
6. Update `LOCAL_MATCH_PROGRESS.md` with every meaningful finding and keep this handoff file concise/current.
7. Only request device installation when a focused test can answer a concrete unresolved question; the signed candidate is not feature-complete.

## New-chat resume instruction

In a new conversation, say:

> Continue PrivateParty 1.39 from the latest `feature/legendary-139-aux-tcp` branch. Read `docs/server/CONTINUE_HERE.md` and `docs/server/LOCAL_MATCH_PROGRESS.md` first, verify the current GitHub branch head and workflow statuses, then continue the next technical task without asking me to repeat prior context.

The Git documents persist independently of chat history. A new conversation should re-read them from the active branch rather than assume its cached summary is the newest state.
