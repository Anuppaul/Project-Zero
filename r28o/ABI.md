# R28-O · Verified host overlay source admission ABI

Static literal Linux x86-64 native ELF dbes-host-overlay-admit, 10,216 bytes, SHA-256 26d457e7ef26b4c8ba85a803f69f1e8e2eeefac4928f72b3870346d91c84cc78. Exactly one selector, FD0/1/2 open, FD3 already-open caller-owned private 0700 R28-N overlay parent. Extra descriptors closed. Shared nonblocking locks on private parent and exact final root. Ambiguous stage slot refuses; final fixed R28-N name. No interpreter, host execution or caller-selected paths.

| Selector | Success stdout |
|---|---|
| verify | VERIFIED + space + exact overlay manifest SHA-256 + LF |
| manifest | exact MANIFEST.json bytes (4,281 B) |
| snapshot | exact 30,144-byte source snapshot below |

All selectors verify 13 files / 4 directories: exact owner/mode/type/count/length/link/digest, before/after file metadata, descriptor-bound directory identity/timestamps and fixed name checks. Snapshot second-reads and rehashes each selected source, builds fixed record header and concatenates verified raw sources. It writes to a non-executable memfd with all six seals (0x3f), checks seals, rechecks directory binding, and reads exact sealed bytes to stdout. No stdout on routine admission failure (exit 1); output I/O failures can cause partial output, so receiver independently checks exact size, framing and digest. No candidate execution.

## Snapshot format

Little endian, 240-byte header followed by 29,904 raw source bytes. Header: 8-byte magic PZHOSR01, u32 count=4, u32 payload size=29904, raw 32-byte overlay manifest SHA-256, raw 32-byte dispatcher SHA-256, four 40-byte records (u32 ID, u32 length, raw 32-byte source SHA-256).

| ID | Source | Bytes |
|---:|---|---:|
| 1 | host/transport.py | 1,574 |
| 2 | host/host_gate.py | 6,036 |
| 3 | host/author.py | 19,111 |
| 4 | host/server.py | 3,183 |

Exact bytes in this order, no trailing bytes. Whole snapshot SHA-256 a79a8ea368f335d164db21fbca48408173c102978e9b1650776000021afaa23e. Native memfd seals protect assembly through output; the receiver receives bytes on a pipe, not the memfd descriptor (no SCM_RIGHTS claim). It must authenticate all four records independently before interpretation.

## Optional trusted launcher

    python3 -I -B r28o/host_launch.py --overlay-parent "$overlay_parent" verify
    python3 -I -B r28o/host_launch.py --overlay-parent "$overlay_parent" cli --control "$control" --parent "$managed" --anchor "$anchor" --version 2 contract
    python3 -I -B r28o/host_launch.py --overlay-parent "$overlay_parent" mcp --control "$control" --parent "$managed" --anchor "$anchor" --out "$out"

Trusted source launcher and trusted interpreter/site dependencies required. -I -B mandatory; CLI may also use -S and imports no MCP server. --admitter (before mode) optionally selects file with exact same pinned native admitter bytes; no direct source fallback. Existing CLI/MCP arguments, tool schemas and receipt fields preserved. MCP optional dependency installed by user.

Launcher opens and holds independent shared parent/root locks for full CLI invocation or MCP process/session. Seals exact native admitter into executable memfd, executes fixed snapshot selector with FD3 and empty environment; verifies exact independent header and all source digests, uses immutable bytes and a read-only mapping. Loads the three CLI modules (four for MCP) by Python interpreter from those exact bytes, never importing overlay source from disk or writing bytecode. Refuses conflicting module names and rechecks fixed root binding before load and each guarded native subcall. Source mutation after snapshot can leave current session using exact verified old bytes; next launch refuses until file identity restored. The packaged dispatcher default is anchored via /proc/self/fd/<root>/r28l/dbes-control-run and R28-M freshly checks/seals it per operation. Explicit dispatcher path still requires original exact pin. Trusted loader adds an additional descriptor ancestry guard around original host native subcalls: actual control root, managed/anchor/output may not overlap overlay root in either direction. Shared administrative parent allowed with disjoint final roots.

The interpreter and installed dependency/import system remain trusted. Cooperative overlay locks do not sandbox a hostile same-UID process, malicious OS or namespace. Nonselected member content after scan is not rehashed at snapshot emission; selected content copied after exact second hash. No production signature, revocation freshness, coordinated rollback, physical crash/hosted/desktop acceptance. Host source is interpreted by Python only as the explicitly optional R28-M protocol/framing adapter, not as a native instruction generation method.
