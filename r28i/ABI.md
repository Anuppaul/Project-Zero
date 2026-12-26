# R28-I native active-author admission ABI

Linux x86-64; exact R28-H laboratory domain. Invoke the executable with
one selector and no additional arguments. FD3 is the owned private
0700 managed parent, FD4 the distinct owned private 0700 anchor
directory. The R28-H committed and pending records are read under the
same parent/anchor locks; the effective signed state must authorize
profile 2 (R28-F exact 1.1), not the legacy profile. The manager never
finalizes pending records or performs activation/rollback. Every
admission verifies the active root identity, complete 164-file/42-dir
inventory, permissions, link counts, hashes, directory entries, absent
staging path, and pre/post metadata.

| Selector | stdin | stdout / effect |
|---|---|---|
| active-state | unused | exact effective 216-byte signed state |
| catalog-v1 | unused | exact canonical R26-B catalog |
| catalog-v2 | unused | exact canonical current catalog |
| abi-core.md, abi-r23a-ABI.md, abi-r23a-DEPENDENCIES.md, abi-r26a.md through abi-r26g.md | unused | exact fixed SDK ABI document |
| abi-catalog-inventory, abi-services | unused | exact pinned JSON file |
| build-v1, build-v2 | PZSDK01 request | selected native SDK exact ELF |
| inspect | raw ELF | selected native Core inspection record |
| patch | PZPAT01 request | selected native Core resulting ELF |
| receive | PZ-BGF/1 bytes | exact native raw receiver writes candidate |
| check-output | unused | OUTPUT_OK newline |

Output selectors require FD5, an owned private 0700 directory outside
the managed parent and anchor directory ancestry. Native receive is
raw data-only, not strict inspection; the optional host save performs
independent strict inspection, hash verification and exclusive mode
0600 final link. No implicit execution. Manager refusal is exit 1,
empty stdout/stderr; delegated native tools retain their own exit
codes and reports. Data selectors return only checked bytes, not
paths. The executable uses a sealed memfd for the exact R27-B native
gateway; SDK authority is FD3 in that gateway, output FD4 when needed.
Parent, anchor and active-root locks survive until gateway admission,
then the gateway closes them before the selected sealed tool runs.
They are not an operation-wide lease. Host multi-call operations are
independently admitted, not atomic state-spanning transactions.

Trusted caller descriptors, kernel, loader and libsodium are required.
Cooperative locks are not a same-UID or mount sandbox. Coordinated
parent/anchor rollback, malicious host path races, arbitrary untrusted
mount namespaces, production signing, physical crash durability and
actual hosted AI compatibility are outside this bounded lab contract.
