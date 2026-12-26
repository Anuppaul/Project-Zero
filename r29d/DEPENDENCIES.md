# R29-D dependency scope

The native state-bound anchored root-signed keyring manager is dynamically
linked to host-provided `libsodium.so.23` (observed Ubuntu package
`libsodium23 1.0.18-2 amd64`), glibc `libc.so.6` and the fixed
`/lib64/ld-linux-x86-64.so.2` loader. Its only direct `NEEDED` entry is
`libsodium.so.23`; it uses `sodium_init` and `crypto_sign_verify_detached` for
root keyring, root anchor and release state signatures. No libsodium, glibc or
loader binary is copied or redistributed by R29-D.

External verification uses Python 3.14.4 and `cryptography 51.0.1` to derive
the reproducible public laboratory test identities and independently verify
Ed25519 keyring, state-bound anchor and state records. The private
root/release seeds are never placed in the repository or native artifact; only
the public root test key is embedded.

Active Core admission tests run with a Landlock read policy allowing only the
disposable private parent and anchor directories, empty work directory, manager
path and declared dynamic runtime libraries/cache while denying procfs and
unrelated host paths. This is not a no-library execution claim. No independent
wheel hash lock, vulnerability scan, legal certification or production
dependency attestation is claimed by R29-D.
