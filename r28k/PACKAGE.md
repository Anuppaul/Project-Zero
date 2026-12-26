# Project Zero DBES detached control plane 1.1.0-lab.1

**Public laboratory trust only.** This distribution is an exact,
digest-pinned administrative companion to the frozen DBES 1.1
candidate, not a replacement candidate or production signing system.
Its package contains five unmodified native executables, two
unmodified release archives, and optional R28-J Python host adapters.
Neither administrative bootstrap binary is inside this archive; this
avoids self-referential digest pins. No private signing seeds, installed
runtime libraries, test probes, source-generation service or candidate
execution are included in the administrative package.

## Install (native)

Obtain the exact outer archive and the two detached native bootstrap
executables, `dbes-control-deploy` and `dbes-control-recovery`, from the
same R28-K release metadata via a trusted channel. Verify the supplied
SHA-256s independently. Use a private, already-owned 0700 control
parent separate from managed release and anchor parents. Run as the
intended user, not as root for a normal installation.

```sh
mkdir -m 700 control managed anchor output
./dbes-control-deploy admit 3<control <project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz
./dbes-control-deploy stage 3<control <project-zero-dbes-control-1.1.0-lab.1-linux-x86_64.tar.gz
./dbes-control-deploy publish 3<control
./dbes-control-deploy inspect 3<control
cpdir="$PWD/control/project-zero-dbes-control-1.1.0-lab.1-linux-x86_64"
```

The detached bootstrap requires exact archive bytes; old release
installers refuse it. The native stage/final/retained names are
distinct from all payload names. Recovery can inventory, retain and
restore using an identity guard; see the detached bootstrap ABI
in the R28-K source directory. No automatic deletion or overwrite.

## Install payloads and authorize

Use the installed exact tools and bundled exact payload archives.
For a migration lab, publish RC2 first, then 1.1:

```sh
"$cpdir/native/dbes-deploy-rc2" stage 3<managed <"$cpdir/payloads/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz"
"$cpdir/native/dbes-deploy-rc2" publish 3<managed
"$cpdir/native/dbes-deploy" stage 3<managed <"$cpdir/payloads/project-zero-dbes-1.1.0-rc.1-lab-linux-x86_64.tar.gz"
"$cpdir/native/dbes-deploy" publish 3<managed
"$cpdir/native/dbes-deploy" inspect 3<managed
```

Publication alone is not activation. Obtain explicit root/release
signed records for the actual local parent, anchor and payload
identities. The R28-H ABI defines record encoding. For the public
reproducible laboratory only, the R28-K verification harness uses
the separate external R28-H oracle; its known lab signing seeds are
not shipped in this archive. Native transition commands:

```sh
"$cpdir/native/dbes-transition-11" keyring-bootstrap 3<managed 4<anchor <bootstrap.records
"$cpdir/native/dbes-transition-11" activate 3<managed 4<anchor <activate.records
"$cpdir/native/dbes-transition-11" upgrade 3<managed 4<anchor <upgrade.records
"$cpdir/author/dbes-author-lease" authority-snapshot 3<managed 4<anchor >snapshot.bin
```

The three input files are separate externally signed composite
records; there is no automatic signing or activation. Direct
profile-2 activation is also supported by R28-H when appropriate.
For authoring, the active profile must be exact 1.1. Native
`build-v1/v2`, `inspect`, `patch`, `receive` and fixed catalog
selectors follow the R28-J ABI. Optional host CLI/MCP:

```sh
python3 -B "$cpdir/author/author.py" --parent managed --anchor anchor --version 2 contract
python3 -B "$cpdir/author/server.py" --parent managed --anchor anchor --out output
```

Use Python only for the optional host; native lifecycle and
authoring work without Python. Install optional MCP dependencies
into a separate environment, not this exact installed tree. Do not
generate pycache, logs or outputs inside the control-plane tree or
payloads. Verify control plane with the detached installer before
trusted execution; the installed administrative binaries are
trusted after installation, not self-authenticating executables.
See bundled ABI documentation. No production signing, physical
crash durability, malicious same-UID/mount protection, or external
hosted/physical acceptance is established.
