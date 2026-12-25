# R28-A — DBES 1.0.0-rc.1-lab distribution
A coherent versioned native DBES candidate, not production-certified. Exact frozen Native Core, SDK selector, approved catalog, static standalone SDK subset, external optional host adapters and reviewed application examples.

- [Distribution](dist/)
- [Release manifest and digest](dist/release.json)
- [Installation and usage](PACKAGE-README.md)
- [Dependencies and license boundaries](DEPENDENCIES.md)
- [Outstanding production gates](RELEASE-GATES.md)
- [Research report](../research/R28-A.md)

External packaging and verification only:
```sh
python3 r28a/pack.py
PIN=$(cut -d' ' -f1 r28a/dist/SHA256SUMS)
python3 r28a/verify_release.py r28a/dist/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz --sha256 "$PIN"
sh r28a/verify.sh
```
Use the checksum from an independently trusted release commit before extraction, not a pin derived from an unknown archive. The retained pin above refers to the repository's checked-in checksum. Standard tar extraction into a new private directory; the external verifier can also check the exact installed tree using --installed. This verifier does not extract, mutate or execute. Do not use old KP-pinned deployer with this candidate. Existing native Core/SDK perform actual application operations. Packaging uses deterministic USTAR/gzip with normalized metadata and fixed compression settings; compression reproducibility established in this test toolchain, not across arbitrary zlib versions. Archive includes no public lab signing keys, external dependency packages or secrets. Actual hosted provider, physical Ubuntu, security/signing/activation and durability acceptance remain open. No new C comparison.
