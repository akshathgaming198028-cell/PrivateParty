# PrivateParty 1.39 — LDPlayer whitelist match investigation

Date: 2026-12-31  
Scope: 1.39 graphics/device whitelist only. This is separate from the Zombie PvE weapon-selection trace.  
Build policy: analysis only; no APK build, device spoof, whitelist edit, or PlayerPrefs change.

## New device observation

**CONFIRMED — user report:** The same 1.39 build running in LDPlayer 64-bit shows High FPS, Shadow, and Brightness rows that are hidden on the Xiaomi Pad 6. The High FPS row is a direct whitelist signal: `ShowHighFrameOption` returns the selected row's `bShowHighFramerateUI` flag. The Shadow row is less conclusive because `ShowShadowOption` also returns true when the `ShowShadow` PlayerPrefs key already exists; otherwise it uses the row's `bEnableRTShadow`. Brightness is not a field in `DevSpecWhitelistData`, so its visibility must be traced separately. This does **not** establish any Pad 6 match or identify which input made the LDPlayer row win.

## Exact 1.39 matcher inputs

Evidence: run #44 (ID `52778899594`), artifact `139-feature-method-decompilation` (ID `18253196056`, SHA-256 `2e8231c3ef404573e1ad9ff439d86d332bdebae57a108692f7e05631a5d54112`); exact 1.39 metadata and ARM32 disassembly.

`DevSpecWhitelistDataManager.OnInit` at RVA `0x01E4C160` obtains:
- `SystemInfo.deviceModel` at `0x02314950`
- `SystemInfo.processorType` at `0x02313E98`
- `SystemInfo.graphicsDeviceName` at `0x02314168`
- `SystemInfo.systemMemorySize` at `0x02314048`

It passes those values into `DevSpecWhitelistData.SetupSortPriority` at `0x01E4BD18`. Generated metadata confirms the signature:
`SetupSortPriority(String InCurDeviceName, String InCurCPU, String InCurGPU, Int32 InCurSysMemSize)`.

The row fields are:
- `strDeviceName` at row offset `0x0C)
- `strOS` at `0x10)
- `strCPU` at `0x14)
- `strGPU` at `0x18)
- `uRAMRange` at `0x1C)
- `bShowHighFramerateUI` at `0x28)
- `bEnableHighFramerateDefault` at `0x29)
- `bEnableRTShadow` at `0x2A)
- `bEnableHDGraphics` at `0x2B)

## Which inputs change the selected row?

| Input | 1.39 code evidence | Effect on matching/ranking |
|---|---|---|
| Device model | `SetupSortPriority` compares row `strDeviceName` with `SystemInfo.deviceModel` through `DevSpecWhitelistData.GetStringCompDistance` (RVA `0x01E4BB48`). | **Changes the row score/selection.** It is the first model-specific comparison and receives a weighted score path. Exact distance algorithm is pending a dedicated disassembly. |
| CPU | `SetupSortPriorityForItems` (RVA `0x01E4BE38`) reads row `strCPU` and uses `String.IsNullOrEmpty` plus `String.Compare` with ignore-case enabled. | **Changes the result when populated.** Empty row CPU acts as an unconstrained field; a populated CPU must compare equal (case-insensitive) or the row score is reset to zero. |
| GPU | Same routine reads row `strGPU` and applies the same empty-or-case-insensitive-compare logic. | **Changes the result when populated.** Empty row GPU is unconstrained; a populated GPU must match or the row score is reset to zero. |
| RAM | Same routine reads `uRAMRange`; for the range form (type discriminator 2), it compares current `systemMemorySize` with the stored lower and upper bounds. | **Changes ranking when a range is configured.** The in-range path adds priority; an out-of-range value does not receive that increment. The observed instructions do not show RAM alone forcibly zeroing the entire row score. |

The current memory input is Unity's `SystemInfo.systemMemorySize` (physical system memory, reported in MB), not the Windows host's installed RAM. Likewise, the CPU and GPU strings are the values Unity sees inside the Android guest/emulator, not necessarily the host CPU/GPU marketing names.

**Important distinction:** all four values are actual matcher inputs, but the observation “the rows appear in LDPlayer” only proves that some selected row has the relevant visibility flags. Without the emulator's actual four runtime strings/value and the winning row's data, we cannot honestly say which one was decisive in this specific LDPlayer run.

## What the emulator reports

The exact values from this LDPlayer instance have not yet been supplied in a device log. Do not invent a model name, CPU string, GPU renderer, or RAM amount from the words “LDPlayer 64-bit”.

Unity documents that Android `SystemInfo.deviceModel` may include manufacturer plus model (for example, `SAMSUNG-SM-G900A`) rather than being identical to the raw Android `Build.MODEL` property. `SystemInfo.processorType`, `graphicsDeviceName`, and `systemMemorySize` are separate Unity runtime values. citeturn778288search1turn778288search3

The exact next evidence should be captured from inside the emulator guest:
- `adb shell getprop ro.product.model`
- `adb shell getprop ro.product.manufacturer`
- `adb shell getprop ro.hardware`
- the app's Unity values for `SystemInfo.deviceModel`, `processorType`, `graphicsDeviceName`, and `systemMemorySize`

The Unity values are the authoritative comparison inputs for this matcher. Raw `getprop` values are supporting context only.

## Separate ROG flag

The run #44 metadata contains `ASUS_Z01QD` at string VA `0x02E14C10`; it contains neither `ASUS_I001D` nor `SM-G975F`. The full `COWGameEntry.Awake` disassembly shows the ASUS_Z01QD branch writes `GameFacade.IsROGPhone` at static offset `0x78`. This ROG-phone flag is a separate code path from the four-input whitelist matcher; it is not evidence that the emulator's whitelist row matched, and it is not the direct visibility gate for High FPS or Shadow.

## Conclusions

- **Confirmed:** the 1.39 matcher consumes device model, CPU, GPU, and RAM.
- **Confirmed:** populated CPU/GPU row values are case-insensitive match constraints; mismatches zero the row's score.
- **Confirmed:** RAM range affects priority when configured; in-range adds priority.
- **Confirmed:** device model participates in a weighted comparison; exact string-distance behavior is pending a dedicated method disassembly.
- **Confirmed from user observation:** High FPS is visible in LDPlayer, which means the matching row's `bShowHighFramerateUI` gate is true. Shadow is visible, but may be enabled by an existing `ShowShadow` preference key instead of the row's `bEnableRTShadow`. Brightness is outside the whitelist schema and needs a separate UI-gate trace.
- **Not established:** the actual LDPlayer model/CPU/GPU/RAM strings; which one of the four fields is decisive in that run; the winning row contents; or any Xiaomi Pad 6 match.

No APK build or runtime modification was made.
