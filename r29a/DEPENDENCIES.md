# R29-A dependency scope

The native transition manager is dynamically linked to the host-provided
`libsodium.so.23` (observed Ubuntu package `libsodium23 1.0.18-2 amd64`), glibc
`libc.so.6` and the fixed `/lib64/ld-linux-x86-64.so.2` loader. Its only direct
`NEEDED` entry is `libsodium.so.23`; it uses `sodium_init` and
`crypto_sign_verify_detached`. No libsodium, glibc or loader binary is copied or
redistributed by R29-A.

External verification uses Python 3.14.4 and `cryptography 51.0.1` to derive the
reproducible public laboratory test signer and check Ed25519 records
independently. The private seed and private key are never placed in the
repository or native artifact; only the public test key is embedded.

The active Core admission tests run with a Landlock read policy that allows
only the disposable private parent, empty work directory, manager path and
declared dynamic runtime libraries/cache while denying procfs and unrelated
host paths. This is not a no-library execution claim. No independent wheel hash
lock, vulnerability scan, legal certification or production dependency
attestation is claimed by R29-A.
