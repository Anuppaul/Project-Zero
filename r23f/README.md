# R23-F · authenticated archive private staging (lab)

**Public lab key only; not production installation.** From repository root:

```sh
bash r23f/verify.sh
parent=$(mktemp -d)
cat r23d/release.envelope r23a/profile.json \
    r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz \
    r23b/verify-profile r23c/launch-static | python3 r23f/stage.py "$parent"
python3 r23f/test.py bench
```

Staging returns the private stage directory path. No activation or installation; inspect and remove the disposable parent when finished. Caller chooses an owned private 0700 parent. The reference orchestration uses Python standard library plus unchanged R23-E native binaries, R23-A archive verification logic and the sealed R23-B verifier. Input artifact paths are not reopened. See [contract](ABI.md), [frozen plan](PLAN.md), [research](../research/R23-F.md), [evidence](run/).
