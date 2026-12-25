# R23-K-I — synchronized private stage and crash-residue recovery

Direct-byte native coordinator embeds exact R23-K-H stage creator. Ordered file/directory sync, atomic no-replace private stage transfer, identity-bound recovery quarantine; no active pointer publication or recursive residue deletion.

From repository root (public frozen lab fixture, not production signing):

```sh
mkdir -m 700 /tmp/pz-ki-demo
python3 -c 'import sys;sys.path.insert(0,"r23d");from oracle import packet;sys.stdout.buffer.write(packet())' > /tmp/pz-sdk-lab.record
./r23ki/sync-stage-native create 3</tmp/pz-ki-demo </tmp/pz-sdk-lab.record
./r23ki/sync-stage-native recover 3</tmp/pz-ki-demo
./r23ki/verify.sh
```

On refusal, recover only valid marked work; unknown markerless or inconsistent workspace is preserved and requires inspection. Successful recovery quarantines the intact work tree and does not delete files. Retired/private residue after ambiguous acknowledgement is never auto-activated. [ABI](ABI.md) · [Report](../research/R23-K-I.md).

The external layout, fixtures, baseline and tests use Python; the production runtime is native. Fault tests generate separate stop/failure/partial-child probe binaries, not shipped runtime code. Existing E shared library dependencies remain. No physical durability or production acceptance claim.
