# R28-AN — Native operation-lifetime cooperative directory leases

Bounded cloud candidate. R28-AM's observations did not coordinate concurrent
writers. Three new literal native executables retain R28-AK publication/
recovery and R28-AM inventory behavior while independently opening FD4 and
FD5 directory identities and acquiring nonblocking Linux flock leases.
Publisher and recovery take exclusive leases; inventory takes shared leases.
Lease lifetime includes entire native operation, including final report
write. No lockfile, borrowed descriptor lock conversion or unlock. Children
close private lease references before application execution, with CLOEXEC
backstop. No change to frozen predecessor executables or acceptance baseline.

| Literal native static ELF | Bytes |
|---|---:|
| leased-publisher.elf | 27,589 |
| leased-recover.elf | 7,877 |
| leased-inventory.elf | 16,365 |
| Total | 51,831 |

43 candidate groups: 25 lease/contention/crash/fault/boundary groups,
4 actual private Xorg workflows, 14 installed native-author groups.
Real kernel notification barriers prove reader sharing, exclusion during
exclusive file sync and during final inventory pipe write, crash release,
borrowed lock preservation, disjoint domains, overlapping/role-swapped
domains, rename identity, second-lock failure, actual post-link uncertainty,
3,120/3,121 row boundaries and 256-name report.

Advisory cooperation only: frozen unleased tools and arbitrary same-UID
writers can ignore flock. Retained R28-AM observed-stability checks detect
some uncooperative changes; no atomic snapshot or mandatory protection claim.
No filesystem portability or physical durability promotion. Run
`./r28an/verify.sh` (private namespace, kernel flock, seccomp notification,
Xorg and existing lab dependencies required); `--new-only` skips frozen
chain replay, `--require-external` returns 3 following lab verification.
See [ABI](ABI.md).
