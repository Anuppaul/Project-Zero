# Project Zero DBES 1.0.0-rc.2-lab
Actual successor of RC1: same reviewed native Core, SDK, apps, raw components and authoring data; integrated R28-D sealed native host gateway and hardened optional CLI/MCP. Superseded RC1 host entrypoints are omitted. This is an unsigned laboratory candidate, not production certification.

Obtain archive, checksum and lifecycle executables from an independently trusted release commit. Verify archive identity; native RC2 deployment uses exact pinned archive and private FD3 under the same parent as RC1. See repository r28e/ABI.md for native authenticated version transition and rollback. Never overwrite a release or use installed release as mutable work directory. Core version remains 1.0.0-lab; distribution version is RC2.

From the published RC2 root, optional direct host CLI (stdlib only):
```sh
python3 -BS host/author.py --candidate "$PWD" contract
python3 -BS host/author.py --candidate "$PWD" build r27a/fixtures/v2.pzs
python3 -B host/server.py --candidate "$PWD" --out /path/to/private-artifacts
```
Last command is optional MCP stdio (MCP 1.29.0, external dependencies); use -B to preserve exact installed tree. See host/ABI.md and host/SECURITY.md. Credentials, dependency packages and production signing not bundled. No candidate execution by authoring host. Native apps/SDK retain original paths and documented resource contracts. C comparison follows functional acceptance.
