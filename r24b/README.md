# R24-B — actual MCP stdio integration
[Research](../research/R24-B.md) · [Frozen plan](PLAN.md) · [ByteAudit specification](app/SPEC.md)

The host-side Python adapter uses MCP SDK 1.29.0, preserves the existing three PZ-BGF/1 tools and delegates all byte expansion and basic ELF checking to the pinned 1,526-byte native R24-A receiver. No source interpretation, assembler, or app lookup. The native application runtime has no Python or shared libraries.

## Use
From repo root, install the pinned MCP requirement in a suitable Python virtual environment; select a trusted private output directory. The SDK protocol client accepts a complete model-authored manifest, validates and only saves when explicitly requested.

    python -m pip install -r r24b/requirements.txt
    python r24b/client.py --out /tmp/pz-artifacts r24b/app/byteaudit-v2.json
    python r24b/client.py --out /tmp/pz-artifacts r24b/app/byteaudit-v2.json --save

Generic local MCP stdio config (replace paths with absolute paths):

    {"mcpServers":{"project_zero":{"command":"/path/to/venv/bin/python","args":["/path/to/repo/r24b/server.py","--out","/path/to/private-artifacts"]}}}

The output root must be owned by the current account, mode 0700, and not a symlink. Ancestors and receiver installation must be trusted and stable. Validate writes only inside a temporary private directory and removes it. Save re-decodes, checks the provided digest, and publishes via exclusive hard link on the same filesystem, mode 0600. Existing names (including symlinks) are refused. Explicit --save is the operator's authorization; server cannot infer user intent from prompts. Server has no tool for arbitrary execution, chmod, overwrite, shell access, or remote networking. MCP SDK framing/JSON accepts local trusted client messages; application bounds are enforced after SDK request parsing. This is not an untrusted-network endpoint, transactional power-loss protocol or full ELF safety verifier.

## Test
Run ./r24b/verify.sh with the installed MCP SDK, Python, GCC for C comparison only, and user/network/PID namespace plus chroot support. The test client explicitly authorizes execution of reviewed exact fixture bytes in a disposable chroot; no procfs or shared libraries provisioned. Resource/time bounds are applied by the external harness; namespace-root process limits are not a general hostile-code sandbox. No automatic execution in the server.

python r24b/bench.py regenerates timing evidence. Client/server startup depends on Python/MCP; no hosted model APIs, desktop-client compatibility or provider token/time claims. SDK may emit a Pydantic lifespan annotation warning on stderr; actual protocol tests passed.
