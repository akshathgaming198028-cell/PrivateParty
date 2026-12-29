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

- A CI candidate was successfully built from commit `3d188ec248be1e5f0c69c87ed02c918f0a53c387`, workflow `52603117918`, artifact `18178468640`. APK SHA-256: `2a6654f8f9cb3db8e560e682622a2b9d041f47551e8a78c6362fcc182607640d`.
- That APK is not the latest source candidate: a newer candidate build from commit `6575f7690769fe6fa8e7841c7074b9abbb8b8c58` was running under workflow `52603572396` at the time of the last status check.
- Protocol tests passed on commit `3d188ec248be1e5f0c69c87ed02c918f0a53c387` (run `52603117834`). Newer Frida/type-layout changes were pushed afterward; recheck their workflows before relying on them.
- No candidate has been validated on a physical device. Do not call guest login, billboard display, character spawn, cosmetics, matchmaking or full gameplay working until device evidence exists.
- Do not ask the user to install the older 3d188 candidate as the final test build. First confirm the newest candidate workflow has completed and review the current blockers in the detailed ledger.

## Key confirmed research

- Exact 1.39 ARM32 metadata and IL2CPP types have been inspected.
- `UIModelLogin.RequestPlatformRegister(String nickname, UInt32 avatar_id)` and `PlatformRegisterReq/Res` exist.
- Generic typed HTTP requests use shared `HttpManager.RequestPost<T>` at `0x01BACA40`; `GameFacade.SendServerRequest<T>` is at `0x01BA6050`.
- Backpack, gacha draw, profile selection and manual-collection fetch have typed HTTP response mappings.
- A new Frida probe logs safe HTTP command names/type flags and login/register stages without request bodies, tokens or nickname text.
- The current `POST /PlatformRegister` local handler is provisional: the route and protobuf field numbers still need runtime confirmation.
- The client contains the warning `AVATAR CUSTOMIZE IS DISABLED IN OFFLINE VERSION, PLEASE LOGIN!`; investigate the offline customization gate before claiming cosmetics work.
- 8012/6674 discovery and additional match-service ports remain unimplemented locally and require dependency analysis.
- The local billboard value is patched into embedded `assets/localConfig.json` and the version response; client display remains device-unverified.

## Immediate next actions

1. Recheck the latest branch HEAD, candidate build workflow and all checks.
2. Finish the expanded profile type-layout output and use it to repair the `LoginGetProfile` response shape.
3. Confirm the exact platform-registration route and protobuf field numbers with the safe runtime probe.
4. Investigate the offline avatar customization gate and actual wardrobe/loadout mutation path.
5. Continue mapping 8012/6674 and the later match-service dependencies.
6. Update `LOCAL_MATCH_PROGRESS.md` with every meaningful finding and keep this handoff file concise/current.
7. Only request device installation when the current candidate is the right build for a focused validation step.

## New-chat resume instruction

In a new conversation, say:

> Continue PrivateParty 1.39 from the latest `feature/legendary-139-aux-tcp` branch. Read `docs/server/CONTINUE_HERE.md` and `docs/server/LOCAL_MATCH_PROGRESS.md` first, verify the current GitHub branch head and workflow statuses, then continue the next technical task without asking me to repeat prior context.

The Git documents persist independently of chat history. A new conversation should re-read them from the active branch rather than assume its cached summary is the newest state.
