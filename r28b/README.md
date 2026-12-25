# R28-B — native DBES release admission and guarded deployment
The exact R28-A candidate now has a native admission, staging, explicit publication and guarded pre-publication recovery path, with no Python/compiler/assembler at runtime. R28-A remains byte-identical. Reuses the proven KQ/KR literal layouts, sealed decoder and SHA body, specialized to the actual DBES distribution rather than old KP.
- [ABI and authority boundaries](ABI.md)
- [Research evidence](../research/R28-B.md)
- [Cases](run/cases.csv)
- Reproduce from repository: `sh r28b/verify.sh` (Linux x86-64, Python external verification, user/pid namespace and chroot support).
The binaries are separate from the unchanged R28-A payload and must themselves be obtained through a trusted channel. Example in a fresh private installation parent:
```sh
mkdir -m 700 dbes-private
exec 3<dbes-private
./r28b/dbes-deploy admit < r28a/dist/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz
./r28b/dbes-deploy stage < r28a/dist/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz
./r28b/dbes-deploy inspect
./r28b/dbes-deploy publish
exec 3<&-
```
Publication is not activation or production signing. See ABI before use.
