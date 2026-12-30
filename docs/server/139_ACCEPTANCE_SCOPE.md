# Barbosa 1.39 — user acceptance scope

This document records the intended product behaviour for the private, standalone offline 1.39 restoration. Smokey 2022 is a working reference for the desired experience, not a source of assumptions about 1.39 internals. The two game versions differ; every 1.39 endpoint, asset, protocol field, UI path and native hook must be verified against 1.39 evidence before reuse.

## Product goal

Deliver a self-contained 1.39 installation that works without a PC/laptop server or external game services during normal play. A first-time user can launch, guest-login, create and retain a chosen in-game name, enter the main menu, access the intended modes and features, and play offline against bots.

## Phase 1 — first-install, account, main menu and progression persistence

Acceptance requirements:

- First install starts without a network-connection error or unrecoverable login failure.
- Guest login completes using the embedded/local offline path.
- First-time name creation is available; the chosen name is retained across restarts.
- Main menu and profile/bootstrap data load consistently.
- Backpack and loadout screens are accessible.
- Mode selection exposes the intended modes: Classic BR, Clash Squad and Zombie PvE. Speed Royale must not replace or hide the intended mode choices.
- Main-menu high-FPS and shadow options are visible and selectable, independent of device-tier UI hiding. Actual device capability may still constrain rendering stability; do not misrepresent unsupported hardware capability.
- Luck Royale / gacha interfaces are accessible: spins, random prize selection, incubator and prize/result flow.
- Clothing and collection items can be unlocked and equipped.
- Expansion-pack-dependent clothing/assets are available and wearable.
- Unlocks, equipped items, collection state, name and relevant profile/loadout choices persist after force-stop and relaunch.
- Main-menu announcement billboard displays exactly: "Welcome to Infernuzz's Offline Game".

## Phase 2 — PvP waiting island and complete match flow

For Classic BR and Clash Squad:

- Correct selected mode and map route into the corresponding waiting-island session.
- Local player character is actually created, visible, controllable and correctly attached to its camera.
- Remote bot/player entities are handled without suppressing the local player.
- Waiting-island scene and assets load; countdown and transition proceed normally.
- The match starts and remains playable after the waiting lobby.
- Results and return-to-menu flow are part of the eventual acceptance test.

The local character spawn/camera issue is a top-priority blocker. Static method discovery is not proof of runtime spawn; require a device trace and gameplay validation.

## Phase 3 — full match systems

After the preceding gates work, continue with the full match loop and gameplay systems, including safe-zone progression, loot, pickups, inventory/bag interactions, combat, bot behaviour, defeat/victory and results. Zombie PvE needs its own direct-start, wave, boss and results validation rather than being treated as a PvP waiting-island variant.

## Evidence and compatibility rules

- Smokey 2022 is a behavioural/reference build only. Do not copy offsets, protocol layouts, native libraries, package assumptions, assets or service responses into 1.39 without version-specific evidence.
- Preserve the 1.39 client and its own data/asset formats wherever possible.
- Separate static findings, captured traffic, automated tests, APK build/signing, and actual device results. Passing CI or producing an APK is not device validation.
- No claim of "fully offline", "guest login works", "bot AI works", "items persist", or "match playable" until the corresponding acceptance test has passed on device with external connectivity disabled.
- Keep the research ledger updated with evidence, blockers, test results, exact commit/workflow/artifact identifiers and remaining unknowns.


## Expanded main-menu and collection acceptance — clarified 2026-12-30

The main-menu target is the complete 1.39 feature set, not a thin login/menu shell. Where the original 1.39 client contains the corresponding screen and assets, the offline implementation must make the feature reachable and locally functional:

- Elite Pass / season-pass screen and its available 1.39 season content, including the requested Samurai Blood Moon and Cowboy Gunslingers themes where those exact assets/data are present in the 1.39 package or verified expansion packs.
- All intended Luck Royale categories: Incubator / turntable, Diamond Royale, Gold Royale and Weapon Royale. Each must open, show its own prize pool and costs, accept a local draw, select a valid prize, show the result and update owned items/currency consistently.
- Store, Armory, Redeem section, backpack, collections, profile and all intended main-menu panels.
- Character/avatar selection and customization; outfits, clothing, skins, banners, profile cards, pets and pet skins; weapon skins and loadout/equipment selection.
- Expansion-pack-dependent content must be installed/available locally and render correctly. A catalog entry alone does not count as an equipable item.
- All supported choices and progression must survive force-stop, app restart and device reboot: guest identity/nickname, avatar/profile selection, equipped clothes/skins, banner, pet and pet skin, weapon skins/loadout, owned items, currencies, draw/collection state, pass progress/claims and relevant preferences.

