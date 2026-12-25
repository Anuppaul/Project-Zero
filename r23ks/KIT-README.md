# Project Zero DBES — native deployment laboratory distribution 1.0.0

This separately versioned distribution includes a static native deployment command tool and the unchanged KP native lifecycle SDK kit archive. It requires Linux x86-64 and the documented kernel features. No Python, compiler, interpreter, dynamic loader or external command is needed by the deployment executable and installed-kit verification. The downstream SDK signed-install workflow retains R23-E dependencies: the Linux x86-64 loader, libc.so.6 and libsodium.so.23. Supply compatible system libraries separately; they are not bundled. The downstream profile verifier also needs mounted procfs (/proc/self/fd). Obtain the outer archive and SHA256SUMS from a trusted release commit; verify the outer checksum before extracting into a new private directory. Do not overwrite existing contents. Host tar/sha256sum are external bootstrapping tools.

From the extracted distribution root:

```sh
mkdir -m 0700 ../installation
./bin/deploy-native version
./bin/deploy-native stage 3<../installation < payload/project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64.tar.gz
./bin/deploy-native inventory 3<../installation > ../inventory.bin
./bin/deploy-native describe < ../inventory.bin
./bin/deploy-native publish 3<../installation
./bin/deploy-native inspect 3<../installation
```

If an interrupted stage blocks a new install, inspect a fresh inventory first. With no final publication, a free selected slot, and an owned private stage, explicitly retain:
```sh
./bin/deploy-native inventory 3<../installation > ../inventory.bin
./bin/deploy-native describe < ../inventory.bin
./bin/deploy-native guard-stage < ../inventory.bin > ../guard.bin
./bin/deploy-native retain-0 3<../installation < ../guard.bin
```
Then explicitly start a new stage or, for an EXACT retained slot only, restore that slot using a fresh inventory and `guard-retained-0` with `restore-0`. Do not publish implicitly. No incomplete restore, automatic eviction or deletion. If output fails, refresh inventory; a rename may already have happened.

The published kit contains `bin/verify-kit` and `bin/sdk-native` with its own ABI and lab signed fixture. Use a separate private lifecycle state parent for SDK operations. The public lab signing key is not production authentication. The outer checksum is not a signature; no physical Ubuntu or power-loss certification. See ABI.md, docs/, manifest.json, LICENSE and NOTICE. Project Zero contributors; https://github.com/Anuppaul/Project-Zero.
