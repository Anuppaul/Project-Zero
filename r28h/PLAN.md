# R28-H — authenticated 1.1 activation and rollback
Preserve R28-F and R28-G artifacts, prior 1.0 RC2 and R29-D authority.
Create a separate native authenticated domain with a distinct public lab
root, record magics and fixed filenames. Reuse literal R29-D byte layout
and tested two-directory recovery protocol, map profile 1 to frozen
1.0 RC2 and profile 2 to exact 1.1 RC1-lab, and preserve both immutable
trees. Require exact published tree, absent stage, cooperative root
locks, pre/post metadata and digest, target sync before mutation, pending
directory sync before first state/keyring commit, root-key-signed
external anchor binds exact keyring and exact release-key state.
Test real native publication, signed lifecycle and independent oracle,
all composite request/committed bytes, signed semantic faults, every
candidate member, monotonic state, keyring rotation/revocation,
cross-domain compatibility, root and authority locks, unsafe pending,
actual process interruption and native syscall failures, isolated sealed
Core execution. Keep production trust and hostile/physical/hosted gates
open; no new C benchmark.
