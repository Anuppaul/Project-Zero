# R23-K-V — procfs-independent synchronized native private stage
Parent: 22069b01ced486318df71a130df473218330c4cc (R23-K-U).
- Retain frozen KI transaction state machine and its explicit workspace, marker, lock, no-replace transfer, sync and quarantine boundaries; use exact KU seed instead of KH. Keep existing signed release and installed tools byte-identical.
- Keep the KI on-disk protocol intentionally compatible for conservative recovery in either direction; test all producers and consumers. No automatic promotion, deletion or rollback of uncertain data.
- Validate actual no-procfs chroot with separately provisioned signature libraries, actual interruption, partial write, lock, collision, fsync failures, independent exact tree checks and conventional C -O0/-O3 comparisons using same KU seed.
- Preserve physical power-cut, downstream procfs, signature-library retirement and production gates.
