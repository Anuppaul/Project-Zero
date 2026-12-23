# R22-M-ALT — signed, descriptor-confined activation lab

**Public reproducible test key only.** Not a production updater. The native ELF links installed libsodium for Ed25519; R22-K and R22-L remain unchanged. Source input is the R22-L 144-byte manifest plus its exact 6,335-byte package (6,479 bytes total). Current and stage files are raw packages; no signature sidecar is persisted.

```sh
bash r22m-alt/verify.sh
python3 r22m-alt/bench.py

d=$(mktemp -d)
cat r22l/v0.manifest r22h/network-sdk.bin > "$d/v0"
cat r22l/v1.manifest r22j/network-sdk-v1.1.bin > "$d/v1"
chmod 600 "$d/v0" "$d/v1"
exec 9<"$d"
r22m-alt/lifecycle 9 i v0
r22m-alt/lifecycle 9 u v1
r22m-alt/lifecycle 9 r v0
exec 9<&-
rm -r -- "$d"
```

Linux x86-64, 4 KiB pages, trusted procfs, openat2, glibc loader and libsodium.so.23; tests additionally need Python cryptography and writable /dev/shm. No package content is executed. Use a trusted environment/library search path. The caller selects a private 0700 directory by inherited FD and owns authorization for that directory. Source name is one bounded ASCII component, not active.pkg or stage.pkg; source mode 0400 or 0600, single-link regular euid-owned exact-length file. The source is read through a checked O_PATH inode and identity-checked procfd reopen, closed, then sealed read-only. The R22-L verifier checks the sealed record; its payload pointer is staged directly. Stage revalidation uses frozen K loader and full byte comparison with the verified payload. Rename and directory sync follow K. Status meanings as in [K ABI](../r22k/ABI.md); any nonzero (including dynamic loader errors) is not a clean success. 4 means rename may already have committed.

| Diagnostic build | Stops at |
|---|---|
| lifecycle-open | Source O_PATH trust, before readable reopen |
| lifecycle-snapshot | After signature and package verification |
| lifecycle-before | After stage fsync/close, before revalidation |
| lifecycle-after | After rename, before directory fsync |

Diagnostic builds intentionally SIGSTOP; never substitute them for lifecycle. Test harness uses kill/resume. No protection against a malicious same-UID writer after stage revalidation or against malicious loader configuration, compromised trusted library, privileged attacker, hostile mount namespace or physical power loss. Both releases are intentionally authorized with a reproducible test key; rollback remains explicit but not protected by a monotonic security counter. K and J standalone managers still bypass this signature admission path.

[Acceptance](PLAN.md) · [Report](../research/R22-M-ALT.md) · [Raw tests](run/verification.txt) · [Transactions](run/transactions.csv) · [Hash inventory](SHA256SUMS)
