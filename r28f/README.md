# R28-F — integrated DBES 1.1.0-rc.1-lab candidate

Distinct unsigned laboratory candidate; not activated or production
signed. Current exact SDK and host authoring plus CSV Profile; complete
legacy RC2 compatibility subtree preserved separately. The extra
compatibility footprint is intentional; no hardlink deduplication
because old/current host gates require single-link trusted leaves.

- [Distribution](dist/)
- [Release record](dist/release.json)
- [Package usage](PACKAGE.md)
- [Native exact-tree verifier ABI](ABI.md)
- [Research report](../research/R28-F.md)

Obtain archive, published pins and native verifier from the
independently trusted repository commit. For this exact candidate:

```sh
python3 r28f/verify_release.py r28f/dist/project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64.tar.gz \
  --archive-sha b77cff878928e07b3e9765427eac20acdc06162902370d5b5ffdf435307815d5 \
  --manifest-sha f91d7dd9f626b4c4a373912fc2aa86c127e8e5ba5e927f52e44e1a37d6076739 \
  --out ./dbes-1.1-private
(exec 3<./dbes-1.1-private; ./r28f/dbes-verify-tree)
```

The external extractor needs Python and a new caller-protected parent;
verification precedes extraction. Native verifier is separate from
the archive, direct machine bytes only, consumes FD3 and does not
install or execute files. Verify its SHA-256
`3af915e1d84ae13639c7d3b82d4cb9199e102cbe86f47dba873e48a4e7818d21`
using an independent trusted source. Exact tree checks require the
stated mode/owner; use `python3 -B` for optional host operations and
place all work and output outside the candidate root.

Replay on Linux x86-64 with required namespace/chroot, Xorg dummy
display and optional installed MCP SDK 1.29.0:

```sh
./r28f/verify.sh
```

Old release native admission refuses this candidate. Native staged
deployment/guarded recovery for the new archive, release-signing
authority transition, durable rollback, dependency attestation,
physical and hosted acceptance are still separate gates. No new C
comparison.