### Persistence is a product requirement, not a static-reply shortcut

Captured HAR/PCAP records are protocol evidence and useful bootstrap fixtures only. They are not the final account database. The completed offline build must maintain a per-install local profile/progression store (for example SQLite or an equivalent durable local database), validate each action against local rules/catalogues, mutate the stored state, and generate subsequent responses from that state. Restarting the app must not reset a created guest identity, purchases/unlocks, equipment, or preferences. No account-specific values from retained HAR captures may be copied into the user's profile.

A fixed captured response may be used temporarily to get a screen past a bootstrap gate, but that feature remains incomplete until its actions update durable local state and are verified after restart. Random draws must use the correct local prize pool and update owned-item/currency state atomically; the same draw must not award a different result merely because a static response is replayed.

### Runtime architecture clarification

The existing Barbosa 1.39 client remains the Unity/IL2CPP game. The integrated APK's `assets/chaquopy/app.imy` is an embedded Python service payload executed through Chaquopy; Python is the local HTTP/TCP/UDP responder and offline state/service layer, not a replacement for Unity rendering, scenes, animation, character control or game UI. Keep the finished installation self-contained: the Python services and durable local data must run inside the app, with no PC server or external service required during normal offline play.

### Character continuity across scenes

The same locally selected and equipped player identity must be used by the main-menu/profile UI, PvP waiting island and the full match. The waiting-island player must be a real local controllable character with the selected avatar/clothes/skins and correct camera; the full match must preserve that same player appearance and loadout. A static lobby profile card or remote replay entity is not sufficient. Pet/weapon appearance and actual gameplay equipment must be carried into scenes wherever supported by the original 1.39 client.

### Validation rule

A main-menu acceptance pass must exercise the listed screens and state changes, force-stop/relaunch, and verify that the same guest/profile/equipment/progression returns. Match validation is a separate gate: the same selected character must appear and remain controllable in waiting island and full match. A successful login or a visually complete menu alone is not a completed test.


## First gate clarified: working guest entry + real 1.39 mode selection — 2026-12-30

This is the first release gate, ahead of waiting-island and bot-match work. A candidate does not pass merely because it is a rebuilt/unmodified APK, opens to a network error, or displays a login shell. The first gate requires:

1. A clean first install launches the integrated candidate and reaches the local/offline login path without an external network-connection error.
2. Guest registration/login completes, first-time nickname creation is accepted, and the same guest profile is retained after force-stop/relaunch.
3. The actual 1.39 main menu loads, and its intended mode list is visible and selectable: Classic BR, Ranked BR (where the 1.39 client exposes it), Clash Squad, and the separate Zombie PvE / Death Uprising entry. Mode names and routes must come from 1.39 UI/assets and verified metadata, not a modernized replacement menu.
4. Selecting each mode must produce the correct local route/bootstrap response. PvP modes use the waiting-island flow; Zombie PvE starts its own direct PvE flow. A visible button without a functioning route does not pass.
5. The candidate is validated on a compatible device with external connectivity disabled. CI build/signature checks are supporting evidence only.

Training is not a 1.39 target mode and must not appear as a required feature or acceptance gate. Smokey's training code is reference-only and is not a reason to add a training menu entry to this restoration.

The local OAuth implementation now generates a durable per-install UID, Open ID, access token, refresh token and local session secret; validates the form-encoded grant shape and stored-token inspect shape; and no longer replays captured OAuth credentials. MajorLogin/GetLoginData rewrite local identity/session and nickname fields. HTTP-level CI covers grant, inspect, invalid-token rejection, MajorLogin, first-install blank nickname, nested UID and saved-name reload. This is PC/code-level evidence only: the actual first-install request order and acceptance of the locally signed MajorLogin session JWT still require device validation. The current mode router recognizes verified metadata for Classic BR, Clash Squad and Zombie PvE; Ranked's exact 1.39 request/notification tuple must be established before it is claimed as routed.


### Captured 1.39 mode list evidence — 2026-12-30

Two captured GameOpeningInfoRes notifications repeat the same three mode-name entries: ID 1 `MODO CLASSICO`, ID 15 `Contra Squad`, and ID 101 `Revolta Mortal`. These align with the verified Classic BR, Clash Squad and Zombie PvE metadata routes. The protobuf property-tag mapping remains a candidate pending the 1.39 ValueMember/runtime probe, but this is the strongest current evidence for the original 1.39 visible mode list. No separate Training or Ranked menu row appears in the captured list. Training is excluded; a separate Ranked entry remains unverified and must not be invented.
