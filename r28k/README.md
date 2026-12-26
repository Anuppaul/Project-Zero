# R28-K — detached DBES control-plane distribution

Exact digest-pinned 1.1.0-lab.1 control plane, separate from the
frozen RC2 and DBES 1.1 payloads. The archive is self-contained
with respect to existing native code and both payload archives;
host Linux library dependencies remain external.

| Artifact | Size |
|---|---:|
| Control-plane archive (21 files / 5 directories) | 478,431 B |
| Expanded canonical USTAR | 860,160 B |
| Native detached deployment bootstrap | 27,399 B |
| Native detached recovery bootstrap | 9,909 B |
| Five bundled unchanged native ELFs | 432,708 B |
| Two bundled unchanged payload archives | 335,652 B |
| Optional Python host scripts | 27,112 B |

[Distribution metadata](dist/release.json) ·
[Trusted-channel bootstrap identities](dist/BOOTSTRAP.json) ·
[Archive](dist/project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz) ·
[Installation guide](PACKAGE.md) · [Bootstrap ABI](ABI.md) ·
[Dependencies](DEPENDENCIES.md) · [Research](../research/R28-K.md)

Run `./r28k/verify.sh` on Linux x86-64 to reconstruct the exact
archive, metadata, bootstrap bytes/hex and all four case matrices.
The bootstrap artifacts are separate from the archive:
`dbes-control-deploy`, `dbes-control-recovery`.

For an already installed **public laboratory only** pair of
payloads, generate explicit test fixture input with the separate
external `lab_records.py` (requires repository R28-H oracle and
Python cryptography, never part of installed runtime):

```sh
python3 -B r28k/lab_records.py --parent managed --anchor anchor bootstrap >bootstrap.records
python3 -B r28k/lab_records.py --parent managed --anchor anchor activate-baseline >activate.records
python3 -B r28k/lab_records.py --parent managed --anchor anchor upgrade-current >upgrade.records
```

Then manually submit the matching records to installed native
transition commands per the installation guide. Other explicit fixed
fixture steps include direct current activation, rollback to baseline,
and deactivation. Record generation alone changes no authority files.
The deterministic public test key is not a production signing identity.
The control archive is digest-pinned, not independently signed.
Production/hostile-host/physical/hosted acceptance remains open.
