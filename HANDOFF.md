# PrivateParty handoff (read this first)

Last updated: 2026-12-01. Branch: `alpha-104-guest-offline`. Details and addresses: `BLUEPRINT.md`.

## 1. Goal
- A private, fully offline, explorable Free Fire-style sandbox, played on a tablet only.
- No servers, no payments, no bans, nothing online. Offline forever: remove network calls in code, not via a local server that can be switched off.
- Feel like a real online battle royale offline: working loot and weapon swap, safe zone, bots that fight back (kill the player, swap guns, hit hard).
- Keep the warehouse waiting room (40–45 s countdown, players visible before the plane). Do not drop it.
- Account naming (guest name prompt) is parked; keep in BLUEPRINT.md.
- Later: port to 1.39 / Barbosa (the friend's offline build). Its offline button exists in metadata but is hidden; native patches crashed there because of anti-cheat. Unverified.
- The user has no PC and cannot read logs. Test only on tablet. Give one concrete step at a time when blocked, but work autonomously otherwise and report at the end. Don't stop for routine updates.

## 2. Technical knowledge
- Target 1.0.4 Free Fire: IL2CPP, `lib/armeabi-v7a/libil2cpp.so`, 32-bit ARM, ARM mode, plain (not XOR). Unity 2017 era.
- Patching: RVA = file offset. Write ARM words little-endian. `B` = `0xEA000000 | ((target-(pc+8))/4 & 0xFFFFFF)`, `BL` = `0xEB...`. `bx lr` = `1eff2fe1`.
- Method names come from Il2CppDumper's `script.json` (release `work`: `alpha-1.0.4-script.json.zip`). Il2CppInspector fails on this build.
- Tools: capstone (disasm), keystone (assemble), `tools/patch_apk.py` (applies a spec JSON), CI workflow `patch-apk.yml` (input `spec` = file in `tools/patches/`; outputs APK to release `work`).
- Trigger a build via REST: `gh api repos/akshathgaming198028-cell/PrivateParty/actions/workflows/patch-apk.yml/dispatches -f ref=alpha-104-guest-offline -f 'inputs[spec]=<spec>.json'`. GraphQL `gh` commands are blocked in the sandbox; use `gh api` REST. Downloads: `gh api repos/.../releases/assets/<id> -H "Accept: application/octet-stream"`.
- Signing: all builds use the committed test key `tools/signing/pp-test.jks` (alias `pp`). The password is in `patch-apk.yml`. Same signer on every build means updates install over the old one. The repo is public: make it private, or move the key to a secret.

## 3. Progress (where we started → now)
1. Started from the friend's 2018 offline APK and the Barbosa 1.39 combined build. Found that native patches crashed there (anti-cheat).
2. Switched to the 1.0.4 alpha. Recovered method names via Il2CppDumper.
3. Guest button → `OnBtnLoginOfflineClick` (patch `alpha104_guest_offline`). Works: guest → lobby.
4. Play button → singleplayer entry `OnBtnEnterGameSGClick` (patch `alpha104_play_singleplayer`). Works: full map, parachute, shooting. This is the stable base.
5. Waiting room stub (`alpha104_waiting_room*`): crashed (literal-pool bugs, then `LoadAndRun` class init). Parked.
6. Pickup test (`alpha104_pickup_test`): 14 real items spawn in a ring from ItemTable/WeaponTable via a stub. No crash. Items show on the ground but are not pickable.
7. Pickup tap (`alpha104_pickup_tap`):
   - Found the tap handler `OnBtnItemActionClick` tail-calls `DoActionPickupItem`. Its offline branch only plays a sound and dispatches an event; it never adds the item.
   - Redirected the tail call to a stub that calls `DoActionPickupItemOffline(inv, uid, dataId, count)`.
   - Second bug: every pickup used uid 0, which collided with the starting item in `AddToInventory`'s dictionary, so every add failed. Fixed by passing the PickUp object pointer as the uid.
   - Build with both fixes is the current APK.

## 4. Latest test result (before the uid fix)
- Nothing pickable and nothing goes to the bag. Tapping gives no sound now.
- Weapons cannot be picked up or replaced. The player keeps AWM, USP, knife and UMP as main weapons.
- The uid fix should address the "no bag / no sound" part. Not yet verified on the tablet.

## 5. Open items (in order)
1. Verify pickup on the tablet (uid fix). Then check weapon take/swap: `AddToInventory` may not swap a held weapon, so the replace path needs tracing.
2. Ammo is infinite offline (`Weapon.IsInfinityAmmo` returns true when `[owner+0x74]==0`). Make it finite.
3. Safe zone (blue circle) does not run offline: `SafeZone.InitByMessage` / `OnMsgSafeZoneChanged` are message-driven. Drive it locally.
4. Bots: `AddAI` spawn loop exits early; roam/combat states not traced. Make them loot, swap guns, and fight.
5. Warehouse waiting room (parked, must keep).
6. Account naming (parked).
7. Overlay on Play (`UIMatchMakingWatingController`) and its timer (parked).
8. Later: 1.39 / Barbosa port.

## 6. Key addresses (1.0.4 RVAs)
See `BLUEPRINT.md` sections 1–9. Key ones: pickup tap `0xEC04C8` (tail call at `0xEC05E4`), `DoActionPickupItem` `0xA1EE00`, `DoActionPickupItemOffline` `0xA1EC08`, `AddToInventory` `0xA1E6EC`, `Guest` `0xED4F40`, `Play` `0xED197C`, `OnGameSetup` `0xD14008`, `SafeZone.OnFixedUpdate` `0xD0F20C`, `Weapon.IsInfinityAmmo` `0x35A5A8`.

## 7. Builds for the tablet
- Current: `Alpha-1.0.4-pickup-tap.apk` in release `work` (spec `alpha104_pickup_tap.json`).
- Install: the first install after this change needs one uninstall (the previous build was signed with a different key). Later builds install over it as updates.

## 8. Test result: v2 build (2026-12-01, tablet)
- Medkits and ammo go into the bag. Ammo does not count in the bag or in the gun (UMP). Gun ammo is not linked to the offline pickup.
- Medkit shows full HP: expected, since there is no damage yet.
- No pickup sound. The old online branch played it; the offline add does not. Add a PlayOneShot call in the stub.
- Weapons cannot be picked up or replaced.

## 9. Warehouse waiting room: what we know (not built yet)
- Play → `UIFrontEndScene.OnStartMatchMaking` (0xD229DC) opens the search overlay. The 5 s count-up is `UIMatchMakingWatingController.Update` (0xED9940).
- The warehouse scene comes from `LobbyServiceConnectionHandler.OnMsgMatchMaking` (0xA30678). It reads a server match message (fields at msg+0x4, +0x10, ...) and then calls `GameEngine.LoadAndRun<MultiplePlayerGameWaiting>` (shared 0x574CBC).
- Earlier stubs crashed inside LoadAndRun's class init (0x10B9288). The fix needs either a fabricated match message (offline "mimic online") or calling LoadAndRun directly after the class init is safe. Decision pending with the user.

## 10. Warehouse option 1 (fake match message): findings, 2026-12-01
- `LobbyServiceConnectionHandler.OnMsgMatchMaking` (0xA30678) is not just a scene load. It parses a server address from the message (`GCommon.NetworkUtils.ParseUrlAddrAndPort`, msg+0x8) and then opens a connection (around 0xA30940..0xA30990). A fabricated message must therefore skip the connect part and jump straight to the waiting scene's load (`LoadAndRun<MultiplePlayerGameWaiting>`, class ctor 0xA411E0).
- The crash at 0x10B9288 is IL2CPP's static class-init helper (lock on [class+0x60], flags at +0xB1). A SIGBUS there means the class pointer passed in was wrong or unaligned. Likely cause: a wrong GOT/MethodInfo pointer in the stub, not the warehouse logic itself.
- Next: fix the class/MethodInfo pointer for LoadAndRun, call it from the Play path after the overlay's 5 s, then fill the waiting scene with local players and bots.

## 11. v4 warehouse isolated test: crash (2026-12-01 18:07 log)
- Fatal signal 7 (SIGBUS), fault addr 0xe4aa6000, first game frame `libil2cpp` RVA 0x574D38 = inside `LoadAndRun<T>` (0x574CBC), in the class-init step (`bl 0x10B9288`) that runs on a class at a GOT slot loaded from RVA 0x574D0C. This is the same crash point as the earlier waiting-room attempts.
- So the stub reaches LoadAndRun, but LoadAndRun's own class-init for that GOT class faults. Either the class's static constructor needs game state from the normal flow (the isolated test skips it), or the GOT class pointer is wrong.
- Next: identify that GOT class (what is at [pc+0x74] from 0x574D0C), and check whether it is initialized earlier in the normal flow.

## 12. Warehouse slot search (2026-12-01)
- The warehouse method-reference slot (RVA 0x148FD5C) is read by exactly two code sites: `LobbyServiceConnectionHandler.OnMsgMatchMaking` (0xA30A10) and the original `UILobbyController.OnBtnLoginClick` (Play) dead-body branch at 0xED1B34 (the warehouse `LoadAndRun` call at 0xED1B40, which sits in the Play body that the singleplayer patch bypasses).
- No writer found with the literal+add scan, so the slot is filled at runtime by something not yet identified. Google's suggestion (a class initializer / rgctx setup) is unconfirmed.
- Consequence: any stub that loads the warehouse before the slot is filled crashes in LoadAndRun (same SIGBUS as v4).
- Next: find a store (`str`) into 0x148FD5C, or the generic-class setup that runs in the lobby, and call it before LoadAndRun.

## 13. Warehouse progress (2026-12-01 20:45)
- v9 result: loading bar completes, scene 1078 loads, no error 4, no crash. Screen is black.
- Cause: the warehouse scene loads but has no local room data. Chain: `MultiplePlayerGameWaiting.OnSceneLoaded` (0xA41264) → `MultiplePlayerGame.OnSceneLoaded` (0xA37BD0) → `MatchGame.OnSceneLoaded` (0xA34C74) → event handlers. Nothing adds the local player, map, camera, or room, because the server normally supplies that (OnMsgSyncGRIData 0xA41068, OnMsgMatchMaking 0xA30678).
- Singleplayer works because SingleplayerGame.OnSceneLoaded (0xD13BEC) calls OnGameSetup (0xD13FA8), which adds the AI and pickups.
- Next: a local equivalent of OnGameSetup for the warehouse (add the local player, set the room/GRI data, then the countdown). Need to find the warehouse's own setup entry point and what it reads.

## 14. Warehouse setup trigger (2026-12-01 20:55)
- The warehouse setup runs after the game-server connect: `MultiplePlayerGame.OnConnected(bool)` (0xA37E38) fires the connected event, then `OnGameServerJoinMatch(data)` (0xA38334) creates the match. Offline neither runs, so the room stays empty (black).
- Plan: call `MultiplePlayerGame.OnConnected(game, 1)` once after the scene loads, from the loading step's OnUpdateProcess stub (0xA3030C).
- Blocker: the current game object comes from GameFacade (SetCurrentGame 0xA1A510 writes a field after the flag at +0x2C; CurrentMatch 0xA1A9B4 reads its own field). Need the game-field offset, then a once-only guard so OnConnected is not repeated.

## 15. Warehouse room data blocker (2026-12-01 23:20)
- v10 result: scene loads, black screen, game loop runs (`MultiplePlayerGame:OnFixedUpdate`), join packets go out with no reply, then max resend.
- Room creation is `MultiplePlayerGame.OnGameServerJoinMatch(this, object[] data)` (0xA38334). With null data it exits cleanly. With data it reads `data[0]` (array element at +0x10), then looks it up through 0x35B070, which is a typed cast check (throws if the object is the wrong class).
- So a fake join needs a real typed server-record object (correct IL2CPP class and fields). Building that by hand in ARM stubs is not yet done and would need several test rounds.
- Decision pending with user: keep building the fake server record, or park the warehouse and go to gameplay work (ammo, pickups, weapon swap, safe zone, bots) which works on singleplayer.

## 16. v14 ammo (2026-12-02, built, awaiting tablet test)
- Build: `Alpha-1.0.4-v14-ammo.apk` (release `work`, spec `alpha104_v14_ammo.json`, commit 03c1311).
- Reserve = offline `[cd+8]+0x34` (cd = `[[weapon+0x20]+0x74]`), read by `GetConsumableCount` offline. Starts at 255.
- Reload (StopReloading offline `bne` at 0x35D78C → stub 0xED1980): takes min(reserve, requested) from the reserve, then the original offline clip add runs.
- Ammo pickup (tap stub `bl` at 0xED1B40 → stub 0xED1C44): for dataIds 201–205 adds the pickup count to the same reserve field (ItemManager.get_instance + FindConsumableDataById 0xA273C0). Then tail-calls the sound stub.
- Known risk: pickup dataId assumed equal to the consumable id; the ammo bag entry still goes to the bag as before.
- Next after tablet test: loot removal from the level list, weapon slot by type, drop, bots, safe zone.

## 17. v19 result (2026-12-02): ammo works (tablet-confirmed)
- Stable build: `Alpha-1.0.4-v19-ammo-reserve.apk` (spec `alpha104_v19_ammo_reserve.json`).
- Confirmed on tablet: reload consumes reserve; picked ammo adds to reserve and appears in mag and bag; knife/USP switch OK; weapon pickup replaces first slot and shows on back; no crash.
- Root cause of earlier ammo crash: the pickup stub used an absolute GOT address (0x147ce18). Game base is runtime-relocated, so the slot must be read pc-relative (`add rX,pc,rX`), like the equip stub.
- Still open, in order: (1) loot duplicates on ground (remove picked items from level pickup list / destroy world object), (2) held weapon refresh in slot 1 (try Player.SwapWeapon 0xA4ED98 after equip), (3) drop, (4) safe zone, (5) bots (loot, swap, fight), (6) warehouse (parked).
- Debug tip: scanner summaries truncate frames; full tombstone (Fatal signal + #NN lines) is what finds the fault. Fault address equal to a GOT VA (0x147xxxx) means an absolute address bug.

## 18. Loot removal and drop research (2026-12-02, no build yet)
- Online removal path: `LevelContainer.SyncAction` (0xA29F20) → `UpdateInventoryList(this, isAdd, pickup, playerID)` (0xA2A0F0). isAdd=false → `DeleteInventory` (0xA2AC1C); isAdd=true → `AddInventory` (0xA2A5E4). Offline we can call UpdateInventoryList(lc, 0, pickup, playerID) directly after a successful pickup.
- Missing link: how to get the LevelContainer instance offline. No getter returns one (only `GameObject.GetComponent<LevelContainer>` 0xAEE1BC). Next: find the field in the Singleplayer/Match game object (or the GameObject the pickups belong to) that holds it, by reading OnGameSetup (0xD13FA8) / SingleplayerGame.OnSceneLoaded (0xD13BEC).
- Drop: `InventoryManager.DoActionDropItem(this, item, ...)` (0xA2270C). Online result path `OnResActionDropItem` (0xA228CC). Offline behaviour not yet traced.
- Replace-gun rule the user wants: old weapon dropped at player position, new one equipped into the same type slot (pistol → pistol slot, knife → knife slot, gun → empty gun slot or the current gun slot).

## 19. Loot container link (2026-12-02, research)
- Each spawned loot item lives in its own LevelContainer. `SingleplayerGame.AddPickup` (0xD1437C) takes `GameFacade.CurrentLevelObjectManager()` (0xA1A828), asks `LevelObjectManager.GetMaxContainerID` (0xA2DDE4), and builds the new container id as max+1. The name is built with `String.Concat` (0xA5F8A8) before the container is created.
- `LevelObjectManager.GetLevelObject(name)` (0xA2DD24) finds a container by name. `BaseLevelObject.GetObjectID` (0xFAFC38) and `GetObjectName` (0xFAFC30) expose the id and name.
- Loot removal plan: after a successful pickup, get the container for that pickup (by id or name), then call `UpdateInventoryList(lc, false, pickup, playerID)` (0xA2A0F0).
- Open: how a PickUp points to its container id, and the exact name format (the concat string literal).
- Bot requirements (user, 2026-12-02): cover use; low health → flee or hide; aggressive engage; some rush, some camp; use real weapons; loot; can kill the player. Build after loot.
- 1.39 base is the original clean XAPK, NOT Barbosa (user clarified).

## 20. v20 loot-destroy result (2026-12-02): pickups crash
- v20 (`alpha104_v20_loot_destroy.json`): every pickup (medkit, ammo, gun) crashes on tap. v19 is the last good build; reinstall v19 to play.
- The log shared after v20 is from before v19 (fault 0x147ce18 = the absolute-address bug fixed in v19), so it does NOT show the v20 crash. Need a fresh tombstone from v20.
- Suspects in the v20 destroy stub (0xED1B28): `Component.get_gameObject` (0xC42DD0) may not accept a PickUp (it may not be a Component), or Object.Destroy on the pickup object breaks the UI or the level list.
- Open question: ammo reserve cap. Picking 10 sniper ammo at 242 should show whether the reserve is capped at 250 by the game (unknown; our stub adds without a clamp).

## 21. v20 crash confirmed (2026-12-02 10:09:17 tombstone)
- Fault: SIGSEGV at 0x00000009 (null-pointer style) inside libunity.so, called from libil2cpp 0xED1B30 = the `bl Component.get_gameObject` in the loot-destroy stub.
- Conclusion: `COW.PickUp` is NOT a UnityEngine.Component, so get_gameObject on it reads garbage. The destroy approach is invalid for PickUp.
- v19 is the playable build (pickups work, ammo works; picked items can be picked again). Use v19 until the loot removal is fixed.
- Next idea: find how the level container (LevelObjectManager / BaseLevelObject) references the pickup's world GameObject (e.g. LevelContainer.InitAttachModel 0xA2BFAC attaches models from PickUp** arrays).

## 22. Loot link probes (2026-12-02, research only)
- Tap handler (0xEC04C8): UI controller holds the pickup at [this+0x2c] and calls DoActionPickupItem. No container reference there.
- Online removal handler OnMsgDelPickup (0xA3CB08): logging and CheckMatchStarted only; the real removal goes through LevelContainer.UpdateInventoryList (0xA2A0F0).
- Every route needs a LevelContainer instance; none of the getters I checked returns one directly. Candidate: LevelObjectManager.GetLevelObject(name) with the name built in AddPickup (prefix + container id, via String.Concat 0xA5F8A8).
- Build status: v19 is the stable base. No new loot build until the container lookup is proven.

## 23. Ammo reserve cap (2026-12-02, v19 tablet result)
- Reserve is NOT capped in our path: picking ammo at 255 gave 265 on v19. The ammo stub adds the count with no clamp.
- Decision pending: add an offline max (e.g. 300) in the ammo stub, or leave uncapped. Offline has no server cap, so uncapped is consistent with the sandbox.

## 24. Container naming (2026-12-02, metadata probe)
- Containers are registered and looked up by NAME: LevelObjectManager.Register (0xA2DA6C), GetLevelObject (0xA2DD24), SyncAction (0xA2E138). There is no ID-based getter.
- The name in AddPickup is String.Concat(prefix, containerId). The prefix comes from a runtime field ([[X+0x50]+4]), not a literal, so it cannot be read from metadata or the binary. Metadata has the word "Container" and the XML form '<Container Name="{0}" />{1}', which suggests the prefix comes from the level config.
- Options: (a) read the prefix at runtime with a stub that writes it to a log/UI (needs a build and a log), (b) find where LevelContainer.Awake/Init registers its name (Register callers), which gives the name directly.
- Status: loot visual removal still blocked. v19 remains the base.

## 25. Container registration (2026-12-02)
- BaseLevelObject.RegisterThis (0xFAFA60): LevelObjectManager.Register(lom, this+0x28 name, this). So each container's name string is at BaseLevelObject+0x28, set at creation.
- Still missing: the link from a picked PickUp to its container object. Options: (a) find a PickUp field holding the container/object id (needs a diagnostic build reading PickUp fields), (b) accept the loot visual limitation and move on to weapon rules, which also need the container.

## 26. Diagnostic plan for the container prefix (2026-12-02)
- Prefix chain (from AddPickup 0xD14504): static class X slot VA 0x148FBE0 (pc-relative, same method as the equip stub) → [X] → [+0x50] → [+4] = prefix string used in String.Concat(prefix, containerId).
- Diagnostic: UnityEngine.Debug.Log(message) at 0xC7B5D4 (static, args: r0 = unused, r1 = message) so the prefix shows in logcat.
- Blocker: the diagnostic stub needs about 44 bytes; the free slot at 0xED1B28 is 32 bytes. Need to free code space (e.g. shorten the reload stub, or move the sound stub) before building v21.
- Online path confirms the same idea: the server sends the container name back to LevelObjectManager.SyncAction (0xA2E138), which looks it up by name.

## 27. Defeat screen confirmed (2026-12-02, v21)
- v21 (`alpha104_v21_defeat_test.json`): picking an item calls Player.Dead (0xA32ED4) on the local player. Defeat screen, death animation and sound all work on tablet. v21 is the new stable base.
- Next: bots that damage and kill the player. Need the bot AI shoot / damage path (AddAI 0xD14014 spawns the bots).

## 28. Bot damage path (2026-12-02, research)
- Damage entry: Player.TakeDamage(this, baseDamage, damageSource) at 0xA4E3E8 (also overload 0xA4E370 with DamageInfo).
- Bot firing decision: COW.AI_CheckAutoFire.onExecute (0xFA2B14), inside the bot AI behaviour tree; AI_UserControl.CheckFiringState (0xFA3C60) also sets firing for the AI player.
- Plan (test, not realistic): hook the bot fire step so each bot shot calls TakeDamage on the local player. Fire rate comes from the bot's own weapon cadence, so no timer is needed. Hits regardless of aim/range for now.
- Remove the pickup-kill test trigger (v21) once bot damage works.

## 29. v22 result: bots never fire (2026-12-02)
- v22 is stable (no crash), but bots only run around holding a knife, never take out a gun, and never shoot. So PlayFireEffect never runs for bots, and no damage happens.
- Cause: bots don't arm a gun, and their auto-fire condition (AI_CheckAutoFire.onEvaluate 0xFA29BC) needs an enemy target and a gun in hand.
- Next: (1) arm bots: Player.SwapWeapon(this, slot) at 0xA4F2DC to a gun slot on each bot; (2) read AI_CheckAutoFire.onEvaluate for target conditions and make the player a valid target.

## 30. v23 result: bots still knife-only and roam (2026-12-02)
- v23 (UpdateAiming hook): no visible change. Bots keep roaming and never take a gun.
- Likely causes: (a) arming checks GetItemOnHand == 0, but bots always hold the knife, so SwapWeapon never runs; (b) the setter runs before the original UpdateAiming, which may recompute the target; (c) UpdateAiming may not run for AI players at all.
- Next options: getter hook on Player.get_LastAimingTargetFromWeapon (0xA4DD8C) returning the local player for bots (no ordering issue); arm bots by equipping a gun into their inventory (needs bot inventory + item objects); trace AI roam/combat choice (AI_RandomMove 0xFA2E10).

## 31. v24 result: bots ignore the aim target (2026-12-02)
- v24 (aim-target getter returns local player for bots): no change. Bots roam, do not use the knife, no damage.
- Conclusion: the bot decision tree (TBT) does not read LastAimingTargetFromWeapon for its roam/combat choice. Hooking leaf actions one at a time is guesswork.
- Next real step: map the bot TBT tree (the combat branch and the roam branch) from TsiU_TBTAction nodes, then change the branch condition rather than the target value. Large job, several builds.

## 32. Bot attempts v25-v27 (2026-12-02, all failed on tablet)
- v25 (`alpha104_v25_bot_autofire.json`): forced `GameControlSetting.IsAutoFireMode` true. Bots unchanged. Side effect: the player's own aim locked onto bots and auto-fired. This flag is the player's aim-assist mode, not a bot gate. Dropped.
- Tree wiring: the bot-only branch under `AICON_IsAutonomousAI` has only `AI_StartJumpOff`, `AI_RandomMove`, `AI_Idle`. The combat nodes (`AI_UpdateAiming`, `AI_CheckAutoFire`) are in the player-control branch, so bots never run them.
- v26 (`alpha104_v26_bot_fire.json`): stub at `AI_RandomMove.onExecute` (0xFA2F5C) meant to aim, swap to gun and fire. No effect, no damage. Hook was written (CI log confirms).
- v27 (`alpha104_v27_bot_diag.json`): visible test at `AI_RandomMove.onExecute` entry (0xFA2ED0), 5 dmg to the local player every 30 frames. No damage on tablet. So `AI_RandomMove.onExecute` does not run for these bots, and the roaming is driven by another path.
- Conclusion: the PlayerAITreeFactory tree is not what drives the singleplayer bots' movement, or bots use another AI entry. Next step needs a different search: find who calls `AI_RandomMove.onExecute` / the bot movement entry (xref search), or find the singleplayer AI manager that ticks bots.
- Status: bots parked until that path is found.

## 33. Waiting room progress (2026-12-02)
- Join handler `MultiplePlayerGame.OnGameServerJoinMatch(this, object[] data)` (0xA38334), decoded:
  - `this` is the MultiplePlayerGame instance (needed as r0). Not yet found how to get it offline.
  - `data` is an `object[]`: length at `[data+0xC]`, element 0 at `[data+0x10]`. If length is 0 it exits cleanly.
  - `data[0]` is cast with `0x35B070`, class pointer read from a GOT slot (`ldr r1,[r1]` at 0xA38468). A wrong type throws.
  - Cast result `sl` is the server record; later reads at `[sl+0xC]` and onward.
  - Before the cast it runs `Match.Destroy` (0xA31334) if `this+0x2C` is set, and `UIInGameScene.ClosePopup` (0xECA494).
- Exported IL2CPP helpers present in libil2cpp: `il2cpp_object_new`, `il2cpp_string_new` (VA 0x10B7068), `il2cpp_domain_get`. These can build the record object and the array without hand-made class data.
- Plan: (1) stub that creates the record with `il2cpp_object_new` and a 1-element array, (2) get a valid `this`, (3) call the join handler and see if the room appears, (4) add players and countdown.
- Status: no build yet. Blocker: a valid `this` for the join handler.
- Found where the current game lives: `GameEngine.LoadAndRun` (0xDE9F34) and `LoadPendingGame` (0xDEA1C0) store the new game at `GameEngine+0xC`. So `this` for the join handler = `[GameEngine+0xC]`, once the GameEngine instance is known.
- Still unknown: how to get the GameEngine instance from a stub (its Awake/cctor use a pool and a static slot; no simple `get_instance` seen). Next: find the static/instance reference used by the Play path or the lobby UI.
- Engine instance: `GameEngine.Awake` (0xDE8F28) stores `this` into a static slot. Easiest way to get it: hook Awake and save `r0` into the bss counter slot (0x14EE4B4). Not built yet.
- Generic thunk `LoadAndRun<T>` (0x574CBC) takes `this` = engine in r0 and an extra object in r1 (its +0x18 field feeds GetTypeFromHandle). Calling it from a stub needs that object; not yet found.
- Join handler with a zeroed `this`: `this+0x8` is null, so it exits early (0xA38894). A fake `this` needs a non-null UI object at +0x8 as well.
- Decision needed: waiting room needs several more investigation steps (engine save, thunk argument object, UI scene object at this+8) before the first test build.

## 34. Weapon drop research (2026-12-02)
- User report on v29 (no visible change): picking a gun swaps ours out and our old gun does not drop. The ground gun stays and is unpickable after pickup (same duplicate-loot bug).
- The game's own drop is network-only: `InventoryManager.DoActionDropItem` (0xA2270C) sends `C2S_RUDP_DropInventory_Req` and the server answers. Offline there is no server, so the drop must be built locally.
- Local pieces found:
  - Spawn: `SingleplayerGame.AddPickup(this, x, y, z, stack a, stack b)` (0xD1437C). The setup calls it with `this` = game, position from `Vector3.zero`, and two stack args = 0.
  - Item id: `Item.GetItemDataID` (0xA14508).
  - Remove from inventory: `InventoryManager.UnequipItem` (0xA22110), `UpdateInventoryCount` (0xA1FDAC).
  - Player position: `Player.GetAttackableCenterWS` (0xA45D84), return convention not yet confirmed (struct return).
- Blockers: the game object comes from the engine (`engine+0xC`). v29 saves the engine to 0x14EE4B4 but that is not verified yet. The stack args of AddPickup (a, b) and the Vector3 return convention still need confirming.
- Next: confirm the saved engine pointer on device (visible test), then build the local drop at the swap point.

## 35. Warehouse v32 crash (2026-12-02 14:35, logcat)
- v32 (Play → warehouse via LoadAndRun thunk): SIGSEGV at libil2cpp 0x574D3C, fault addr 0x18. Inside the LoadAndRun<T> thunk (0x574CBC). The second argument (r1) was null, so `[r1+0x18]` faulted.
- Cause: the generic slot at RVA 0x148FD5C is not filled at runtime when we call it. The file holds a relocated pointer, but `[[slot]]` is zero at runtime. Online, the slot is filled by a generic-instance setup that offline never runs (login reply path, IsLoggedIn='False').
- Tried to find the writer by scanning for code that computes the slot address (add pc literal) with a nearby store: 1856 candidates, too noisy, not found.
- Likely mechanism: IL2CPP fills generic method slots when the generic instance is first inflated. So the fix is to trigger that inflation (class init for the warehouse generic) before the load.
- Status: parked pending decision. Next option: trigger generic inflation via a class-init call, or fall back to the singleplayer path.

## 36. Loot and drop picture (2026-12-02, user confirmed)
- Ground pickup of a gun stays on the ground after pickup (duplicate). Replaced gun vanishes instead of dropping.
- Bag drag-drop: plays the drop sound, empties the slot visually, nothing spawns; gun stays equipped and returns when dragged back. Drop path is `DoActionDropItem` (0xA2270C), which sends a server request.
- Medkits and ammo stay pickable after pickup; HUD counts work; ammo has no cap (undecided).
- Knife shows a bullet/mag counter in our build; the original shows none.
- Decision (user): remove the fixed AWM and UMP; the match starts with the knife only.
- v33 Drop button test was the wrong button (quit controller). v34 added a world pickup in the bag drop path; no visible result reported yet.
- Found offline inventory APIs: `DoActionPickupItemOffline` (0xA1EC08), `AddToInventory` (0xA1E6EC), `RemoveFromInventory` (0xA22B34), `DoActionEquipItemOffline` (0xA21234), `UnequipItem` (0xA22110).
- Starting AWM/UMP source not found: not in `InventoryManager.Init` (0xA1DD00). Next: find who calls `AddToInventory` at start (or `LevelContainer.AddInventory`, 0xA2A1A8).

## 37. Bag drag gate (2026-12-02)
- Bag drag start (`UIInventoryItemDrapDrop.OnDragDropStart`, 0xECBD14): requires the slot's item object at `+0x58`. If null, nothing happens (no sound, no drop). Our picked-up guns currently give null there, so the drag never starts. Drop code (`DoActionDropItem`, 0xA2270C) is never reached.
- The item object is set by the slot's `SetUIData` (`UIHudInventoryWeaponSlotItemController.SetUIData`, 0xD2C68C), called from the bag refresh `UIHudInventoryController.RefreshItemList` (0xD2A57C).
- Offline pickup: `DoActionPickupItemOffline` (0xA1EC08) → `InstantiateItem` → `AddToInventory` (0xA1E6EC), which adds to a `Dictionary<uint, Item>` and dispatches an event via `CurrentGameEventDispatcher`. The bag refresh may not run on that event for picked items.
- Next: find the event the bag refresh listens to (`OnInventoryRefresh` 0xD2A4B8 / `OnInventoryDirty` 0xA23F70) and make sure picked items trigger it, or call the refresh after pickup.
- Gun replace bug (only first slot replaced) probably shares this binding problem.

## 38. Warehouse lobby: crash fixed, black screen from server dependency (2026-12-02)

- Crash after load: `MultiplePlayerGameWaiting.OnSceneLoaded` (0xA41264) reached `PlayerAnimComponent.PlayFireAnim` (0xA4EC2C). It reads the player from `[this+0x20]`, which held the float 0.2 (0x3E4CCCCD). Crash address in `Player.IsCrouching` (0xA17B20).
- Fix (v44/v45): in-place edit at 0xA4EC7C/0xA4EC80: `cmp r0,#0x40000000` / `blo 0xA4ED00`, so any value below a real object address is treated as empty.
- Result: no crash. A managed NRE inside Facebook AndroidWrapper is caught and harmless.
- Next blocker: black screen. The room sends `Send Join Game`, then `Game Client Connected, False` and `reach max resend count` (MatchGameClient 0xDEF794 / OnConnected 0xDEFD94). The room needs server room data.
- Room data handler: `MultiplePlayerGameMessageHandler.OnMsgSyncGRIData` (0xA41068). It is gated by `CheckMatchStarted` (0xA3A2CC) and a state flag at +0x10F. Nothing offline sets it.
- Singleplayer setup runs local calls only: `SingleplayerGame.AddAI`, `AddVehicle`, `AddPickup`, `Match.AddPlayer` (called from OnGameSetup 0xD13FA8). No server needed.
- `GameEngine.LoadAndRun` (0xDE9F34) stores the game type at engine+0x18, unloads any current game, then loads. The type decides both the scene and the match logic. The warehouse type is `MultiplePlayerGameWaiting`; the singleplayer type brings its own working logic but the singleplayer scene.
- Open question: separate the scene from the type, or feed the multiplayer type the server data it expects. Neither done yet.
- Notes: 0xEC258C is a UI item helper, not the singleplayer creator. Do not use it as the creator.
- Disassembly source: extract `lib/armeabi-v7a/libil2cpp.so` from `alpha/com.dts.freefire.apk`. The `og/` copy is still encrypted; do not disassemble it.
- Dump: `scratchpad/script104.zip` holds `script.json` (method name and address map).
- Room start: `0xA355B0` tail-calls `0xDF5104` (named `GCommon.ReplicationDataPool.SyncReplicationData`) only when the room object at +0x3C exists. Otherwise it runs the download-and-check step, which fails offline.
- `0xDF5104` drives the match from replication data: it calls delegates on the object's class (+0xC8/+0xCC and +0x28/+0x2C). Offline there is no replication data, so the match never starts.
- So the lobby needs a local replication feed (fake replicated objects) to start. That's a multi-round project, not one patch.

## 39. Login BAD_DECRYPT root cause (Smoky 2018 clone)

- The embedded vault is a native lib (lib/armeabi-v7a/libff2018vault.so) with JNI `VaultBridge.deriveKey(Context, String) -> byte[]`. Its Java side has no body (native only). The native code calls PackageManager.getPackageInfo, reads `signatures` / `signingInfo` / `getApkContentsSigners`, and `toByteArray()`. So the decrypt key depends on the APK's signing certificate, not only the package name.
- Consequence: any build signed with our test key (pp-test.jks) derives a different key from the original, so login fails with BAD_DECRYPT. This applies to the same-package "Smoky-2018-clone.apk" too, not just the renamed one. The uninstall-once workaround does not fix login.
- Also present: a TracerPid check and /proc/self/maps reads (anti-debug), so hooks need care.
- Fix options: (a) patch native deriveKey to return the key the original cert produces (needs the derivation worked out from the disassembly, JNI_OnLoad registers the natives); (b) feed the original certificate bytes into the signature read. Option (a) is the likely route.
- Status: not verified on device. Next: disassemble the registered deriveKey (Thumb mode, JNI_OnLoad at 0x150c), confirm the hash inputs, then compute the key from the original cert DER and patch.

- Native deriveKey is at vault.so 0x15A8 (Thumb, from JNI table entry 0x1EE4). Structure so far: reads /proc/self/status and strstr for "TracerPid:" (anti-debug), decodes obfuscated strings through helper 0x1338, then a chain of JNI calls starting at 0x16F4 (signature/package reads), with helper 0x9D4 further on. Key math not yet identified.
- Package name chosen: com.pvt.infernuzzz (18 chars, user approved).

- deriveKey details: helper 0x1338 decodes obfuscated strings (XOR with rolling key k = k*37+13 mod 256). Helper 0x9E8 is a SHA-256 compression (message-schedule constants match). So the key is a SHA-256 over app identity data read through JNI (getPackageInfo / signatures / toByteArray / package name). Exact input order and any extra mixing still need confirming against encrypted data in the APK.

- Vault blobs: assets/ffvault_code.smk (99,854 B) and assets/ffvault_data.smk (2,459,219 B), both start with magic "SMK2". Entropy ~7.95, so encrypted. Used in Python via vault_bootstrap.install_and_start (code_zip/data_zip bytes).
- Tried and failed to decrypt ffvault_code.smk: keys = sha256/md5/sha1 of (cert DER, package name, and combos), 16 and 32 byte, AES-CBC/CTR/GCM, with IV zeros or header bytes. No plaintext match. So the key is not a plain hash of these inputs. The native function likely hashes a crafted block from JNI reads (SHA-256 compression at 0x9E8 with a 64-byte block).
- Next option: emulate deriveKey (Unicorn/ARM-Thumb) with stubbed JNIEnv returning the original cert bytes. That gives the exact key without reversing the algorithm. Then patch the clone's native to return that key.

## 40. Vault decrypt solved (emulated deriveKey)

- Java `Le.a(ctx, assetName, tag, tag2)` decrypts assets/ffvault_code.smk (tag "code") and ffvault_data.smk (tag "data"):
  - header: "SMK2" (4 B), GCM nonce (12 B, bytes 4..16), then ciphertext+tag.
  - key = `VaultBridge.deriveKey(applicationContext, tag)` (32 B). Native deriveKey, emulated with Unicorn (scratchpad emu/derive.py) with stubbed JNI: returns the key for the given identity.
  - AAD = `<packageName>|vault_v2|<tag>`; plaintext = zlib stream containing a zip (Python code / game data).
- Verified: original identity (com.dts.freefireth + original cert) decrypts both blobs to zips.
- Clone key for com.pvt.infernuzzz signed with tools/signing/pp-test.jks:
  - code: 8b201720aea03bb8995897da300b384ff01ecf3b400614e38e185f12f65a5ed5
  - data: 524effdb2d0126e7994c9dd03eb75f696df4be1ddbb216a8812b259ca57b59cd
- tools/vault/infernuzzz_code.smk and infernuzzz_data.smk are re-encrypted for that clone (round trip verified). tools/vault/swap_vault.py replaces the assets; clone-apk.yml runs it when new_package is com.pvt.infernuzzz. Output name infernuzzz-clone.apk.
- Any other package name or signing key needs its own keys (same derivation).

## 41. Alpha 1.0.4: scope for a local server (investigation only)

- Alpha has no bundled server (unlike Smokey). Its APK strings point at official endpoints: client.vn.freefiremobile.com ports 8088, 9006, 9012, and several IP addresses.
- Decompiled C# (release work: cs.zip, id 816235414) has the protocol message classes under Assembly-CSharp/message (C2S_/S2C_ RUDP types) and GCommon networking (TCPSession, UDPSession, ServiceClient, MatchGameClient).
- Not yet found in the decompile: where GameConfig.ServerAddr / GameServerAddr / GameServerPort are assigned. Likely set at runtime from a login or config response.
- Needed for a local server: (1) find the address source and redirect it to 127.0.0.1, (2) map login and lobby message formats from the message classes, (3) implement those in a server bundled into the APK.
- Estimate: much larger than Smokey (which shipped its own server). This is a protocol reimplementation.

## 42. Alpha step 1: server table redirect (built, awaiting device test)

- Server table is in global-metadata.dat as string literals (version 21). Literals 7030-7050 hold the region IPs and URLs (ports 8088, 9006, 9012, and ABHotUpdates). Literals 8576-8580 hold the 10002-10006 game ports.
- tools/alpha/redirect_metadata.py rewrites them to 127.0.0.1 in place (shorter strings, same data index, length updated). tools/alpha/apply_redirect_apk.py applies it to an APK.
- Build: Alpha-1.0.4-redirect-only.apk (release work, spec tools/patches/alpha104_redirect_only.json). Clean 1.0.4 with no offline patches, so guest goes online and reaches 127.0.0.1:8088.
- Expected on device: guest login fails (no server yet). That proves the redirect. The failure text or screen tells us the next step.
- Note: Alpha-1.0.4-v19-redirect.apk still forces the offline guest path, so it does not test the server.
- Next: a local server on 127.0.0.1:8088 (HTTP login) inside the APK, logging requests to learn the real format, then reply.

## 43. Alpha step 2: embedded Chaquopy + logging login server (built, awaiting device test)

- Build: Alpha-1.0.4-server-capture.apk (release work; spec tools/patches/alpha104_server_capture.json).
- Contents: alpha redirect (127.0.0.1), Chaquopy armeabi-v7a runtime and assets from the 2018 APK, classes3.dex (2018 classes.dex, carries Chaquopy Java), classes2.dex (our launcher), app.imy with alpha_srv.py.
- Launcher: com.dts.freefire.srv.SrvBootProvider (36 chars), replaces com.facebook.FacebookContentProvider in the manifest. Android creates providers at app start, so it runs before game code. It starts Chaquopy via reflection and calls alpha_srv.start(filesDir).
- alpha_srv.py: HTTP server on 127.0.0.1:8088. Logs each request to /sdcard/Download/alpha_capture.log (falls back to app files dir) and saves bodies as /sdcard/Download/alpha_req_NNN.bin. Replies {"code":0,"msg":"alpha_srv capture"}.
- Needs storage permission granted to the game, otherwise the files go to the app's private folder.
- Next: read the captured request, then write the real login reply.

## 44. 2026-12-05: Smoky is the goal; 1.39 must match it (current plan)

Goal (user, final): 1.39 must behave exactly like the Smoky build: fixed "smokey" account, instant start screen, guest offline with no delays, lobby and match. No further versions after that, except a later alpha.

### How Smoky is built (verified)
- Base: 2018 game (1.16 style) with Chaquopy Python runtime (assets/chaquopy/*, app.imy, bootstrap.imy).
- Its server is inside the APK as an encrypted vault: assets/ffvault_code.smk (code) and ffvault_data.smk (data). Format: "SMK2" + 12-byte GCM nonce + AES-GCM ciphertext; AAD = "<package>|vault_v2|<code|data>"; plaintext = zlib stream with a zip.
- Keys: section 40. Clone keys for com.pvt.infernuzzz (pp-test.jks) are in HANDOFF section 40. Decrypting tools/vault/infernuzzz_code.smk with the known key gives the Smoky server source (13 files: server.py, mem_vault.py, android_runner.py, protocol/*, database/*). Extracted to scratchpad/vault/code (not in repo).
- Smoky server answers (decrypted server.py): /oauth/guest/register and /oauth/guest/token/grant (fixed tokens, uid 100000001), /oauth/token*, /oauth/user/info/get (nickname SMOKEY-DEV), Login (nickname from DB), GetPlatformProfile (protobuf: 1 external_id string, 2 external_type varint 1, 3 external_name string, 4 external_icon ""), ModifyNickname (opcode 73), TCP lobby on 10002..10006 and match server.
- Smoky's guest flow: no SDK network check on guest; fixed account (SMOKEY-DEV).

### 1.39 findings
- Metadata has the same offline pieces: OnBtnLoginOfflineClick, SwitchToOfflineScene, offlineScene, accountGuestAllowed.
- Name screen: UIAccountIDNickNameLoginWindowView, RegisterPanel, RequestNickName, NicknameReq, SetRandomName.
- Recorded /GetPlatformProfile reply was EMPTY (0 bytes). That is why 1.39 shows the name screen.
- Garena SDK code is identical in Smoky and 1.39. GGPlatform.login calls Helper.isNetworkConnected in both; Helper.isNetworkConnected starts with const/4 v2,#0 and returns v2 on failure.
- Dex edits (goto or return-true) grey the screen on the tab (sdk3, sdk5, sdk6). Only the no-dex-edit build (sdk4) boots on the tab.

### Builds (release "work")
- OG-139-offline-sdk4.apk: no dex edits, boots on tab. Offline login gives network error.
- OG-139-smokey-test.apk (spec tools/patches/og139_smokey_test.json): sdk4 + fixed GetPlatformProfile (SMOKEY-DEV). Tab with internet: boots, guest reaches main menu; name still shows the old name; modes and loading slow; offline: login screen, network error.

### Procedures
- Build: gh workflow run patch-apk.yml -R akshathgaming198028-cell/PrivateParty --ref alpha-104-guest-offline -f spec=<name>.json ; wait with gh run view; asset ids via gh api repos/.../releases/tags/work.
- Download asset: gh api -H 'Accept: application/octet-stream' repos/.../releases/assets/<id>.
- J7 (rooted, Oreo, LineageOS) setup after each reboot (adb shell su must be granted in the root app; check with: adb shell su -c id -> uid=0):
  adb shell su -c "mount -o rw,remount /system; chmod 644 /system/etc/security/cacerts/2a866b63.0; iptables -t nat -A OUTPUT -d 127.0.0.1 -p tcp --dport 443 -j REDIRECT --to-ports 8443"
  hosts line in /system/etc/hosts: 127.0.0.1 connect.garena.com 100067.connect.garena.com
- Server log: /sdcard/Download/srv_capture.log (requests, UNMATCHED lines, TCP frames). Send this file, not logcat.

### Open items (in order)
1. J7: su grant for adb shell (the setup command failed with permission denied). Then re-run setup, test offline (Wi-Fi to a network with no internet, mobile data off).
2. Name still INFERNUZZ on the 1.39 test: find the second source of the name (LoginGetProfile or cached data; clear app data once after install).
3. Modes and loading slow: the server returns empty or UNMATCHED replies. Use srv_capture.log to fill them from the Smoky server code.
4. Offline network check: decide between sdk4 + Wi-Fi-without-internet (no dex edits) and a dex edit (greys on tab).

## 45. Option 2 started: 1.39 protocol on Smoky's server (2026-12-05)

Decision (user): port the 1.39 protocol onto Smoky's server logic. Smoky's server is the 2018 protocol (JSON and 2018 protobuf), so its builders can't be reused as-is.

Findings:
- Replayed all 82 captured 1.39 requests against Smoky's decrypted server: all 200, but replies are 2018 JSON (MajorLogin = {}). Only GetPlatformProfile gives a usable name (SMOKEY-DEV).
- Smoky routes by opcode. 15 of the 49 captured 1.39 endpoints map to Smoky opcodes (MajorLogin 1, GetPlatformProfile 8, GetBackpack 11, GetFriend 13, ... UnlockProfile 70, ChangeClothes 72). 34 have no Smoky opcode.
- Field numbers differ: 1.39 MajorLogin has the token in field 8 and next-server in field 10; 2018 uses 13 for token and 10 for coins. So reply builders must be written per 1.39 schema.

Done: tools/alpha/schema139/dump_schema.py decodes official 1.39 replies into field-number schemas. Output tools/alpha/schema139/schema139.json (16 protobuf endpoints).

Next:
1. Name the fields (from the 1.39 client's behaviour and the Smoky field meanings).
2. Build the 1.39 replies in the offline server: account, nickname (fixed SMOKEY-DEV), backpack, store, friends (empty), and the endpoints that return 404 officially (answer the same way the game expects).
3. Lobby TCP and match UDP: 1.39 message formats still unknown. Capture them from the 1.39 client once it reaches the lobby, then port Smoky's tcp_lobby.py and match_codecs.py.

## 46. Offline button in 1.39 (native patch)

- UILoginController_UpdateLoginButtons (decoded 0xc6ecbc) hides the offline button when `UIModelLogin_get_CachedRegion` is empty: `String_IsNullOrEmpty` result decides `SetActive(obj[0x20], false)` at 0xc6ef14.
- Patch: BL at decoded 0xc6eee8 (String_IsNullOrEmpty) -> `mov r0,#0` (bytes decode to 00 00 A0 E3). On-disk bytes are XOR 0x4B encoded; `tools/alpha/patch_native.py` applies it with an expect check.
- Spec: tools/patches/og139_offline_button.json (+ server SMOKEY-DEV name fix). Built as OG-139-offline-button.apk (run 47527332131, success).
- Not verified on device yet. Identity of obj[0x20] as the offline button is inferred from the logic; the test will confirm.
- Open: high-FPS and shadow options in 1.39 are hidden; not started (user: not important now).

## 47. Handoff: 1.39 grey screen (state at end of 2026-12-05 session)

Goal: 1.39 (com.dts.freefireth) boots and runs offline with no Wi-Fi, no PC, no forwarder, like the Smoky 2018 build (fixed SMOKEY-DEV account, instant start, offline guest login).

Confirmed on device (user):
- OG-139-offline-identity.apk (release "work", identity dex rewrite, embedded offline server) BOOTS on tab and J7. Stable 1.39 base.
- OG-139-smokey-name.apk boots (user, earlier). Login offline gives network error (expected: Garena network check).

Failed on device (grey screen at boot):
- OG-139-offline-button.apk: native byte patch (4 bytes at decoded 0xc6eee8 in libil2cpp). Greys. Native edits break boot.
- OG-139-sdkhosts-offline.apk: all SDK hosts -> 127.0.0.1:8088, default host mode. Greys.
- OG-139-root-only.apk: only root SDK URL + region template -> 127.0.0.1:8088 (on the name base). Greys.
- OG-139-identity-root.apk: same root redirect on the confirmed-boot identity base. Greys. Rebuilt after server fix below (run 47536927516); still greys per user's last test.

Changes made this session (all in branch alpha-104-guest-offline):
- tools/alpha/patch_native.py + workflow step (native byte patches). Not usable (see above).
- tools/tools/src/DexHostRewrite.java: added "https://%s.connect.garena.com" to all-mode map (commit d9ac260).
- tools/alpha/srv/alpha_srv_offline.py (commit f15f45c): routes /app/, /api/, /game/, /pay/, feedback, analytics, logevent to JSON replies; app info, user info (SMOKEY-DEV), rebate, result 0. Based on Smoky's server.py handle_oauth fallback (vault/code/server.py lines ~388-530, scratchpad).

Verified facts (static, no device):
- Dex header/checksum valid for all builds. Cleartext to 127.0.0.1 allowed by network_security_config.
- Server app.imy inner content identical across name and root builds; OBB not used by booting builds.
- The only difference between booting identity base and greying identity-root is the root redirect (classes.dex strings) plus the server.
- Local test of server: /oauth/*, /app/info/get, /api/*, /game/*, /MajorLogin, /GetPlatformProfile all return 200 with expected bodies.
- Smoky's SDK path: 127.0.0.1:3000 HTTP, no hosts, no 443, no forwarder.

Open / unknown:
- Why root redirect greys. Candidates: (a) the SDK rejects a non-https root or a specific response shape at boot; (b) another SDK boot call still goes to real internet (template "https://%s.connect.garena.com" string still present in dex, no const-string reference found); (c) response parsing for a root call we answer incorrectly.
- Device log (Download/srv_capture.log) could not be obtained: user says game does not boot far enough. Server writes that file while the process runs.

Next steps (suggested):
1. Bisect the root redirect on the identity base: split into (i) "https://connect.garena.com" only, (ii) template only. Spec: tools/patches/og139_identity_root.json uses redirect_root_only; a finer mode needs DexHostRewrite change (args: root / all / new mode).
2. If a split still greys, check the SDK's handling of the root at boot by reading the decompiled code around SDKConstants.getRootUrl callers (classes*.dex; use the strings list) rather than guessing.
3. Do not build native patches. Do not change more than one thing per build.

Build workflow: gh workflow run patch-apk.yml -R akshathgaming198028-cell/PrivateParty --ref alpha-104-guest-offline -f spec=<name>.json ; output to release "work". Specs in tools/patches/og139_*.json.
Memory: /areas/privateparty.md holds the running log.

## 47. Full 1.39 record (2026-12-05 to 12-06)

Goal: 1.39 (com.dts.freefireth, Unity IL2CPP) fully offline, same behavior as the Smoky 2018 build.

What is confirmed on device:
- Identity base boots on tab and J7 (OG-139-offline-identity.apk). Its network check fails offline (expected).
- Name build boots and reaches the login screen (OG-139-smokey-name.apk). Hotspot with no internet passes the network check; forwarder via adb root is still needed.
- Repack test boots (OG-139-stable-noop.apk, identical native bytes).

What grey-screened (device-tested):
- OG-139-offline-button.apk: native patch at 0xc6eee8 (UpdateLoginButtons, region check). Grey.
- OG-139-sdkhosts.apk / sdkhosts-offline: SDK hosts to 127.0.0.1:8088 (dex). Grey.
- OG-139-root-only.apk: root URL redirect only, on the name base. Grey.
- OG-139-identity-root.apk: root redirect on the identity base, with and without Smoky-style SDK JSON (commit f15f45c). Grey.
- OG-139-stable-options.apk: option functions returned early (skipped their setup). Grey.
- OG-139-stable-options-v2.apk: setup kept, four in-place show edits. Grey (not yet diagnosed).
- OG-139-smokey-offline.apk: network-check byte change. White/grey at boot.

Analysis:
- Native library repacking is safe (noop boots). Specific native edits grey.
- Root redirect greys on both the name and identity base. Cause not identified (no device log reachable).
- Server package content is identical across booting and greying builds (only zip metadata differs).
- Smoky has no ShowHighFrameOption or ShowShadowOption functions. Both builds share DevSpecWhitelistDataManager, which decides visibility of these options.

Open:
- Test OG-139-identity-obb.apk (stable base + OBB merged, no code edits). Tests whether whitelist data from the OBB is what hides High FPS and Shadows.
- Offline login needs the Garena network check to pass (hotspot now) or a bypass that works on the root redirect path (unsolved).

## 48. Root-redirect grey: SDK boot trace (2026-12-06, not yet committed)

Findings (no new build sent):
- Root URL callers (OG-139-identity-root.apk, androguard): GuestAccountRegRequest.getUri and
  GuestGrandTokenRequest.getUri (via SDKConstants.getRegisterGuestAccountURL / getGuestGrantTokenURL),
  plus GuestBindAccountRequest, GGLoginSession (refresh and logout), RefreshTokenHandler, GarenaAuthActivity.onCreate.
- Guest register is started from GuestRegistrationHandler.startAuth and then sends GuestAccountRegRequest.
  Its reply handler (GuestRegistrationHandler$1.onCompleted) checks "error" first, then reads "uid" with getLong.
  A missing "uid" throws JSONException, which is only printed (no listener notification).
- Guest token (grantTokenForGuest -> GuestRegistrationHandler$2.onCompleted -> getAuthResult) reads
  open_id, access_token, refresh_token (getString) and expiry_time (getInt).
- Server reply shapes (alpha_srv_offline.py and alpha_srv_identity_base.py, _reply_body) match these field names and types.
- Port: all servers listen on 8088 (with 9006 and 9012 fallbacks), same as LOCAL in DexHostRewrite.
- Dex diff, identity-obb vs identity-root (boot-verified vs grey): the only changed game strings are
  https://connect.garena.com and https://%s.connect.garena.com -> http://127.0.0.1:8088. The rest of the diff is
  regex noise from the dex binary, not string changes.
- Conclusion so far: the URL swap and the reply shapes check out. The grey is still not explained by
  the guest register or token handlers, the port, or the dex rewrite.

Next (needs a decision before any build): check the other root callers that run on boot
(GarenaAuthActivity.onCreate, RefreshTokenHandler) and what they do with the local reply; or park 1.39 and use Smoky.

Continued (same session, still no new build):
- GarenaAuthActivity.onCreate is the web login page (opened on a login tap), not boot.
- RefreshTokenHandler.requestUserToken parses the reply (open_id, access_token, refresh_token, expiry_time) and catches exceptions.
- SimpleNetworkClient.makePostRequest: any exception (empty body -> JSONException, or HTTP >= 400 via getInputStream)
  is logged and the call returns null. Callers that call has() or getString() on the result without a null check throw NullPointerException.
- Local server (_respond): paths not in the stub list return HTTP 200 with an EMPTY body, so the POST helper returns null.
- Root paths NOT covered by the stub gate: /options/get, /rebate/options/get, /rebates/redeem, /google/init, /google/commit
  (callers are DownloadTasks: getPaymentChannels, getRebateOptions, redeemRebateCard, initGooglePayment, all payment helpers).
  Boot-time use of these is NOT verified yet.
- Open lead: confirm which root paths are hit during boot (server log, once the game reaches its boot screen), then add JSON stubs for those paths.
- Change: alpha_srv_offline.py gate now also answers /options/, /google/ and rebate paths with JSON (code 0 / rebate lists).
  Unknown paths still return the empty body. Tested with _respond (syntax ok, reply bytes checked). NO build sent yet;
  the root build still needs a boot test on the device before it is sent.
- Logs/friend.gave.junk.stuff.zip reviewed (text files only, nothing run): Naomessage.txt is a client debug/config
  override JSON (debug flags, unlimited ammo, IAP/GER overrides), not a root reply. message.txt is captured store/event
  protobuf-style JSON. PrivateServerff main.py is a Flask /live/ver.php version-check stub for old Free Fire (not 1.39 root).
  server.py and lobby_server.py are toy UDP/TCP demo servers (fake users, localhost ports). Libtool.7z not opened (archive).
  global-metadata.dat is game metadata (same handling rule as the guest .dat: do not repost).
  Verdict: not useful for the root-redirect grey; no new lead.
- Status: root build (identity-root) built and on the work release; still grey on the user's tab; no server log yet.

## 49. Bisect result: dex re-serialization greys the boot (2026-12-06)
- OG-139-bisect-dex.apk = identity-obb + DexHostRewrite in "none" mode (no host strings changed, dexlib2 DexPool re-serialization only). Tested on tab: still grey, stuck.
- The boot-verified identity-obb uses an in-place byte patch (dex_patch.py), not re-serialization, and boots.
- Conclusion: the dexlib2 re-serialization breaks boot. All earlier redirect builds that used DexHostRewrite (identity-root, guest-root, etc.) were probably broken by that step, not by the URL change. The root-redirect theory is unproven.
- Next: stop the redirect route. Move to the Smoky route (copy Smoky's server and fixed account) as agreed.

## 50. Login hook is shadowed; class-drop test greys (2026-12-06)
- Tab test (OG-139-identity-obb): guest tap produced "[GarenaMSDK]: Login fail" lines and no FFLoginHook lines. No request reached the local server.
- Cause: 1.39 has two com.garena.sdkunity.Login classes. The stock one is in classes2.dex and loads first. The hook (FFLoginHook, FF2018LoginDispatch) is in classes5.dex, added by our pipeline, and never runs. The original base.apk has no hook.
- Smoky's equivalent: its single classes.dex has the Login class with the local success callback (UnitySendMessage), so guest login is instant and offline.
- Test OG-139-drop-login.apk (stock Login removed from classes2.dex via DropClass/dexlib2 re-serialization): GREY on tab.
- Conclusion: any dexlib2 re-serialization of 1.39 classes2.dex greys the boot (also seen in the no-change bisect). The blocker is the dex writer, not the login logic.
- Next: fix the dex writer (keep the layout) or stop 1.39 offline work and ship the boot-verified identity-obb build as the playable baseline.

## 51. Drop-login build: grey at startup, no crash, no ANR (2026-12-06)
- OG-139-drop-login.apk on tab: grey at startup and freezes. Logcat (15:xx run) shows no dex2oat error, no verify failure, no FATAL for com.dts.freefireth. The dex loads.
- /data/anr/traces.txt does not exist, so there is no ANR trace to find where the main thread hangs.
- Earlier FFApplication crash (13:22) was the in-place URL build (out-of-order string_ids), not this build.
- Status: 1.39 offline login is blocked on an unidentified startup hang. Playable baseline remains OG-139-identity-obb (boots to login with OBB; guest login needs the PC or hotspot).
