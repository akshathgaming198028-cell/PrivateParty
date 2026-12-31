# Run #39 runtime-module verification — 2026-12-31

Run: #39
Run ID: 52865056962
Source commit: 5bfe738d5124d49c6ebeb59b6836225b1602a2ef
Workflow conclusion: success (the final status-publishing step's push was rejected as non-fast-forward, but that step is continue-on-error and the build, verifier, signing, artifact upload and release publish all succeeded).

## 1. Research input source

The run's `.github/workflows/build-139.yml` prep step downloads `PCAPdroid.zip` from the repository's GitHub Release tagged `Research`, using:
`gh release download Research --pattern "PCAPdroid.zip" --dir input/research --repo "${{ github.repository }}"`

This command runs in the prep step on every workflow execution. It is not a workflow artifact download and no cache/conditional skip is configured. The resulting file is consumed by all three extractors: mode streams, UDP capture, and TCP schedule.

## 2. Embedded APK archive files

The CI verifier inspected the built APK's nested `assets/chaquopy/app.imy` and printed this exact embedded Python file list:
- alpha_srv.py
- guest_accounts.py
- matchmaking_protocol.py
- mode_routing.py
- mode_streams_data.py
- mode_tcp_schedule_data.py
- replies_data.py
- udp_capture_data.py

The verifier did not print per-file byte sizes. Those sizes are therefore NOT established by the available CI output. The GitHub artifact download connector failed twice when attempting to retrieve the 714,451,443-byte workflow artifact, so no local archive inspection/size calculation was completed. This is a verification gap, not a claim that the files are absent.

## 3. Embedded import and mode verification

Exact verifier output:
```
Embedded alpha_srv import: OK
MODE_TCP_SCHEDULES_IMPORT_ERROR: None
Loaded TCP schedule modes: 1, 15, 101
Loaded mode-indexed UDP stream modes: 1, 15, 101
Mode routing and matchmaking protocol imports: OK
```

The verifier ran against the embedded archive extracted from the built APK, not merely the CI working directory. The prep step also imported the generated modules and asserted the same TCP mode IDs.

## 4. Candidate artifact and APK digest

Workflow artifact:
- Name: `Barbosa139-srv-39`
- Artifact ID: `18288577673`
- Artifact ZIP size: 714,451,443 bytes
- Artifact ZIP SHA-256 (from upload log): `6059126691a75e8e38613bb41568a99734d156304e3b276bb4e660a2f68b3a4b`

Release asset:
- Name: `Barbosa139-srv.apk`
- Size: 825,499,443 bytes
- APK SHA-256 (GitHub release asset digest): `90a8d4fd0e45054c9cc01dfc7dd996cb100ff0c5f899a29d329cacbbc51b776b`
- Signature verification passed in CI.

## Decision

Do NOT install run #39 yet. Checks 1 and 3 pass. Check 2 is only partially satisfied: all eight required filenames are confirmed embedded, but per-file sizes were not emitted and could not be independently calculated because the artifact download failed. No replacement candidate was created, in accordance with the instruction not to produce another candidate if a check is incomplete.

Next action: obtain/read the run #39 APK artifact through a successful artifact download path or arrange a non-candidate inspection of the existing release asset; calculate each required app.imy file's exact size and update this record. Do not rebuild or replace run #39 merely to add size reporting.
