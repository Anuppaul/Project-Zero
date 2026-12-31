# R33-B1 — independently signed deferred application admission

Follows the [saved native architecture](../os31/TARGET-ARCHITECTURE.md) and R33-A runtime lifecycle. A deferred executable is no longer matched to an embedded byte-identical package. The resident embeds a provisioned RSA-2048 public modulus (exponent 65537) and native verifier, and authenticates the complete package after the authorized manager queues admission. The two boot identities are still pinned by the earlier resident allowlist.

## Package and authority

PZFS v1 has a maximum 192-byte file record, so the signed runtime package occupies three root files:

| File | Bytes | Contents |
| --- | ---: | --- |
| app2.pza | 192 | canonical signed manifest and literal x86-64 user code |
| app2.sg0 | 128 | first half of little-endian RSA signature |
| app2.sg1 | 128 | second half of little-endian RSA signature |

Manifest is little-endian, format `<8s6I` followed by up to 160 code bytes and zero padding. Fields are magic PZAPP002, format 2, application identity, requested SDK rights, code length, application version, reserved zero. The native verifier signs/verifies the entire 192 bytes using RSA-2048 PKCS#1 v1.5 SHA-256 (the external fixture signer creates signatures). Policy is explicit: identity 0x1001 requires version >=2 and rights subset 5 (UTF-8 and publish); identity 0x1002 requires version >=3 and rights subset 1 (UTF-8). Neither can request the sum service. Version floors and permitted identities are provisioned with this resident profile; they are not mutable user inputs. Self-capability and manager lifecycle rights remain separate from SDK permissions.

On every requested launch or isolated fault restart, the native loader checks canonical manifest bounds, identity/version/rights, padding and exact signature record lengths; it preserves the manifest in supervisor stack storage before reading signature pieces and restores it only after verification. Until admission succeeds, the selected region has no user executable mapping, capability or live scheduler row. Existing read-only/sealed code alias and seven-page scrub rules continue to apply. Native SDK dispatch reads the authenticated supervisor loader receipt's rights, not user memory or an obsolete slot-based package header. Historical signature receipts record attempts, successes, failures, last stage (0 success, 1 policy, 2 signature records, 3 cryptographic rejection), last successful identity, version and rights.

The verifier is the prior R31-N literal-byte RSA/SHA-256 implementation, public-only in the resident. Python performs external byte layout, test fixture signing and verification only. The archived fixture modulus and signatures are public, generated with disposable keys; no private key is included. Do not deploy this fixture public key as a production trust root.

## Reproduce

With the prior R31-K VM dependencies and Python external cryptographic tooling:

```sh
python os33b/vm_check.py --case all
python os33b/q35_check.py
python os33b/repro_check.py
(cd os33b && sha256sum -c SHA256SUMS)
```

For external image placement with a provisioned raw 256-byte little-endian public modulus:
```sh
python os33b/layout.py --modulus /path/to/public-modulus.bin --output /tmp/pz-r33b.efi
```

The immutable public fixture JSON permits repeatable test runs. To create a separate fixture set, copy the test sources into a disposable test workspace, remove that copy's public fixture JSON, and run `vm_check.py --make-fixtures`; never overwrite archived evidence without recording the new key and results.

## Scope

This is a bounded verified signed-app admission subgate, not full R33 dynamic concurrent applications. The existing one deferred runtime slot is reused, identity is separate from slot number, and the executable is not embedded; multi-slot allocation, dynamic identity/rights catalogue, transactional version/key lifecycle for installed apps, broader package extent, persistent rollback protection and physical hardware qualification remain open. Application version floor is not a persistent anti-rollback counter. Q35 evidence is firmware-authenticated direct resident and independently signed app, not TPM-backed release-manager acceptance. R31-O remains open. No historical OS progress gate promoted.

## Verified evidence

- [14-case PC suite](verified_vm.log), [separate valid-but-unrequested profile](no_launch.log), [enrolled Q35](q35.log), [three R33-A regression profiles](r33a_regression.log).
- [Four byte-identical paired rebuilds and host native-verifier benchmark](rebuild_final.log).
- All 19 final VM profiles passed. Initial debugging found a test-app heartbeat assertion incorrectly checking the previous denied call's RAX; corrected the test application, independently re-signed its manifest and reran the full suite. Native permission enforcement was confirmed.
