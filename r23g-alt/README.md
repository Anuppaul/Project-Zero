# R23-G-ALT · Verified staged activation and rollback/recovery (lab)

**Independent supplemental experiment, not canonical R23-G. Use a NEW disposable parent exclusively; never mix with canonical activation. The record formats and lock policies are incompatible.** External Python lifecycle proof; fixed public lab release only. From repository root:

```sh
bash r23g-alt/verify.sh
python3 r23g-alt/test.py bench
parent=$(mktemp -d)
stage_one=$(cat r23d/release.envelope r23a/profile.json \
  r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz \
  r23b/verify-profile r23c/launch-static | python3 r23f/stage.py "$parent")
stage_two=$(cat r23d/release.envelope r23a/profile.json \
  r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz \
  r23b/verify-profile r23c/launch-static | python3 r23f/stage.py "$parent")
python3 r23g-alt/lifecycle.py "$parent" activate "${stage_one##*/}"
python3 r23g-alt/lifecycle.py "$parent" activate "${stage_two##*/}"
python3 r23g-alt/lifecycle.py "$parent" rollback
python3 r23g-alt/lifecycle.py "$parent" status
```

Always stop on a failed stage or lifecycle command. On an interrupted transition,
inspect then call `python3 r23g-alt/lifecycle.py "$parent" recover`. Recovery never
promotes an unfinished pending record. If the committed stage or pending metadata
is corrupt, recovery refuses; do not blindly remove files. Both original stages
are retained; manually remove only the disposable parent when finished.
No application executes during activation; the independent test exercises
packaged apps afterward. No global installation or host disk changes.

[Contract](ABI.md) · [Plan](PLAN.md) · [Report](../research/R23-G-ALT.md) · [Raw evidence](run/)
