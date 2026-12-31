# 1.39 Garena MSDK guest credential persistence and first-registration fix

Date: 2026-12-31  
Target: com.dts.freefireth, application ID 100067  
Static-analysis source: original Anniversary/base_kill2.apk, JADX workflow run #4 (ID 52957723976), artifact 139-msdk-storage-report (ID 18327555058).

## 1. Where the SDK keeps guest credentials

The 1.39 APK contains the Garena Beetalk/MSDK cache implementation in DEX.

### Persistent external guest-account file

Confirmed from com.beetalk.sdk.cache.PersistentCache:

- EXTERNAL_APP_FOLDER_PATH = "/com.garena.msdk".
- getAppFolderAbsolutePath() returns Environment.getExternalStorageDirectory().getAbsolutePath() + "/com.garena.msdk".
- getGuestAccountFileName() returns "guest" + Helper.getIntegerAppId(...) + ".dat", except special app IDs -1 and 100006, which use guest.dat.
- Manifest metadata is com.garena.sdk.applicationId = 100067 (also com.garena.sdk.push.applicationId = 100067).

Therefore the exact MSDK external guest file for this APK is:

    /storage/emulated/0/com.garena.msdk/guest100067.dat

The file is JSON with wrapper property guest_account_info. The map keys defined in com.beetalk.sdk.cache.StorageCache include:

- com.garena.msdk.guest_uid
- com.garena.msdk.guest_password
- com.garena.msdk.guest_token

This is the uninstall-persistence bug: the file is in shared external storage root, not in /Android/data/com.dts.freefireth. Android's package uninstall cleanup does not remove this SDK-owned shared folder/file.

The SDK reads/writes this external copy only when its isExternalAccessible() check passes. On Android M and later that check requires WRITE_EXTERNAL_STORAGE permission.

### Code path that reads and rehydrates the guest identity

PersistentCache.load():

- Loads the private fallback SharedPreferences map first.
- If external storage is accessible, calls loadFromFile().
- loadFromFile() reads the computed guest100067.dat using FileReader, parses JSON property guest_account_info, and returns its key/value map.
- sync(data, externalData) copies missing external values into the private fallback store.

StorageCache.getGuestUID() and getGuestPassword() read the UID/password from that loaded map. GGPlatform.GGHasGuestAccount() checks the persisted guest UID; the guest-bind flow reads UID/password and can issue GuestGrandTokenRequest if the guest AuthToken is not already cached. Thus reinstall can recover the same MSDK guest identity and obtain/use its old guest token again.

### Private token-cache layer

com.beetalk.sdk.cache.SharedPrefStorage defines:

    private static final String DEFAULT_KEY = "com.garena.msdk.token_cache";
    ...
    this.cache = applicationContext.getSharedPreferences(this.cacheKey, 0);

The corresponding Android file is:

    /data/user/0/com.dts.freefireth/shared_prefs/com.garena.msdk.token_cache.xml

(/data/data/com.dts.freefireth/shared_prefs/... is the legacy alias.) StorageCache.TOKEN_KEY is com.garena.msdk.token; the guest-token key is com.garena.msdk.guest_token. GGLoginSession constructs new SharedPrefStorage(context) and calls getToken() during session construction.

This SharedPreferences file is app-private and normally removed by uninstall, but this APK's manifest has android:allowBackup="true" and no explicit fullBackupContent or dataExtractionRules. Android backup/restore may therefore also restore eligible private preferences. The decisive independent uninstall-persistent copy is the external guest100067.dat file above.

### Managed Unity wrapper and registration reader

- GarenaMSDKMgr (TypeDefIndex 3061) has GuestOpenID at object +0x10 and GuestAccessToken at +0x14.
- SDKManager (TypeDefIndex 5999) has in-memory openID at +0x10 and token at +0x14; its Token getter is RVA 0x02274F60.
- UIModelLogin.RequestPlatformRegister (RVA 0x00F56F20) reads SDKManager.Instance.Token and OpenID while constructing PlatformRegisterReq.

These managed fields are the values sent to registration; the Java MSDK cache and external guest-account file are the persistence layer feeding them.

## 2. Why the 404 did not cause a new OAuth grant

Confirmed client path:

- UIModelLogin.ProcessLoginError at 0x00F58AA8 compares HTTP 404 at 0x00F58F7C.
- It dispatches PropID_LoginRetNewUser = 4 at 0x00F5913C.
- The login/name-creation UI handles that property and then invokes RequestPlatformRegister.

The 404 is a UI-state signal. It does not call /oauth/guest/token/grant. The observed log sequence (MajorLogin 404, then MajorRegister, no OAuth grant) is exactly what this client code predicts.

The confirmed PlatformRegisterReq fields are nickname, access_token, open_id, region, avatar_id, platform_type, platform_sdk_id and source. There is no UID field in this protobuf, so the server cannot compare a client-supplied UID.

## 3. Server-side fix

In docs/server/srv_139.py:

- When /MajorLogin has no local account, it creates the local guest and records its server-owned UID in a process-local pending-registration marker before returning the client-required 404.
- A nickname-less account that already exists also opens the same marker before its 404.
- The marker expires after 600 seconds.
- On /MajorRegister or /PlatformRegister, the server loads its current account and checks that it is still nickname-less and that its UID equals the UID just prepared by MajorLogin.
- Only in that just-prepared case does the server accept registration despite stale SDK access_token/OpenID. It logs only booleans for stale token/OpenID, never credential values.
- On successful profile write, the marker is cleared. Outside this prepared first-registration window, the existing exact access-token and OpenID checks remain mandatory.

The regression test creates a fresh server UID via MajorLogin 404, submits stale token and stale OpenID, verifies registration succeeds, then verifies the same stale credentials are rejected after the one-time marker is consumed.

## 4. Validation and build

- Protocol test run #580 / ID 52957343008: SUCCESS, py_compile passed, and tools/test_srv139_aux_tcp.py passed 48/48 tests.
- Build run #50 / ID 52957342994: SUCCESS.
- Source commit used by build: c4285d6a2ed76cb26612ce7f8586843936c83097.
- Artifact: Barbosa139-srv-50, artifact ID 18327441004.
- Signed release asset: Barbosa139-srv.apk, 825,499,443 bytes.
- APK SHA-256: 20540b0936c79259e18b54c967db4248fb7f75fde505e14b44d26881bd1ac220.
- GitHub Actions artifact ZIP SHA-256: 9650c7b0312aa9bc3be276a2d8586c44cdbe0c0ea7a3e9de1f3c4224cb464f95.

CI success does not establish the Android runtime result. Device verification is still required: clean-install Build #50, confirm MajorLogin prepares a new UID and returns 404, confirm no OAuth grant is expected, submit a name, confirm MajorRegister returns success and the next MajorLogin reaches the main menu.

Zombie PvE Step 1 timing was not changed; the +3000 ms match-found timing remains intact.
