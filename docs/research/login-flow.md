# 1.39 login flow research (from the captured real session, 2026-12-12 19:01)

## Real call order after launch
1. GET versionscommon /live/ver.php (JSON, gzip)
2. GET connect /oauth/token/inspect (JSON, gzip; token from the query string)
3. POST client /MajorLogin (octet-stream; token inside; token exp was past)
4. POST client /GetLoginData (game TCP address; rewritten locally)
5. POST client /GetPlatformProfile
6. GET client /GetFriendRequestList
7. POST client /LogEvent
8. POST client /LoginGetDesc
9. GET client /LoginGetProfile
10. GET connect /pay/options/get -> 404 (JSON)
11. GET client /GetFriendIDs, /GetEPInfo, /GetCardsAndIAPInfo, /GetBackpack, /GetMailList, /GetAttendance, /GetFriend, /GetPlatformFriends, /LoginGetSplash, /GetGachaInfo, /GetBingoRewardsInfo, /GetPetList, /GetDailyRankingReward, /GetManualCollectInfo, /LoginGetBroadcast ...

## Content types (captured 200s)
- application/json; charset=utf-8, gzip: /live/ver.php, /oauth/token/inspect, /oauth/guest/token/grant
- application/octet-stream: everything else (protobuf)
- Our server before the fix sent octet-stream for everything. That breaks the JSON calls.

## Real 404s (answer 404, not an empty 200)
- /pay/options/get, /pay/rebate/options/get (connect, JSON 404)
- /GetEPSubscriptionBonusStatus, /GetInstallmentItems, /ActivityTrigger, /GetFreshActivityInfo

## Replies missing from the reply set
- /LogEvent (telemetry; an empty 200 is expected to be fine)
- /GetPlatformFriends, /GetPlatformFriendIDs
- /GetBingoRewardsInfo, /GetDailyRankingReward

## Token expiry (captured tokens are expired)
- inspect expiry_time 1798376207 (past)
- MajorLogin JWT exp 1797110508 (past)
- Patched in the server, same length.

## Client host map
- connect.barbosasmobile.com: hardcoded in classes.dex. Redirected at build time to 127.0.0.1:8088.
- client.barbosasmobile.com: from serverUrl in the config file (127.0.0.1:8088).

## Open
- Whether the client validates the JWT signature (no key here; expected not to).
- Whether it checks the APK signing certificate against apk_signature (the token's value is the MD5 of the Barbosa certificate; the value is not hardcoded in the game code).
- The TCP lobby after GetLoginData: a replay of the captured conversation; the client may check the session.
