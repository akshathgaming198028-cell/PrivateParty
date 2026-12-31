# PrivateParty 1.39 — PvE Reference Correction

Date: 2026-12-31
Branch: `feature/legendary-139-aux-tcp`

The earlier statement that Smokey 2022 supplies authoritative match-state/lifecycle rules for Revolta Mortal is withdrawn. Smokey has no Zombie PvE/Revolta Mortal mode and no boss implementation. Its bot logic applies only to BR and Clash Squad contexts. Training is Smokey-only and is not part of original 1.39 scope.

For 1.39 Revolta Mortal (mode 101):
- Use `zbi.pcap` for observed direct-PvE message sequence, direction, cadence and timing (38,030 packets, approximately 913 seconds).
- Use exact 1.39 client code and metadata for PvE spawn/state semantics, including `PVEAISpawnPoint` and `AISpawnInfo`.
- Resolve exact class/method/field addresses and cross-references before implementation. The correction supplied these class names but no addresses; none are guessed here.
- Treat numeric capture command IDs as unmapped until tied to 1.39 message registrations and serializers.
- The previously documented Slice 1 state machine is a proposed acceptance contract, not evidence of the actual 1.39 PvE lifecycle.

Next: resolve class metadata and RVAs; trace constructors, spawn selection, AI creation, updates, health/damage/death, wave/boss callers; correlate code with capture messages; then revise the Slice 1 contract. No APK build is authorized by this correction.

Device: user reports run #39 tested and confirmed; exact on-device actions/results are not yet recorded, so this is not a claim that Zombie PvE or Slice 1 passed.
