# Project Zero DBES 1.1.0-rc.1-lab

An unsigned integrated laboratory candidate, not a production release.
Distinguish this 1.1 series from the retained 1.0 RC1/RC2 releases.
The current SDK tree is exactly the verified R26-G kit. The complete
1.0 RC2 tree is embedded separately, byte/mode-identical, to keep
old host tools and independent applications usable.

| Location | Role |
| --- | --- |
| sdk/ | Current 20-entry native SDK, exact Core/selector, six catalog snapshots |
| host/ | Optional current PZ-AUTHOR/1 and /2 CLI/MCP, exact sealed gateway |
| apps/csv-profile | R24-E reviewed native CSV Profile v2 |
| authoring/ | Exact CSV requests and native forward/inverse patch; v1 data only |
| legacy-rc2/ | Complete old RC2 tree, including legacy eight-tool host |
| docs/ | Exact historical CSV contract and README (repository-relative links may require source checkout) |

After independent archive verification and extraction into a fresh
private root, from the candidate root:
```sh
PIN=361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105
sdk/bin/pz-sdk "$PIN" < authoring/csv-profile-v2.pzs > /path/to/fresh-output
cmp /path/to/fresh-output apps/csv-profile
printf 'name,value\na,2\n' | apps/csv-profile
python3 -BS host/author.py --kit "$PWD/sdk" --version 2 contract
python3 -BS host/author.py --kit "$PWD/sdk" --version 2 build authoring/csv-profile-v2.pzs
python3 -B host/server.py --kit "$PWD/sdk" --out /path/to/private-artifacts
```
Use an exclusive caller-controlled output path outside the tree.
Python is external host transport; -B avoids changing the exact tree.
The legacy adapter remains in legacy-rc2/host and requires its own
legacy-rc2 root. Never use the legacy adapter with the current sdk/
or the current adapter with the legacy tree.

Native payload requires Linux x86-64 4 KiB pages, supported syscalls,
SSE4.2 for store tools, authorized X11 host for GUI. Optional Python
MCP SDK 1.29.0 (host/requirements.txt) and transitive dependencies are external; no dependency
wheel lock or clean dependency audit is asserted. No hosted/physical
acceptance. See original LICENSE/NOTICE and nested license directories.
The separate exact-tree verifier performs read-only identity checks;
not installation, activation, signing or a sandbox for candidate code.
Never run old R28/R29 activation against this candidate.
