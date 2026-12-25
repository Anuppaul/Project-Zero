# Project Zero DBES — SDK lifecycle laboratory kit 1.0.0

Linux x86-64, laboratory distribution. This separate kit contains the R23-K-O unified lifecycle executable, a native installed-kit verifier, capability/provenance manifest, exact component ABI documentation and the existing deterministic **public laboratory** signed input. It does not replace the R23-A profile or change its signed record format.

## Obtain and install

Obtain the archive and matching SHA256SUMS from the same trusted release commit; verify the archive against that independently trusted checksum before extraction. Checksums are corruption detection, not production signatures. Extract only the verified archive into a new, empty private directory; do not overwrite an existing kit. GNU tar example, from the download directory:

```sh
sha256sum -c SHA256SUMS
mkdir -m 0700 ./sdk-kit-install
tar --extract --gzip --file project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64.tar.gz --directory ./sdk-kit-install --no-same-owner --same-permissions
cd ./sdk-kit-install/project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64
./bin/verify-kit 3< .
```

Require exit 0 and `VERIFIED_KIT 1.0.0`. The verifier checks exact installed catalog hashes and metadata, except its own bytes (external full archive pin covers them). It never executes kit content or writes the namespace. The binary and manifests are not a production trust anchor. Stable caller-owned private directory required.

## Use the native SDK

Use a separate fresh mode-0700 lifecycle parent. Do not install stages into the kit root.

```sh
mkdir -m 0700 ../demo-state
./bin/sdk-native status 3< ../demo-state
./bin/sdk-native install 0 3< ../demo-state < fixtures/r23a-lab-release.pzsdk
./bin/sdk-native inventory 3< ../demo-state > ../inventory.bin
./bin/sdk-native status 3< ../demo-state
```

The examples place demo-state and inventory.bin outside the verified kit root. The supplied fixture uses a publicly known laboratory test signing key and must never be treated as production-authenticated software. No compiler, Python, shell runtime, or source tree is used by the native executables. Commands require the existing Linux kernel features and trusted stable private FD3 authority. Full command and child output contracts are in [docs/r23ko/ABI.md](docs/r23ko/ABI.md), compatibility and pins in [manifest.json](manifest.json). Inventory output is binary PZKM002; schema in [docs/r23km/ABI.md](docs/r23km/ABI.md), no decoder runtime required.

Production signing, arbitrary-release compatibility, physical Ubuntu/power-loss acceptance and general DBES/OS completion remain open. Project Zero contributors, source: https://github.com/Anuppaul/Project-Zero. Software license: Apache-2.0; original research documentation follows repository license map, CC BY 4.0 where applicable. See LICENSE, NOTICE, licenses/.
