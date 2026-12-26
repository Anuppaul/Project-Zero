# R28-N · Reproducible host-overlay distribution

[Archive](dist/project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64.tar.gz) (28,645 B compressed / 102,400 B expanded), 13 files / 4 directories. Exact R28-M host scripts (29,904 B) plus unchanged R28-L native dispatcher (25,357 B), contracts and licenses. The separately trusted literal native deploy (21,479 B) and recovery (7,852 B) tools are outside the archive.

Example in a trusted local laboratory, with an existing private owned 0700 overlay parent:

```sh
./r28n/dbes-host-overlay-deploy admit 3<"$overlay_parent" <r28n/dist/project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64.tar.gz
./r28n/dbes-host-overlay-deploy stage 3<"$overlay_parent" <r28n/dist/project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64.tar.gz
./r28n/dbes-host-overlay-deploy publish 3<"$overlay_parent"
./r28n/dbes-host-overlay-deploy inspect 3<"$overlay_parent"
overlay="$overlay_parent/project-zero-dbes-host-overlay-1.1.0-lab.1-linux-x86_64"
python3 -B "$overlay/host/author.py" --control "$control" --parent "$managed" --anchor "$anchor" --version 2 contract
```

Separate R28-K control installation and signed active payload authority required; no automatic downloads or execution of candidates. Obtain [BOOTSTRAP.json](dist/BOOTSTRAP.json) identities through a trusted channel; not a production signature. Optional host interpreter/scripts trusted, not sealed by installer.

Reproduce `./r28n/verify.sh`. 225 new package/bootstrap/integration groups, 140 installed R28-M exact replay and 218 R28-L native regression replay: 583 groups. [ABI](ABI.md) · [Report](../research/R28-N.md).
