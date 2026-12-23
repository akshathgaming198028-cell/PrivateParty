# 1.39 offline plan (base_kill2)

## Target
- Build: `base_kill2.apk` (Anniversary release), plain APK, dex edits already applied (URLs point to the local server). Method map comes from `libil2cpp.so` and `global-metadata.dat`, which are the shipped binaries.
- Flow to reach: login screen (no load circle) -> Guest (offline) -> instant matchmake -> `PVP_WaitingIsland` scene -> walk with main-menu clothes -> countdown -> offline match.

## Step 1: method map (one manual run)
- Workflow: `Recover C# from original APK` (`recover-og.yml`, on main). The `dump-il2cpp` workflow is only on the `og139-noshell-decoded` branch and can't be dispatched from main.
- asset_name: `base_kill2.apk` (the workflow searches all releases for the name)
- Output: OG-decompiled-csharp artifact, plus the Il2CppDumper method map.

## Step 2: name-based patch spec (after the dump)
- Resolve targets by method name from the dump, not by address.
- Reuse Alpha 1.0.4 handlers as reference: `OnBtnLoginOfflineClick` (guest) and `OnBtnEnterGameSGClick` (play -> SingleplayerGame).

## Step 3: static TERSAFE check (before any tablet test)
- `libtersafe2.so` is present in base_kill2. Check whether it verifies native code before native patches are attempted.

## Server data already available
- `nextdata/`: real protobuf replies (login_desc, store, backpack, ep_info, clan_list, gift_store_details, and more).
- `barbosa_login_data.bin`: official game server address `129.121.41.138:10701`.
- `login_data*.bin`: point to a different server (`98.70.29.112:10890`), so rewrite the address before serving.
