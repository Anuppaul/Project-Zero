# R23-K-O — Unified native SDK lifecycle command surface
- Pin five existing executables by exact size/SHA; deduplicate common exact retained-catalog suffix; reconstruct only selected image in memfd and require all six seals.
- Explicit command/arity table, FD3 authority, close inherited FD >=4, empty child environment, native execveat same PID with original stdio and exit/diagnostic behavior; KD receives "." only after fchdir(FD3).
- Preserve child payload validation and mutation policy; distinct install/state recovery, explicit activation, inventory, quarantine/inspect and restore/inspect.
- Independent C dispatch comparison with same deduplication, direct child parity, sealed-byte provenance, injection, FD and failure tests; regress all previous checks; publish verified artifacts.
