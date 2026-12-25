# R28-C — authenticated native RC1 activation and rollback
An exact R28-A release published by R28-B can now be explicitly activated, queried, used through a verified sealed native Core execution path, and rolled back to inactive. The state is independently HMAC-authenticated with a caller-provisioned sealed lab key; no production signing authority is claimed.

[ABI and trust boundary](ABI.md) · [Evidence](../research/R28-C.md) · [Case groups](run/cases.csv)

Reproduce from repository root: `sh r28c/verify.sh`. Python is external layout and test/authority oracle only; no runtime Python. The acceptance suite generates fresh random 32-byte keys in memory and exercises actual native stage, publish, activation, Core execution, rollback and interrupted state transitions. It does not persist laboratory keys.

Operator integration: supply private FD3 and sealed FD4 under an independent authority; prepare exact authenticated records described in ABI (the external test's `record` helper is an interoperability example). Status returns binary state, not a shell command. Do not pass real credentials to this research test suite. Production public-key trust, key distribution/rotation, external monotonic state, multiple release versions, platform/accessibility/hosted acceptance remain open.
