# R28-I — authenticated active SDK and native author admission

Separate native manager for the exact R28-H active profile 2. It
authenticates state/keyring/anchor, independently verifies the entire
active tree, serves exact SDK catalog/ABI bytes, and seals the existing
native gateway to delegate explicit build/inspect/patch/receive.
It does not modify authority state or execute input candidates.
The optional host supports both canonical PZ-AUTHOR generations;
historical catalog pins remain deliberately refused through this path.

[ABI](ABI.md) · [Research](../research/R28-I.md) ·
[Native cases](cases.csv) · [Host cases](host-cases.csv)

Run `./r28i/verify.sh` at the repository root on Linux x86-64.
With an already activated R28-H 1.1 pair of directories:
```sh
./r28i/dbes-author-active catalog-v2 3<"$parent" 4<"$anchor"
python3 -B r28i/author.py --parent "$parent" --anchor "$anchor" --version 2 contract
python3 -B r28i/server.py --parent "$parent" --anchor "$anchor" --out "$out"
```
The output directory must already exist, be private 0700 and be
outside both authority subtrees. No production trust, operation-wide
lease or hosted/physical acceptance claim.
