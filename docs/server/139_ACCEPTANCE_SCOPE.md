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
